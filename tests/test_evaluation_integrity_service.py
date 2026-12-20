
import unittest
import runpy

from copy import deepcopy
from pathlib import Path

from services.automated_evaluation_service import (
    AutomatedEvaluationService,
)

from services.evaluation_integrity_service import (
    EvaluationIntegrityService,
)


BASE_DIR = Path(__file__).resolve().parents[1]


class TestEvaluationIntegrityService(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        demo = runpy.run_path(
            str(
                BASE_DIR
                / "demos"
                / "30_automated_evaluation.py"
            )
        )

        evaluator = AutomatedEvaluationService(
            comparison_factory=demo[
                "MockComparisonService"
            ],
            trials=1,
            execution_mode="offline_mock",
        )

        cls.valid_dataset = evaluator.run()

    def setUp(self):

        self.dataset = deepcopy(
            self.valid_dataset
        )

        self.validator = EvaluationIntegrityService()

    def assert_issue(self, code):

        result = self.validator.validate(
            self.dataset
        )

        self.assertEqual(
            result["status"], "FAILED"
        )

        self.assertIn(
            code,
            {
                issue["code"]
                for issue in result["issues"]
            },
        )

    def test_valid_dataset(self):

        result = self.validator.validate(
            self.dataset
        )

        self.assertEqual(
            result["status"], "PASSED"
        )

        self.assertEqual(
            result["issue_count"], 0
        )

    def test_expected_execution_count(self):

        result = self.validator.validate(
            self.dataset
        )

        self.assertEqual(
            result["expected_executions"], 33
        )

    def test_missing_execution(self):

        self.dataset["executions"].pop()

        self.assert_issue(
            "MISSING_EXECUTIONS"
        )

    def test_duplicate_execution(self):

        self.dataset["executions"].append(
            deepcopy(
                self.dataset["executions"][0]
            )
        )

        self.assert_issue(
            "DUPLICATE_EXECUTIONS"
        )

    def test_duplicate_execution_id(self):

        executions = self.dataset["executions"]

        executions[1]["execution_id"] = (
            executions[0]["execution_id"]
        )

        self.assert_issue(
            "DUPLICATE_EXECUTION_ID"
        )

    def test_execution_count_mismatch(self):

        self.dataset["total_executions"] = 99

        self.assert_issue(
            "EXECUTION_COUNT_MISMATCH"
        )

    def test_reference_identity_mismatch(self):

        self.dataset["executions"][0][
            "reference_id"
        ] = "incorrect-reference"

        self.assert_issue(
            "REFERENCE_ID_MISMATCH"
        )

    def test_snapshot_version_mismatch(self):

        self.dataset["executions"][0][
            "knowledge_version"
        ] = 99

        self.assert_issue(
            "SNAPSHOT_MISMATCH"
        )

    def test_activation_revision_mismatch(self):

        self.dataset["executions"][0][
            "activation_revision"
        ] = 99

        self.assert_issue(
            "SNAPSHOT_MISMATCH"
        )

    def test_graph_fingerprint_mismatch(self):

        self.dataset["executions"][0][
            "graph_fingerprint"
        ] = "incorrect-fingerprint"

        self.assert_issue(
            "SNAPSHOT_MISMATCH"
        )

    def test_question_mismatch(self):

        self.dataset["executions"][0][
            "question"
        ] = "Different question"

        self.assert_issue(
            "QUESTION_MISMATCH"
        )

    def test_knowledge_state_mismatch(self):

        self.dataset["executions"][0][
            "knowledge_state"
        ] = "incorrect-state"

        self.assert_issue(
            "KNOWLEDGE_STATE_MISMATCH"
        )

    def test_run_identity_mismatch(self):

        self.dataset["executions"][0][
            "run_id"
        ] = "incorrect-run"

        self.assert_issue(
            "RUN_ID_MISMATCH"
        )

    def test_unverified_reference(self):

        self.dataset["ground_truth"]["records"][0][
            "verification_status"
        ] = "DISCREPANCY"

        self.assert_issue(
            "UNVERIFIED_REFERENCE"
        )

    def test_missing_reference(self):

        self.dataset["ground_truth"][
            "records"
        ].pop()

        self.assert_issue(
            "REFERENCE_COVERAGE"
        )

    def test_mode_a_context_leakage(self):

        record = next(
            item
            for item in self.dataset["executions"]
            if item["mode"] == "A"
        )

        record["context"] = {
            "customer_id": "C001"
        }

        self.assert_issue(
            "MODE_A_CONTEXT_LEAKAGE"
        )

    def test_invalid_asserted_context(self):

        record = next(
            item
            for item in self.dataset["executions"]
            if item["mode"] == "B"
        )

        record["context"] = {
            "context_type": "inferred_facts"
        }

        self.assert_issue(
            "INVALID_ASSERTED_CONTEXT"
        )

    def test_empty_successful_answer(self):

        self.dataset["executions"][0][
            "answer"
        ] = ""

        self.assert_issue(
            "EMPTY_SUCCESSFUL_ANSWER"
        )

    def test_invalid_metric(self):

        self.dataset["executions"][0][
            "metrics"
        ]["total_tokens"] = -10

        self.assert_issue(
            "INVALID_METRIC"
        )

    def test_invalid_latency(self):

        self.dataset["executions"][0][
            "metrics"
        ]["elapsed_seconds"] = -1

        self.assert_issue(
            "INVALID_LATENCY"
        )

    def test_model_mismatch(self):

        self.dataset["executions"][0][
            "model"
        ] = "different-model"

        self.assert_issue(
            "MODEL_MISMATCH"
        )

    def test_unexpected_mock_api_usage(self):

        self.dataset["executions"][0][
            "metrics"
        ]["api_calls"] = 1

        self.assert_issue(
            "UNEXPECTED_MOCK_API_USAGE"
        )

    def test_summary_mismatch(self):

        self.dataset["architecture_summary"]["A"][
            "total_executions"
        ] = 99

        self.assert_issue(
            "SUMMARY_MISMATCH"
        )

    def test_governance_ai_execution(self):

        self.dataset["executions"][0][
            "scenario_id"
        ] = "E11"

        self.assert_issue(
            "GOVERNANCE_AI_EXECUTION"
        )

    def test_invalid_status(self):

        self.dataset["executions"][0][
            "status"
        ] = "unknown"

        self.assert_issue(
            "INVALID_STATUS"
        )

    def test_invalid_trial_count(self):

        self.dataset[
            "trials_per_architecture"
        ] = 0

        self.assert_issue(
            "INVALID_TRIAL_COUNT"
        )


if __name__ == "__main__":

    unittest.main()
