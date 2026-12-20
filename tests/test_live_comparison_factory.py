
import unittest

from unittest.mock import Mock, patch

from services.live_comparison_factory import (
    LiveComparisonFactory,
)

from services.assistant_adapter import (
    create_agent_runner,
)


class TestLiveComparisonFactory(unittest.TestCase):

    def setUp(self):

        self.client = Mock()

        self.knowledge = Mock()

        self.model = "test-model"

    def test_injected_client_preserved(self):

        factory = LiveComparisonFactory(
            client=self.client,
            model=self.model,
        )

        self.assertIs(
            factory.client,
            self.client,
        )

    def test_model_preserved(self):

        factory = LiveComparisonFactory(
            client=self.client,
            model=self.model,
        )

        self.assertEqual(
            factory.model,
            self.model,
        )

    @patch(
        "services.live_comparison_factory"
        ".validate_openai_config"
    )
    @patch(
        "services.live_comparison_factory.OpenAI"
    )
    def test_default_client_configuration(
            self,
            openai_class,
            validate_config,
    ):

        factory = LiveComparisonFactory(
            model=self.model
        )

        validate_config.assert_called_once()

        self.assertEqual(
            openai_class.call_args.kwargs[
                "max_retries"
            ],
            0,
        )

        self.assertEqual(
            openai_class.call_args.kwargs[
                "timeout"
            ],
            60.0,
        )

        self.assertIs(
            factory.client,
            openai_class.return_value,
        )

    @patch(
        "services.live_comparison_factory"
        ".validate_openai_config"
    )
    def test_injected_client_skips_validation(
            self,
            validate_config,
    ):

        LiveComparisonFactory(
            client=self.client,
            model=self.model,
        )

        validate_config.assert_not_called()

    def test_invalid_model_rejected(self):

        with self.assertRaises(ValueError):

            LiveComparisonFactory(
                client=self.client,
                model="   ",
            )

    @patch(
        "services.live_comparison_factory"
        ".AIComparisonService"
    )
    @patch(
        "services.live_comparison_factory"
        ".create_agent_runner"
    )
    @patch(
        "services.live_comparison_factory"
        ".OpenAIAgent"
    )
    def test_agent_receives_active_knowledge(
            self,
            agent_class,
            adapter,
            comparison_class,
    ):

        factory = LiveComparisonFactory(
            client=self.client,
            model=self.model,
        )

        factory(self.knowledge)

        agent_class.assert_called_once_with(
            knowledge_service=self.knowledge,
            client=self.client,
            model=self.model,
        )

    @patch(
        "services.live_comparison_factory"
        ".AIComparisonService"
    )
    @patch(
        "services.live_comparison_factory"
        ".create_agent_runner"
    )
    @patch(
        "services.live_comparison_factory"
        ".OpenAIAgent"
    )
    def test_comparison_receives_same_configuration(
            self,
            agent_class,
            adapter,
            comparison_class,
    ):

        factory = LiveComparisonFactory(
            client=self.client,
            model=self.model,
        )

        result = factory(self.knowledge)

        adapter.assert_called_once_with(
            agent_class.return_value
        )

        comparison_class.assert_called_once_with(
            knowledge_service=self.knowledge,
            agent_runner=adapter.return_value,
            client=self.client,
            model=self.model,
        )

        self.assertIs(
            result,
            comparison_class.return_value,
        )

    @patch(
        "services.live_comparison_factory"
        ".AIComparisonService"
    )
    @patch(
        "services.live_comparison_factory"
        ".OpenAIAgent"
    )
    def test_factory_creates_fresh_services(
            self,
            agent_class,
            comparison_class,
    ):

        factory = LiveComparisonFactory(
            client=self.client,
            model=self.model,
        )

        first_knowledge = Mock()

        second_knowledge = Mock()

        factory(first_knowledge)

        factory(second_knowledge)

        self.assertEqual(
            agent_class.call_count,
            2,
        )

        self.assertEqual(
            comparison_class.call_count,
            2,
        )

        self.assertIs(
            agent_class.call_args_list[0].kwargs[
                "knowledge_service"
            ],
            first_knowledge,
        )

        self.assertIs(
            agent_class.call_args_list[1].kwargs[
                "knowledge_service"
            ],
            second_knowledge,
        )


class TestLiveAgentAdapter(unittest.TestCase):

    def setUp(self):

        self.agent = Mock()

        self.agent.ask.return_value = {
            "status": "completed",
            "answer": "Example agent answer.",
            "model": "test-model",
            "statistics": {
                "api_calls": 2,
                "tool_calls": 1,
                "input_tokens": 200,
                "output_tokens": 50,
                "total_tokens": 250,
            },
            "tool_trace": [
                {
                    "tool": "resolve_customer",
                    "arguments": {
                        "query": "John Smith"
                    },
                    "result": {
                        "customer_id": "C001"
                    },
                }
            ],
        }

        self.runner = create_agent_runner(
            self.agent
        )

    def test_model_identity_forwarded(self):

        result = self.runner(
            "Example question",
            history=[],
        )

        self.assertEqual(
            result["model"],
            "test-model",
        )

    def test_missing_model_supported(self):

        self.agent.ask.return_value.pop(
            "model"
        )

        result = self.runner(
            "Example question"
        )

        self.assertIsNone(
            result["model"]
        )

    def test_history_forwarded(self):

        history = [
            {
                "role": "user",
                "content": "Previous question",
            }
        ]

        self.runner(
            "Current question",
            history=history,
        )

        self.agent.ask.assert_called_once_with(
            "Current question",
            history=history,
        )

    def test_metrics_forwarded(self):

        result = self.runner(
            "Example question"
        )

        self.assertEqual(
            result["metrics"]["total_tokens"],
            250,
        )

        self.assertEqual(
            result["metrics"]["api_calls"],
            2,
        )

    def test_tool_trace_normalized(self):

        result = self.runner(
            "Example question"
        )

        call = result["tool_trace"][0]

        self.assertEqual(
            call["name"],
            "resolve_customer",
        )

        self.assertEqual(
            call["result"]["customer_id"],
            "C001",
        )

    def test_execution_status_preserved(self):

        result = self.runner(
            "Example question"
        )

        self.assertEqual(
            result["status"],
            "completed",
        )

    def test_answer_preserved(self):

        result = self.runner(
            "Example question"
        )

        self.assertEqual(
            result["answer"],
            "Example agent answer.",
        )


if __name__ == "__main__":

    unittest.main()
