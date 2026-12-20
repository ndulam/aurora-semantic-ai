
from copy import deepcopy
from datetime import datetime, timezone
from collections import Counter
from uuid import uuid4

from evaluation.scenarios import (
    EvaluationCategory,
    get_scenarios,
)

from services.evaluation_lifecycle_service import (
    EvaluationLifecycleService,
)

from services.evaluation_execution_service import (
    EvaluationExecutionService,
)


class AutomatedEvaluationService:

    SCHEMA_VERSION = "1.0.0"

    def __init__(
            self,
            comparison_factory,
            trials=1,
            execution_mode="unspecified",
    ):

        if not callable(comparison_factory):

            raise TypeError(
                "comparison_factory must be callable."
            )

        if type(trials) is not int or trials < 1:

            raise ValueError(
                "trials must be a positive integer."
            )

        self.comparison_factory = comparison_factory

        self.trials = trials

        self.execution_mode = execution_mode

        self.run_id = str(uuid4())

        self.executions = []

        self.has_run = False

        self.lifecycle = EvaluationLifecycleService(
            on_reference_ready=self._execute_scenario
        )

    @staticmethod
    def timestamp():

        return datetime.now(
            timezone.utc
        ).isoformat()

    def _execute_scenario(
            self,
            scenario,
            reference,
            knowledge_service,
    ):

        if (
                scenario.category
                != EvaluationCategory.ANSWER_QUALITY
        ):

            raise ValueError(
                "Only answer-quality scenarios "
                "can be sent to the AI execution engine."
            )

        if (
                reference["verification_status"]
                != "VERIFIED"
        ):

            raise RuntimeError(
                "Ground truth must be verified."
            )

        if (
                reference["scenario_id"]
                != scenario.scenario_id
        ):

            raise RuntimeError(
                "Scenario and reference do not match."
            )

        snapshot = reference["snapshot"]

        manager = self.lifecycle.manager

        if (
                manager.active_service
                is not knowledge_service
                or manager.active_version
                != snapshot["version"]
                or manager.revision
                != snapshot["activation_revision"]
        ):

            raise RuntimeError(
                "Active snapshot does not match "
                "the reference snapshot."
            )

        for trial in range(1, self.trials + 1):

            # Build a fresh comparison service for
            # this trial using the active knowledge.
            comparison = self.comparison_factory(
                knowledge_service
            )

            if (
                    comparison.knowledge_service
                    is not knowledge_service
            ):

                raise RuntimeError(
                    "Comparison service is bound "
                    "to the wrong knowledge snapshot."
                )

            executor = EvaluationExecutionService(
                comparison
            )

            for mode in executor.ARCHITECTURES:

                started_at = self.timestamp()

                result = executor.execute(
                    mode=mode,
                    question=scenario.question,
                    customer_id=scenario.customer_id,
                )

                record = {
                    "execution_id": str(uuid4()),
                    "run_id": self.run_id,
                    "scenario_id": scenario.scenario_id,
                    "reference_id": (
                        reference["reference_id"]
                    ),
                    "knowledge_state": (
                        scenario.knowledge_state.value
                    ),
                    "knowledge_version": (
                        snapshot["version"]
                    ),
                    "activation_revision": (
                        snapshot["activation_revision"]
                    ),
                    "graph_fingerprint": (
                        snapshot["graph_fingerprint"]
                    ),
                    "trial": trial,
                    "started_at": started_at,
                    "completed_at": self.timestamp(),
                    **result,
                }

                self.executions.append(record)

    def _validate_execution_coverage(self):

        scenarios = [
            scenario
            for scenario in get_scenarios()
            if scenario.category
               == EvaluationCategory.ANSWER_QUALITY
        ]

        expected = {
            (
                scenario.scenario_id,
                mode,
                trial,
            )
            for scenario in scenarios
            for mode in ("A", "B", "C")
            for trial in range(1, self.trials + 1)
        }

        actual = [
            (
                record["scenario_id"],
                record["mode"],
                record["trial"],
            )
            for record in self.executions
        ]

        if (
                set(actual) != expected
                or len(actual) != len(expected)
        ):

            raise RuntimeError(
                "Evaluation execution coverage "
                "does not match the expected workload."
            )

    def _build_summary(self):

        summary = {}

        for mode in ("A", "B", "C"):

            records = [
                record
                for record in self.executions
                if record["mode"] == mode
            ]

            statuses = Counter(
                record["status"]
                for record in records
            )

            successful = statuses.get(
                "success", 0
            )

            summary[mode] = {
                "architecture": (
                    EvaluationExecutionService
                    .ARCHITECTURES[mode]
                ),
                "total_executions": len(records),
                "successful_executions": successful,
                "status_counts": dict(statuses),
                "execution_success_rate": (
                    round(
                        100 * successful / len(records),
                        2,
                        )
                    if records
                    else None
                ),
            }

        return summary

    def run(self):

        if self.has_run:

            raise RuntimeError(
                "Create a new automated evaluation "
                "service for each run."
            )

        self.has_run = True

        started_at = self.timestamp()

        ground_truth = self.lifecycle.run()

        if ground_truth["discrepancy_count"] != 0:

            raise RuntimeError(
                "Ground truth verification failed."
            )

        self._validate_execution_coverage()

        return {
            "schema_version": self.SCHEMA_VERSION,
            "run_id": self.run_id,
            "execution_mode": self.execution_mode,
            "started_at": started_at,
            "completed_at": self.timestamp(),
            "trials_per_architecture": self.trials,
            "total_executions": len(self.executions),
            "architecture_summary": (
                self._build_summary()
            ),
            "experiment_configuration": {
                "mode_a": "No enterprise context",
                "mode_b": (
                    "Asserted enterprise context "
                    "with externally supplied customer ID"
                ),
                "mode_c": (
                    "Semantic knowledge tools "
                    "with independent conversation"
                ),
                "execution_order": ["A", "B", "C"],
                "governance_evaluated_separately": True,
                "answer_scoring_performed": False,
            },
            "ground_truth": deepcopy(ground_truth),
            "executions": deepcopy(self.executions),
        }
