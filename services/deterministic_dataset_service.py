
import hashlib
import json

from copy import deepcopy
from datetime import datetime, timezone
from uuid import uuid4

from services.evaluation_integrity_service import (
    EvaluationIntegrityService,
)

from services.deterministic_evaluation_service import (
    DeterministicEvaluationService,
)

from services.deterministic_aggregation_service import (
    DeterministicAggregationService,
)


class DeterministicDatasetService:

    SCHEMA_VERSION = "1.0.0"

    def __init__(
            self,
            evaluator=None,
            aggregator=None,
            integrity_service=None,
    ):

        self.evaluator = (
            evaluator
            if evaluator is not None
            else DeterministicEvaluationService()
        )

        self.aggregator = (
            aggregator
            if aggregator is not None
            else DeterministicAggregationService()
        )

        self.integrity_service = (
            integrity_service
            if integrity_service is not None
            else EvaluationIntegrityService()
        )

    @staticmethod
    def _timestamp():

        return datetime.now(
            timezone.utc
        ).isoformat()

    @staticmethod
    def _fingerprint(dataset):

        canonical = json.dumps(
            dataset,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        )

        return hashlib.sha256(
            canonical.encode("utf-8")
        ).hexdigest()

    @staticmethod
    def _reference_index(references):

        index = {}

        for reference in references:

            reference_id = reference.get(
                "reference_id"
            )

            if (
                    not isinstance(reference_id, str)
                    or not reference_id.strip()
            ):

                raise ValueError(
                    "Missing reference identifier."
                )

            if reference_id in index:

                raise ValueError(
                    "Duplicate reference identifier: "
                    + reference_id
                )

            index[reference_id] = reference

        return index

    def _base_report(
            self,
            dataset,
            source_fingerprint,
            integrity,
            started_at,
    ):

        return {
            "schema_version": self.SCHEMA_VERSION,

            "assessment_run_id": str(uuid4()),

            "source_run_id": dataset.get("run_id"),

            "source_execution_mode": dataset.get(
                "execution_mode"
            ),

            "source_dataset_fingerprint": (
                source_fingerprint
            ),

            "evaluator_version": (
                self.evaluator.EVALUATOR_VERSION
            ),

            "started_at": started_at,

            "source_integrity": deepcopy(integrity),

            "source_execution_count": len(
                dataset.get("executions", [])
            ),

            "api_requests": 0,

            "answer_quality_scored": False,

            "semantic_correctness_evaluated": False,
        }

    def evaluate(self, dataset):

        if not isinstance(dataset, dict):

            raise TypeError(
                "Dataset must be a dictionary."
            )

        required_fields = (
            "run_id",
            "execution_mode",
            "ground_truth",
            "executions",
        )

        for field in required_fields:

            if field not in dataset:

                raise ValueError(
                    f"Missing dataset field: {field}"
                )

        started_at = self._timestamp()

        source_fingerprint = (
            self._fingerprint(dataset)
        )

        # Revalidate the source rather than trusting
        # a previously persisted integrity result.
        integrity = self.integrity_service.validate(
            dataset
        )

        report = self._base_report(
            dataset,
            source_fingerprint,
            integrity,
            started_at,
        )

        if integrity["status"] != "PASSED":

            report.update({
                "status": "INVALID_DATASET",
                "assessment_count": 0,
                "governance_assessment_count": 0,
                "assessments": [],
                "governance_assessments": [],
                "summary": None,
                "completed_at": self._timestamp(),
            })

            return report

        references = dataset[
            "ground_truth"
        ]["records"]

        reference_index = (
            self._reference_index(references)
        )

        assessments = []

        governance_assessments = []

        for execution in dataset["executions"]:

            reference_id = execution[
                "reference_id"
            ]

            reference = reference_index.get(
                reference_id
            )

            if reference is None:

                raise ValueError(
                    "Execution references an unknown "
                    f"reference: {reference_id}"
                )

            assessment = self.evaluator.evaluate(
                execution,
                reference,
            )

            assessments.append(assessment)

        for reference in references:

            if (
                    reference.get("category")
                    == "architectural_capability"
            ):

                assessment = (
                    self.evaluator.evaluate_governance(
                        reference
                    )
                )

                governance_assessments.append(
                    assessment
                )

        if len(assessments) != len(
                dataset["executions"]
        ):

            raise RuntimeError(
                "Assessment coverage mismatch."
            )

        summary = self.aggregator.summarize(
            assessments,
            governance_assessments,
        )

        if (
                self._fingerprint(dataset)
                != source_fingerprint
        ):

            raise RuntimeError(
                "Source dataset changed during evaluation."
            )

        invalid_references = [
            assessment
            for assessment in assessments
            if assessment["evaluation_status"]
               == "INVALID_REFERENCE"
        ]

        incomplete_assessments = [
            assessment
            for assessment in assessments
            if assessment["evaluation_status"]
               in {
                   "NOT_EVALUATED",
                   "PARTIALLY_EVALUATED",
               }
        ]

        governance_incomplete = any(
            assessment["evaluation_status"]
            != "GOVERNANCE_VERIFIED"
            for assessment in governance_assessments
        )

        if invalid_references:

            status = "INVALID_REFERENCE"

        elif (
                incomplete_assessments
                or governance_incomplete
        ):

            status = "COMPLETED_WITH_LIMITATIONS"

        else:

            status = "COMPLETED"

        report.update({
            "status": status,

            "assessment_count": len(assessments),

            "governance_assessment_count": len(
                governance_assessments
            ),

            "assessments": assessments,

            "governance_assessments": (
                governance_assessments
            ),

            "summary": summary,

            "completed_at": self._timestamp(),
        })

        return report
