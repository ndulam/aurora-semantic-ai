
import json
import unittest

from unittest.mock import Mock

from services.automated_evaluation_service import (
    AutomatedEvaluationService,
)

from services.asserted_context_service import (
    AssertedContextService,
)


def comparison_factory(knowledge_service):

    comparison = Mock()

    comparison.knowledge_service = knowledge_service

    context_service = AssertedContextService(
        knowledge_service
    )

    def make_result(mode, context=None):

        return {
            "mode": mode,
            "status": "success",
            "answer": "Simulated test response.",
            "model": "mock-model",
            "context": context,
            "tool_trace": [],
            "metrics": {
                "api_calls": 0,
                "tool_calls": 0,
            },
        }

    comparison.run_mode_a.side_effect = (
        lambda question: make_result("A")
    )

    comparison.run_mode_b.side_effect = (
        lambda question, customer_id: make_result(
            "B",
            context_service.get_customer_context(
                customer_id
            ),
        )
    )

    comparison.run_mode_c.side_effect = (
        lambda question: make_result("C")
    )

    return comparison


class TestAutomatedEvaluationService(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.factory = Mock(
            side_effect=comparison_factory
        )

        cls.evaluator = AutomatedEvaluationService(
            comparison_factory=cls.factory,
            trials=1,
            execution_mode="offline_mock",
        )

        cls.dataset = cls.evaluator.run()

        cls.executions = cls.dataset["executions"]

        cls.references = {
            record["scenario_id"]: record
            for record in cls.dataset[
                "ground_truth"
            ]["records"]
        }

    def get_execution(
            self,
            scenario_id,
            mode,
    ):

        return next(
            record
            for record in self.executions
            if record["scenario_id"] == scenario_id
            and record["mode"] == mode
        )

    def get_products(self, scenario_id):

        record = self.get_execution(
            scenario_id, "B"
        )

        return {
            product["product_name"]
            for portfolio in record[
                "context"
            ]["portfolios"]
            for product in portfolio["held_products"]
        }

    def test_total_execution_count(self):

        self.assertEqual(
            self.dataset["total_executions"], 33
        )

    def test_all_references_preserved(self):

        self.assertEqual(
            len(self.references), 12
        )

    def test_all_references_verified(self):

        self.assertEqual(
            self.dataset[
                "ground_truth"
            ]["verified_references"],
            12,
        )

    def test_architecture_coverage(self):

        for mode in ("A", "B", "C"):

            records = [
                record
                for record in self.executions
                if record["mode"] == mode
            ]

            self.assertEqual(len(records), 11)

    def test_governance_excluded_from_ai(self):

        self.assertNotIn(
            "E11",
            {
                record["scenario_id"]
                for record in self.executions
            },
        )

    def test_governance_verified(self):

        self.assertEqual(
            self.references["E11"][
                "observed_outcome"
            ],
            "publication_blocked",
        )

    def test_reference_identity_preserved(self):

        for record in self.executions:

            reference = self.references[
                record["scenario_id"]
            ]

            self.assertEqual(
                record["reference_id"],
                reference["reference_id"],
            )

    def test_snapshot_version_preserved(self):

        for record in self.executions:

            snapshot = self.references[
                record["scenario_id"]
            ]["snapshot"]

            self.assertEqual(
                record["knowledge_version"],
                snapshot["version"],
            )

    def test_activation_revision_preserved(self):

        for record in self.executions:

            snapshot = self.references[
                record["scenario_id"]
            ]["snapshot"]

            self.assertEqual(
                record["activation_revision"],
                snapshot["activation_revision"],
            )

    def test_graph_fingerprint_preserved(self):

        for record in self.executions:

            snapshot = self.references[
                record["scenario_id"]
            ]["snapshot"]

            self.assertEqual(
                record["graph_fingerprint"],
                snapshot["graph_fingerprint"],
            )

    def test_baseline_context(self):

        self.assertEqual(
            self.get_products("E04"),
            {"Aurora Bond Fund"},
        )

    def test_product_launch_context(self):

        self.assertEqual(
            self.get_products("E08"),
            {"Aurora Bond Fund"},
        )

    def test_holding_published_context(self):

        self.assertEqual(
            self.get_products("E09"),
            {
                "Aurora Bond Fund",
                "Aurora Global Diversified Income Fund",
            },
        )

    def test_rollback_context(self):

        self.assertEqual(
            self.get_products("E12"),
            {"Aurora Bond Fund"},
        )

    def test_unknown_customer_context(self):

        record = self.get_execution(
            "E06", "B"
        )

        self.assertFalse(
            record["context"]["customer_found"]
        )

        self.assertEqual(
            record["context"]["portfolios"], []
        )

    def test_mode_a_has_no_enterprise_context(self):

        for record in self.executions:

            if record["mode"] == "A":

                self.assertIsNone(
                    record["context"]
                )

    def test_unique_execution_ids(self):

        self.assertEqual(
            len({
                record["execution_id"]
                for record in self.executions
            }),
            33,
        )

    def test_single_run_identity(self):

        self.assertEqual(
            {
                record["run_id"]
                for record in self.executions
            },
            {self.dataset["run_id"]},
        )

    def test_success_summary(self):

        for mode in ("A", "B", "C"):

            summary = self.dataset[
                "architecture_summary"
            ][mode]

            self.assertEqual(
                summary["successful_executions"],
                11,
            )

            self.assertEqual(
                summary["execution_success_rate"],
                100.0,
            )

    def test_factory_receives_only_knowledge(self):

        self.assertEqual(
            self.factory.call_count, 11
        )

        for call in self.factory.call_args_list:

            self.assertEqual(len(call.args), 1)

            self.assertEqual(call.kwargs, {})

            self.assertTrue(
                hasattr(call.args[0], "asserted")
            )

    def test_no_answer_quality_scoring(self):

        self.assertFalse(
            self.dataset[
                "experiment_configuration"
            ]["answer_scoring_performed"]
        )

        for record in self.executions:

            self.assertNotIn(
                "accuracy_score", record
            )

    def test_no_api_requests(self):

        self.assertEqual(
            sum(
                record["metrics"]["api_calls"]
                for record in self.executions
            ),
            0,
        )

    def test_dataset_serialization(self):

        restored = json.loads(
            json.dumps(self.dataset)
        )

        self.assertEqual(
            restored["total_executions"], 33
        )

    def test_invalid_trial_count(self):

        for trials in (0, -1, True, 1.5):

            with self.subTest(trials=trials):

                with self.assertRaises(ValueError):

                    AutomatedEvaluationService(
                        comparison_factory,
                        trials=trials,
                    )

    def test_invalid_factory(self):

        with self.assertRaises(TypeError):

            AutomatedEvaluationService(None)

    def test_run_cannot_be_reused(self):

        with self.assertRaises(RuntimeError):

            self.evaluator.run()

    def test_multiple_trials(self):

        evaluator = AutomatedEvaluationService(
            comparison_factory,
            trials=2,
            execution_mode="offline_mock",
        )

        dataset = evaluator.run()

        self.assertEqual(
            dataset["total_executions"], 66
        )

        self.assertEqual(
            {
                record["trial"]
                for record in dataset["executions"]
            },
            {1, 2},
        )

    def test_wrong_snapshot_binding_rejected(self):

        def incorrect_factory(knowledge_service):

            comparison = comparison_factory(
                knowledge_service
            )

            comparison.knowledge_service = object()

            return comparison

        evaluator = AutomatedEvaluationService(
            incorrect_factory
        )

        with self.assertRaises(RuntimeError):

            evaluator.run()


if __name__ == "__main__":

    unittest.main()
