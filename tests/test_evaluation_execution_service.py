
import json
import unittest

from unittest.mock import Mock

from services.evaluation_execution_service import (
    EvaluationExecutionService,
)


class TestEvaluationExecutionService(unittest.TestCase):

    def setUp(self):

        self.comparison = Mock()

        self.comparison.run_mode_a.return_value = (
            self.make_result("A", "completed")
        )

        self.comparison.run_mode_b.return_value = (
            self.make_result("B", "completed")
        )

        self.comparison.run_mode_c.return_value = (
            self.make_result("C", "success")
        )

        self.service = EvaluationExecutionService(
            self.comparison
        )

        self.question = (
            "Why does John Smith have "
            "fixed-income exposure?"
        )

    @staticmethod
    def make_result(mode, status):

        return {
            "mode": mode,
            "status": status,
            "answer": "Example test answer.",
            "model": "mock-model",
            "context": None,
            "tool_trace": [],
            "metrics": {
                "api_calls": 1,
                "tool_calls": 0,
                "input_tokens": 100,
                "output_tokens": 20,
                "total_tokens": 120,
                "elapsed_seconds": 0.5,
            },
        }

    def test_mode_a_execution(self):

        result = self.service.execute(
            "A", self.question
        )

        self.comparison.run_mode_a.assert_called_once_with(
            self.question
        )

        self.assertEqual(
            result["architecture"],
            "standalone_llm",
        )

    def test_mode_b_execution(self):

        result = self.service.execute(
            "B", self.question, "C001"
        )

        self.comparison.run_mode_b.assert_called_once_with(
            self.question, "C001"
        )

        self.assertEqual(
            result["architecture"],
            "context_augmented_llm",
        )

    def test_mode_c_execution(self):

        result = self.service.execute(
            "C", self.question
        )

        self.comparison.run_mode_c.assert_called_once_with(
            self.question
        )

        self.assertEqual(
            result["architecture"],
            "semantic_agent",
        )

    def test_execute_all(self):

        results = self.service.execute_all(
            self.question, "C001"
        )

        self.assertEqual(len(results), 3)

        self.assertEqual(
            [result["mode"] for result in results],
            ["A", "B", "C"],
        )

    def test_completed_status_normalized(self):

        result = self.service.execute(
            "A", self.question
        )

        self.assertEqual(
            result["status"], "success"
        )

        self.assertEqual(
            result["raw_status"], "completed"
        )

    def test_success_status_preserved(self):

        result = self.service.execute(
            "C", self.question
        )

        self.assertEqual(
            result["status"], "success"
        )

    def test_failed_status_normalized(self):

        self.comparison.run_mode_a.return_value = (
            self.make_result("A", "failed")
        )

        result = self.service.execute(
            "A", self.question
        )

        self.assertEqual(
            result["status"], "error"
        )

    def test_refusal_preserved(self):

        self.comparison.run_mode_a.return_value = (
            self.make_result("A", "refused")
        )

        result = self.service.execute(
            "A", self.question
        )

        self.assertEqual(
            result["status"], "refused"
        )

    def test_incomplete_status_preserved(self):

        self.comparison.run_mode_a.return_value = (
            self.make_result("A", "incomplete")
        )

        result = self.service.execute(
            "A", self.question
        )

        self.assertEqual(
            result["status"], "incomplete"
        )

    def test_empty_successful_answer(self):

        self.comparison.run_mode_a.return_value[
            "answer"
        ] = "   "

        result = self.service.execute(
            "A", self.question
        )

        self.assertEqual(
            result["status"], "incomplete"
        )

    def test_metrics_preserved(self):

        result = self.service.execute(
            "A", self.question
        )

        metrics = result["metrics"]

        self.assertEqual(
            metrics["input_tokens"], 100
        )

        self.assertEqual(
            metrics["output_tokens"], 20
        )

        self.assertEqual(
            metrics["total_tokens"], 120
        )

        self.assertEqual(
            metrics["api_calls"], 1
        )

    def test_missing_metrics_not_zero(self):

        self.comparison.run_mode_a.return_value[
            "metrics"
        ] = {}

        result = self.service.execute(
            "A", self.question
        )

        self.assertIsNone(
            result["metrics"]["total_tokens"]
        )

        self.assertIsNone(
            result["metrics"]["api_calls"]
        )

    def test_end_to_end_latency(self):

        result = self.service.execute(
            "B", self.question, "C001"
        )

        self.assertGreaterEqual(
            result["metrics"]["elapsed_seconds"],
            0,
        )

        self.assertEqual(
            result["metrics"][
                "reported_elapsed_seconds"
            ],
            0.5,
        )

    def test_tool_trace_preserved(self):

        trace = [
            {
                "name": "resolve_customer",
                "arguments": {
                    "query": "John Smith"
                },
                "result": {
                    "customer_id": "C001"
                },
            }
        ]

        self.comparison.run_mode_c.return_value[
            "tool_trace"
        ] = trace

        result = self.service.execute(
            "C", self.question
        )

        self.assertEqual(
            result["tool_trace"], trace
        )

    def test_context_preserved(self):

        context = {
            "customer_id": "C001",
            "customer_name": "John Smith",
        }

        self.comparison.run_mode_b.return_value[
            "context"
        ] = context

        result = self.service.execute(
            "B", self.question, "C001"
        )

        self.assertEqual(
            result["context"], context
        )

    def test_result_is_independent_copy(self):

        context = {"products": ["Fund A"]}

        self.comparison.run_mode_b.return_value[
            "context"
        ] = context

        result = self.service.execute(
            "B", self.question, "C001"
        )

        result["context"]["products"].append(
            "Fund B"
        )

        self.assertEqual(
            context["products"], ["Fund A"]
        )

    def test_execution_failure_isolation(self):

        self.comparison.run_mode_b.side_effect = (
            RuntimeError("Context retrieval failed")
        )

        results = self.service.execute_all(
            self.question, "C001"
        )

        self.assertEqual(
            results[0]["status"], "success"
        )

        self.assertEqual(
            results[1]["status"], "error"
        )

        self.assertEqual(
            results[2]["status"], "success"
        )

        self.assertEqual(
            results[1]["error_type"],
            "RuntimeError",
        )

    def test_invalid_mode_rejected(self):

        with self.assertRaises(ValueError):

            self.service.execute(
                "D", self.question
            )

    def test_empty_question_rejected(self):

        with self.assertRaises(ValueError):

            self.service.execute("A", "   ")

        self.comparison.run_mode_a.assert_not_called()

    def test_unknown_customer_forwarded(self):

        question = (
            "What products does Michael Brown hold?"
        )

        self.service.execute(
            "B", question, None
        )

        self.comparison.run_mode_b.assert_called_once_with(
            question, None
        )

    def test_ground_truth_not_forwarded(self):

        self.service.execute_all(
            self.question, "C001"
        )

        self.comparison.run_mode_a.assert_called_once_with(
            self.question
        )

        self.comparison.run_mode_b.assert_called_once_with(
            self.question, "C001"
        )

        self.comparison.run_mode_c.assert_called_once_with(
            self.question
        )

        self.comparison.compare.assert_not_called()

    def test_malformed_result_handled(self):

        self.comparison.run_mode_a.return_value = None

        result = self.service.execute(
            "A", self.question
        )

        self.assertEqual(
            result["status"], "error"
        )

        self.assertEqual(
            result["error_type"], "TypeError"
        )

    def test_json_serialization(self):

        results = self.service.execute_all(
            self.question, "C001"
        )

        restored = json.loads(
            json.dumps(results)
        )

        self.assertEqual(restored, results)


if __name__ == "__main__":
    unittest.main()
