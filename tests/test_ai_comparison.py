import json
import unittest

from unittest.mock import Mock
from types import SimpleNamespace

from services.enterprise_knowledge_service import (
    EnterpriseKnowledgeService
)

from services.comparison_scenarios import (
    get_scenarios,
    get_scenario,
)

from services.asserted_context_service import (
    AssertedContextService
)

from services.ai_comparison_service import (
    AIComparisonService
)


class TestAIComparison(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.knowledge_service = (
            EnterpriseKnowledgeService()
        )

    def setUp(self):

        self.client = Mock()

        self.client.responses.create.return_value = (
            SimpleNamespace(
                status="completed",
                model="test-model",
                output_text="Test answer",
                output=[],
                usage=SimpleNamespace(
                    input_tokens=100,
                    output_tokens=20,
                    total_tokens=120,
                ),
            )
        )

        self.agent_runner = Mock(
            return_value={
                "status": "completed",
                "answer": "Semantic answer",
                "tool_trace": [
                    {
                        "name": "resolve_customer",
                        "arguments": {
                            "query": "John Smith"
                        },
                        "result": {
                            "status": "success"
                        },
                    }
                ],
                "metrics": {
                    "api_calls": 2,
                    "tool_calls": 1,
                    "input_tokens": 200,
                    "output_tokens": 40,
                    "total_tokens": 240,
                },
            }
        )

        self.service = AIComparisonService(
            self.knowledge_service,
            self.agent_runner,
            client=self.client,
            model="test-model",
        )

    def test_scenario_count(self):

        self.assertEqual(
            len(get_scenarios()),
            7
        )

    def test_unknown_scenario(self):

        with self.assertRaises(LookupError):

            get_scenario("INVALID")

    def test_asserted_customer_context(self):

        service = AssertedContextService(
            self.knowledge_service
        )

        context = service.get_customer_context(
            "C001"
        )

        self.assertTrue(
            context["customer_found"]
        )

        self.assertEqual(
            context["customer"]["customer_name"],
            "John Smith"
        )

    def test_asserted_holdings(self):

        context = (
            self.service.context_service
            .get_customer_context("C001")
        )

        products = context[
            "portfolios"
        ][0]["held_products"]

        self.assertEqual(
            len(products), 2
        )

    def test_inferred_conclusions_excluded(self):

        context = (
            self.service.context_service
            .get_customer_context("C001")
        )

        serialized = json.dumps(context)

        self.assertNotIn(
            "customerHasExposureTo",
            serialized
        )

        self.assertNotIn(
            "portfolioHasExposureTo",
            serialized
        )

        self.assertNotIn(
            "supporting_axioms",
            serialized
        )

    def test_unknown_customer_context(self):

        context = (
            self.service.context_service
            .get_customer_context("C999")
        )

        self.assertFalse(
            context["customer_found"]
        )

    def test_mode_a_no_context(self):

        result = self.service.run_mode_a(
            "Test question"
        )

        self.assertIsNone(
            result["context"]
        )

        request = (
            self.client.responses.create
            .call_args.kwargs
        )

        self.assertEqual(
            request["input"],
            "Test question"
        )

    def test_mode_b_context_supplied(self):

        result = self.service.run_mode_b(
            "Test question",
            "C001"
        )

        self.assertTrue(
            result["context"]["customer_found"]
        )

        request = (
            self.client.responses.create
            .call_args.kwargs
        )

        self.assertIn(
            "John Smith",
            request["input"]
        )

    def test_mode_c_independent_history(self):

        self.service.run_mode_c(
            "Test question"
        )

        self.agent_runner.assert_called_once_with(
            "Test question",
            history=[]
        )

    def test_mode_c_tool_trace(self):

        result = self.service.run_mode_c(
            "Test question"
        )

        self.assertEqual(
            len(result["tool_trace"]),
            1
        )

    def test_token_metrics(self):

        result = self.service.run_mode_a(
            "Test question"
        )

        self.assertEqual(
            result["metrics"]["total_tokens"],
            120
        )

    def test_missing_token_usage(self):

        self.client.responses.create.return_value.usage = (
            None
        )

        result = self.service.run_mode_a(
            "Test question"
        )

        self.assertIsNone(
            result["metrics"]["total_tokens"]
        )

    def test_complete_comparison(self):

        comparison = self.service.compare(
            get_scenario("S02")
        )

        self.assertEqual(
            len(comparison["results"]),
            3
        )

        self.assertEqual(
            [
                result["mode"]
                for result in comparison["results"]
            ],
            ["A", "B", "C"]
        )

        self.assertEqual(
            self.client.responses.create.call_count,
            2
        )

    def test_expected_answer_not_supplied(self):

        scenario = get_scenario("S02")

        scenario["expected"] = (
            "SECRET_REFERENCE_ANSWER"
        )

        self.service.compare(scenario)

        for call in (
                self.client.responses.create
                        .call_args_list
        ):

            self.assertNotIn(
                "SECRET_REFERENCE_ANSWER",
                call.kwargs["input"]
            )

        self.agent_runner.assert_called_once_with(
            scenario["question"],
            history=[]
        )

    def test_failure_isolation(self):

        self.client.responses.create.side_effect = (
            RuntimeError("Simulated failure")
        )

        comparison = self.service.compare(
            get_scenario("S02")
        )

        statuses = [
            result["status"]
            for result in comparison["results"]
        ]

        self.assertEqual(
            statuses,
            ["error", "error", "completed"]
        )

    def test_graph_not_modified(self):

        before = set(
            self.knowledge_service.asserted
        )

        self.service.compare(
            get_scenario("S02")
        )

        after = set(
            self.knowledge_service.asserted
        )

        self.assertEqual(
            before,
            after
        )


if __name__ == "__main__":

    unittest.main()