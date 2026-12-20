
from collections import Counter

from evaluation.scenarios import (
    EvaluationCategory,
    get_scenarios,
)


class EvaluationIntegrityService:

    MODES = ("A", "B", "C")

    VALID_STATUSES = {
        "success",
        "error",
        "incomplete",
        "refused",
    }

    def validate(self, dataset):

        issues = []

        def report(code, message):

            issues.append({
                "code": code,
                "message": message,
            })

        ground_truth = dataset["ground_truth"]

        references = ground_truth["records"]

        executions = dataset["executions"]

        scenarios = {
            scenario.scenario_id: scenario
            for scenario in get_scenarios()
        }

        reference_index = {
            record["scenario_id"]: record
            for record in references
        }

        # 1. Ground truth coverage.

        if (
                set(reference_index) != set(scenarios)
                or len(references) != len(scenarios)
        ):

            report(
                "REFERENCE_COVERAGE",
                "Ground truth coverage is invalid.",
            )

        if (
                ground_truth["discrepancy_count"] != 0
                or any(
            record["verification_status"]
            != "VERIFIED"
            for record in references
        )
        ):

            report(
                "UNVERIFIED_REFERENCE",
                "Ground truth contains discrepancies.",
            )

        # 2. Expected execution coverage.

        trials = dataset["trials_per_architecture"]

        if type(trials) is not int or trials < 1:

            report(
                "INVALID_TRIAL_COUNT",
                "Trial count must be a positive integer.",
            )

            trials = 0

        expected = {
            (
                scenario.scenario_id,
                mode,
                trial,
            )
            for scenario in scenarios.values()
            if scenario.category
               == EvaluationCategory.ANSWER_QUALITY
            for mode in self.MODES
            for trial in range(1, trials + 1)
        }

        actual = [
            (
                record["scenario_id"],
                record["mode"],
                record["trial"],
            )
            for record in executions
        ]

        actual_set = set(actual)

        if expected - actual_set:

            report(
                "MISSING_EXECUTIONS",
                f"Missing: {sorted(expected - actual_set)}",
            )

        if actual_set - expected:

            report(
                "UNEXPECTED_EXECUTIONS",
                f"Unexpected: {sorted(actual_set - expected)}",
            )

        if len(actual) != len(actual_set):

            report(
                "DUPLICATE_EXECUTIONS",
                "Duplicate scenario/mode/trial records.",
            )

        if dataset["total_executions"] != len(executions):

            report(
                "EXECUTION_COUNT_MISMATCH",
                "Declared execution count is incorrect.",
            )

        execution_ids = [
            record["execution_id"]
            for record in executions
        ]

        if len(execution_ids) != len(set(execution_ids)):

            report(
                "DUPLICATE_EXECUTION_ID",
                "Execution identifiers are not unique.",
            )

        # 3. Validate individual executions.

        for record in executions:

            scenario_id = record["scenario_id"]

            mode = record["mode"]

            label = (
                f"{scenario_id}/"
                f"{mode}/"
                f"trial-{record['trial']}"
            )

            scenario = scenarios.get(scenario_id)

            reference = reference_index.get(
                scenario_id
            )

            if scenario is None or reference is None:

                report(
                    "UNKNOWN_SCENARIO",
                    label,
                )

                continue

            if (
                    scenario.category
                    != EvaluationCategory.ANSWER_QUALITY
            ):

                report(
                    "GOVERNANCE_AI_EXECUTION",
                    label,
                )

            if record["run_id"] != dataset["run_id"]:

                report(
                    "RUN_ID_MISMATCH",
                    label,
                )

            if (
                    record["reference_id"]
                    != reference["reference_id"]
            ):

                report(
                    "REFERENCE_ID_MISMATCH",
                    label,
                )

            if (
                    record["question"] != scenario.question
                    or reference["question"] != scenario.question
            ):

                report(
                    "QUESTION_MISMATCH",
                    label,
                )

            if (
                    record["knowledge_state"]
                    != scenario.knowledge_state.value
                    or reference["knowledge_state"]
                    != scenario.knowledge_state.value
            ):

                report(
                    "KNOWLEDGE_STATE_MISMATCH",
                    label,
                )

            snapshot = reference["snapshot"]

            snapshot_fields = {
                "knowledge_version": "version",
                "activation_revision": (
                    "activation_revision"
                ),
                "graph_fingerprint": (
                    "graph_fingerprint"
                ),
            }

            for execution_field, reference_field in (
                    snapshot_fields.items()
            ):

                if (
                        record[execution_field]
                        != snapshot[reference_field]
                ):

                    report(
                        "SNAPSHOT_MISMATCH",
                        f"{label}: {execution_field}",
                    )

            # 4. Architecture boundaries.

            if mode == "A":

                if record.get("context") is not None:

                    report(
                        "MODE_A_CONTEXT_LEAKAGE",
                        label,
                    )

                if record.get("tool_trace"):

                    report(
                        "MODE_A_TOOL_USAGE",
                        label,
                    )

            if mode == "B":

                if record.get("tool_trace"):

                    report(
                        "MODE_B_TOOL_USAGE",
                        label,
                    )

                if record["status"] == "success":

                    context = record.get("context")

                    if (
                            not isinstance(context, dict)
                            or context.get("context_type")
                            != "asserted_facts"
                    ):

                        report(
                            "INVALID_ASSERTED_CONTEXT",
                            label,
                        )

            # 5. Execution result integrity.

            if record["status"] not in self.VALID_STATUSES:

                report(
                    "INVALID_STATUS",
                    label,
                )

            if record["status"] == "success":

                if not record["answer"].strip():

                    report(
                        "EMPTY_SUCCESSFUL_ANSWER",
                        label,
                    )

            metrics = record["metrics"]

            for field in (
                    "api_calls",
                    "tool_calls",
                    "input_tokens",
                    "output_tokens",
                    "total_tokens",
            ):

                value = metrics.get(field)

                if value is not None and (
                        type(value) is not int
                        or value < 0
                ):

                    report(
                        "INVALID_METRIC",
                        f"{label}: {field}",
                    )

            elapsed = metrics.get(
                "elapsed_seconds"
            )

            if (
                    type(elapsed) not in (int, float)
                    or elapsed < 0
            ):

                report(
                    "INVALID_LATENCY",
                    label,
                )

            if dataset["execution_mode"] == "offline_mock":

                if metrics.get("api_calls") != 0:

                    report(
                        "UNEXPECTED_MOCK_API_USAGE",
                        label,
                    )

        # 6. Check model consistency.

        models = {
            record["model"]
            for record in executions
            if record["status"] == "success"
               and record.get("model")
        }

        if len(models) > 1:

            report(
                "MODEL_MISMATCH",
                f"Multiple models: {sorted(models)}",
            )

        # 7. Validate execution summaries.

        for mode in self.MODES:

            records = [
                record
                for record in executions
                if record["mode"] == mode
            ]

            summary = dataset[
                "architecture_summary"
            ].get(mode, {})

            statuses = Counter(
                record["status"]
                for record in records
            )

            if (
                    summary.get("total_executions")
                    != len(records)
                    or summary.get("status_counts")
                    != dict(statuses)
                    or summary.get("successful_executions")
                    != statuses.get("success", 0)
            ):

                report(
                    "SUMMARY_MISMATCH",
                    f"Mode {mode}",
                )

        return {
            "status": (
                "PASSED"
                if not issues
                else "FAILED"
            ),
            "reference_count": len(references),
            "expected_executions": len(expected),
            "actual_executions": len(executions),
            "issue_count": len(issues),
            "issues": issues,
        }
