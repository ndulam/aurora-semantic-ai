import unittest

from unittest.mock import Mock

from services.assistant_adapter import (
    create_agent_runner
)


class TestAssistantAdapter(unittest.TestCase):

    def setUp(self):

        self.agent = Mock()

        self.agent.ask.return_value = {
            "status": "completed",
            "answer": "John has fixed-income exposure.",
            "model": "test-model",
            "tool_trace": [
                {
                    "round": 1,
                    "call_id": "call_1",
                    "tool": "resolve_customer",
                    "arguments": {
                        "query": "John Smith"
                    },
                    "result": {
                        "status": "success",
                        "result": {
                            "customer_id": "C001"
                        }
                    },
                    "execution_seconds": 0.001
                }
            ],
            "statistics": {
                "api_calls": 2,
                "tool_calls": 1,
                "input_tokens": 200,
                "output_tokens": 40,
                "total_tokens": 240,
                "elapsed_seconds": 1.25
            }
        }

        self.runner = create_agent_runner(
            self.agent
        )

    def test_answer_preserved(self):

        result = self.runner(
            "Question",
            []
        )

        self.assertEqual(
            result["status"],
            "completed"
        )

        self.assertEqual(
            result["answer"],
            "John has fixed-income exposure."
        )

    def test_tool_name_normalized(self):

        result = self.runner(
            "Question",
            []
        )

        call = result["tool_trace"][0]

        self.assertEqual(
            call["name"],
            "resolve_customer"
        )

        self.assertEqual(
            call["tool"],
            "resolve_customer"
        )

    def test_token_metrics_preserved(self):

        result = self.runner(
            "Question",
            []
        )

        metrics = result["metrics"]

        self.assertEqual(
            metrics["input_tokens"], 200
        )

        self.assertEqual(
            metrics["output_tokens"], 40
        )

        self.assertEqual(
            metrics["total_tokens"], 240
        )

    def test_execution_metrics_preserved(self):

        result = self.runner(
            "Question",
            []
        )

        metrics = result["metrics"]

        self.assertEqual(
            metrics["api_calls"], 2
        )

        self.assertEqual(
            metrics["tool_calls"], 1
        )

        self.assertEqual(
            metrics["elapsed_seconds"], 1.25
        )

    def test_history_forwarded(self):

        history = [
            {
                "role": "user",
                "content": "Tell me about John."
            }
        ]

        self.runner(
            "Does he have cash exposure?",
            history
        )

        self.agent.ask.assert_called_once_with(
            "Does he have cash exposure?",
            history=history
        )

    def test_nested_tool_result_preserved(self):

        result = self.runner(
            "Question",
            []
        )

        customer = (
            result["tool_trace"][0]
            ["result"]["result"]
        )

        self.assertEqual(
            customer["customer_id"],
            "C001"
        )

    def test_original_trace_not_modified(self):

        self.runner(
            "Question",
            []
        )

        original_call = (
            self.agent.ask.return_value
            ["tool_trace"][0]
        )

        self.assertNotIn(
            "name",
            original_call
        )

    def test_missing_metrics(self):

        self.agent.ask.return_value.pop(
            "statistics"
        )

        result = self.runner(
            "Question",
            []
        )

        self.assertEqual(
            result["metrics"],
            {}
        )


if __name__ == "__main__":
    unittest.main()