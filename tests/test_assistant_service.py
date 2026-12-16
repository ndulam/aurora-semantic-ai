import unittest
from unittest.mock import Mock

from services.assistant_service import (
    AssistantService,
)


class TestAssistantService(unittest.TestCase):

    def setUp(self):

        self.runner = Mock()

        self.runner.return_value = {
            "status": "success",
            "answer": "Exposure established.",
            "tool_trace": [
                {
                    "name":
                        "explain_customer_exposure",
                    "arguments": {
                        "customer_id": "C001",
                        "asset_class": "FixedIncome",
                    },
                    "result": {
                        "status": "success",
                    },
                }
            ],
            "metrics": {
                "input_tokens": 100,
                "output_tokens": 50,
                "total_tokens": 150,
            },
        }

        self.service = AssistantService(
            self.runner
        )

    def test_successful_answer(self):

        result = self.service.ask(
            "Does John have exposure?"
        )

        self.assertEqual(
            result["status"], "success"
        )

        self.assertEqual(
            result["answer"],
            "Exposure established.",
        )

    def test_tool_trace_preserved(self):

        result = self.service.ask("Question")

        self.assertEqual(
            len(result["tool_trace"]), 1
        )

        self.assertEqual(
            result["tool_trace"][0]["name"],
            "explain_customer_exposure",
        )

    def test_tool_call_count(self):

        result = self.service.ask("Question")

        self.assertEqual(
            result["metrics"]["tool_calls"],
            1,
        )

    def test_token_metrics(self):

        result = self.service.ask("Question")

        self.assertEqual(
            result["metrics"]["total_tokens"],
            150,
        )

    def test_latency_recorded(self):

        result = self.service.ask("Question")

        self.assertGreaterEqual(
            result["metrics"][
                "latency_seconds"
            ],
            0,
        )

    def test_empty_question(self):

        result = self.service.ask("   ")

        self.assertEqual(
            result["status"], "error"
        )

        self.runner.assert_not_called()

    def test_invalid_question_type(self):

        result = self.service.ask(None)

        self.assertEqual(
            result["status"], "error"
        )

        self.runner.assert_not_called()

    def test_question_normalization(self):

        self.service.ask("  Question  ")

        self.runner.assert_called_once_with(
            "Question", []
        )

    def test_history_forwarded(self):

        history = [
            {
                "role": "user",
                "content": "Who is John?",
            },
            {
                "role": "assistant",
                "content": "Customer C001.",
            },
        ]

        self.service.ask(
            "What does he hold?",
            history=history,
        )

        self.runner.assert_called_once_with(
            "What does he hold?",
            history,
        )

    def test_agent_exception(self):

        self.runner.side_effect = RuntimeError(
            "Internal secret information"
        )

        result = self.service.ask("Question")

        self.assertEqual(
            result["status"], "error"
        )

        self.assertNotIn(
            "Internal secret information",
            result["answer"],
        )

    def test_missing_metrics(self):

        self.runner.return_value[
            "metrics"
        ] = {}

        result = self.service.ask("Question")

        self.assertIsNone(
            result["metrics"]["total_tokens"]
        )

    def test_incomplete_response(self):

        self.runner.return_value[
            "status"
        ] = "incomplete"

        result = self.service.ask("Question")

        self.assertEqual(
            result["status"], "incomplete"
        )

    def test_empty_successful_answer(self):

        self.runner.return_value[
            "answer"
        ] = ""

        result = self.service.ask("Question")

        self.assertEqual(
            result["status"], "incomplete"
        )

    def test_invalid_response_type(self):

        self.runner.return_value = "invalid"

        result = self.service.ask("Question")

        self.assertEqual(
            result["status"], "error"
        )

    def test_invalid_tool_trace(self):

        self.runner.return_value[
            "tool_trace"
        ] = "invalid"

        result = self.service.ask("Question")

        self.assertEqual(
            result["status"], "error"
        )

    def test_unknown_status(self):

        self.runner.return_value[
            "status"
        ] = "unknown"

        result = self.service.ask("Question")

        self.assertEqual(
            result["status"], "error"
        )

    def test_refusal_status_preserved(self):

        def runner(question, history):
            return {
                "status": "refused",
                "answer": "Request declined.",
                "tool_trace": [],
                "metrics": {}
            }

        service = AssistantService(runner)

        result = service.ask("Test question")

        self.assertEqual(
            result["status"],
            "refused"
        )

        self.assertEqual(
            result["answer"],
            "Request declined."
        )

    def test_empty_completed_response(self):

        def runner(question, history):
            return {
                "status": "completed",
                "answer": " ",
                "tool_trace": [],
                "metrics": {}
            }

        service = AssistantService(runner)

        result = service.ask("Test question")

        self.assertEqual(
            result["status"],
            "incomplete"
        )

    def test_zero_token_metrics_preserved(self):

        def runner(question, history):
            return {
                "status": "completed",
                "answer": "Test answer",
                "tool_trace": [],
                "metrics": {
                    "input_tokens": 100,
                    "output_tokens": 0,
                    "total_tokens": 100
                }
            }

        service = AssistantService(runner)

        result = service.ask("Test question")

        self.assertEqual(
            result["metrics"]["input_tokens"],
            100
        )

        self.assertEqual(
            result["metrics"]["output_tokens"],
            0
        )

        self.assertEqual(
            result["metrics"]["total_tokens"],
            100
        )

if __name__ == "__main__":
    unittest.main()