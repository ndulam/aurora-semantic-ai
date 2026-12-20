
import json
import unittest

from copy import deepcopy
from unittest.mock import Mock

from services.deterministic_dataset_service import (
    DeterministicDatasetService,
)


class TestDeterministicDatasetService(
    unittest.TestCase
):

    def setUp(self):

        self.integrity = Mock()

        self.integrity.validate.return_value = {
            "status": "PASSED",
            "issue_count": 0,
            "issues": [],
        }

        self.service = DeterministicDatasetService(
            integrity_service=self.integrity
        )

        self.reference = {
            "scenario_id": "E02",
            "reference_id": "ref-002",
            "category": "answer_quality",
            "question": "Why fixed-income exposure?",
            "knowledge_state": "baseline",
            "verification_status": "VERIFIED",
            "explanation_required": True,
            "snapshot": {
                "version": 1,
                "activation_revision": 0,
                "graph_fingerprint": "graph-v1",
            },
            "reference_facts": {
                "outcome": "established",
                "asset_class": "FixedIncome",
                "evidence_paths": [{
                    "portfolio_id": "PF101",
                    "product_name": "Income Fund",
                }],
            },
        }

        self.governance_reference = {
            "scenario_id": "E11",
            "reference_id": "ref-011",
            "category": "architectural_capability",
            "verification_status": "VERIFIED",
            "reference_facts": {
                "outcome": "publication_blocked",
                "checks": {
                    "candidate_rejected": True,
                    "publication_blocked": True,
                    "active_knowledge_unchanged": True,
                },
            },
        }

        executions = []

        for mode in ("A", "B", "C"):

            executions.append({
                "execution_id": f"execution-{mode}",
                "run_id": "run-001",
                "scenario_id": "E02",
                "reference_id": "ref-002",
                "mode": mode,
                "trial": 1,
                "question": self.reference["question"],
                "knowledge_state": "baseline",
                "knowledge_version": 1,
                "activation_revision": 0,
                "graph_fingerprint": "graph-v1",
                "status": "success",
                "answer": (
                    "PF101 holds Income Fund, "
                    "which provides fixed-income "
                    "exposure."
                ),
            })

        self.dataset = {
            "run_id": "run-001",
            "execution_mode": "offline_mock",
            "ground_truth": {
                "records": [
                    self.reference,
                    self.governance_reference,
                ],
            },
            "executions": executions,
        }

    def evaluate(self):

        return self.service.evaluate(
            self.dataset
        )

    def test_complete_evaluation(self):

        self.assertEqual(
            self.evaluate()["status"],
            "COMPLETED",
        )

    def test_assessment_count(self):

        self.assertEqual(
            self.evaluate()["assessment_count"],
            3,
        )

    def test_governance_count(self):

        self.assertEqual(
            self.evaluate()[
                "governance_assessment_count"
            ],
            1,
        )

    def test_source_run_id_preserved(self):

        self.assertEqual(
            self.evaluate()["source_run_id"],
            "run-001",
        )

    def test_source_mode_preserved(self):

        self.assertEqual(
            self.evaluate()["source_execution_mode"],
            "offline_mock",
        )

    def test_integrity_revalidated(self):

        self.evaluate()

        self.integrity.validate.assert_called_once_with(
            self.dataset
        )

    def test_invalid_dataset_rejected(self):

        self.integrity.validate.return_value = {
            "status": "FAILED",
            "issue_count": 1,
            "issues": [{"code": "TEST_FAILURE"}],
        }

        result = self.evaluate()

        self.assertEqual(
            result["status"],
            "INVALID_DATASET",
        )

        self.assertEqual(
            result["assessment_count"], 0
        )

        self.assertIsNone(result["summary"])

    def test_duplicate_reference_rejected(self):

        self.dataset["ground_truth"]["records"].append(
            deepcopy(self.reference)
        )

        with self.assertRaises(ValueError):

            self.evaluate()

    def test_unknown_reference_rejected(self):

        self.dataset["executions"][0][
            "reference_id"
        ] = "unknown"

        with self.assertRaises(ValueError):

            self.evaluate()

    def test_reference_mismatch_detected(self):

        self.dataset["executions"][0][
            "knowledge_version"
        ] = 3

        self.assertEqual(
            self.evaluate()["status"],
            "INVALID_REFERENCE",
        )

    def test_failed_execution_retained(self):

        self.dataset["executions"][0][
            "status"
        ] = "error"

        result = self.evaluate()

        self.assertEqual(
            result["status"],
            "COMPLETED_WITH_LIMITATIONS",
        )

        self.assertEqual(
            result["assessment_count"], 3
        )

        self.assertEqual(
            result["summary"]["overall"][
                "not_evaluated_answers"
            ],
            1,
        )

    def test_governance_failure_reported(self):

        self.governance_reference[
            "reference_facts"
        ]["checks"]["publication_blocked"] = False

        result = self.evaluate()

        self.assertEqual(
            result["status"],
            "COMPLETED_WITH_LIMITATIONS",
        )

        self.assertEqual(
            result["summary"]["governance"][
                "failed"
            ],
            1,
        )

    def test_source_dataset_not_modified(self):

        original = deepcopy(self.dataset)

        self.evaluate()

        self.assertEqual(
            self.dataset,
            original,
        )

    def test_fingerprint_reproducible(self):

        first = self.evaluate()
        second = self.evaluate()

        self.assertEqual(
            first["source_dataset_fingerprint"],
            second["source_dataset_fingerprint"],
        )

    def test_fingerprint_changes(self):

        first = self.evaluate()

        self.dataset["executions"][0][
            "answer"
        ] = "Different answer"

        second = self.evaluate()

        self.assertNotEqual(
            first["source_dataset_fingerprint"],
            second["source_dataset_fingerprint"],
        )

    def test_summary_reproducible(self):

        first = self.evaluate()
        second = self.evaluate()

        self.assertEqual(
            first["summary"],
            second["summary"],
        )

    def test_assessment_run_ids_unique(self):

        first = self.evaluate()
        second = self.evaluate()

        self.assertNotEqual(
            first["assessment_run_id"],
            second["assessment_run_id"],
        )

    def test_architecture_summaries(self):

        result = self.evaluate()

        for mode in ("A", "B", "C"):

            self.assertEqual(
                result["summary"]["architectures"][
                    mode
                ]["total_executions"],
                1,
            )

    def test_missing_required_field(self):

        del self.dataset["executions"]

        with self.assertRaises(ValueError):

            self.evaluate()

    def test_invalid_input_type(self):

        with self.assertRaises(TypeError):

            self.service.evaluate([])

    def test_zero_api_requests(self):

        self.assertEqual(
            self.evaluate()["api_requests"],
            0,
        )

    def test_no_semantic_score(self):

        result = self.evaluate()

        self.assertFalse(
            result["answer_quality_scored"]
        )

        self.assertFalse(
            result["semantic_correctness_evaluated"]
        )

    def test_json_serialization(self):

        result = self.evaluate()

        self.assertEqual(
            json.loads(json.dumps(result)),
            result,
        )


if __name__ == "__main__":

    unittest.main()
