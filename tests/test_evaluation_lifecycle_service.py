
import unittest
import json

from dataclasses import replace

from evaluation.scenarios import (
    get_scenarios,
    get_scenario,
    EvaluationCategory,
    KnowledgeState,
)

from services.evaluation_lifecycle_service import (
    EvaluationLifecycleService,
)

from services.ground_truth_service import (
    GroundTruthService,
    SnapshotIdentity,
)

from services.knowledge_snapshot_manager import (
    KnowledgeSnapshotManager,
)


class TestEvaluationLifecycleService(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.lifecycle = EvaluationLifecycleService()

        cls.dataset = cls.lifecycle.run()

        cls.records = {
            record["scenario_id"]: record
            for record in cls.dataset["records"]
        }

    def test_reference_count(self):

        self.assertEqual(
            self.dataset["total_references"], 12
        )

    def test_all_references_verified(self):

        self.assertEqual(
            self.dataset["verified_references"], 12
        )

        self.assertEqual(
            self.dataset["discrepancy_count"], 0
        )

    def test_catalog_scenario_identity(self):

        self.assertEqual(
            set(self.records),
            {
                scenario.scenario_id
                for scenario in get_scenarios()
            },
        )

    def test_original_questions_preserved(self):

        for scenario in get_scenarios():

            with self.subTest(
                    scenario=scenario.scenario_id
            ):

                self.assertEqual(
                    self.records[
                        scenario.scenario_id
                    ]["question"],
                    scenario.question,
                )

    def test_original_outcomes_preserved(self):

        for scenario in get_scenarios():

            record = self.records[scenario.scenario_id]

            self.assertEqual(
                record["expected_outcome"],
                scenario.expected_outcome,
            )

            self.assertEqual(
                record["observed_outcome"],
                scenario.expected_outcome,
            )

    def test_required_claims_preserved(self):

        for scenario in get_scenarios():

            self.assertEqual(
                self.records[
                    scenario.scenario_id
                ]["required_claims"],
                list(scenario.required_claims),
            )

    def test_forbidden_claims_preserved(self):

        for scenario in get_scenarios():

            self.assertEqual(
                self.records[
                    scenario.scenario_id
                ]["forbidden_claims"],
                list(scenario.forbidden_claims),
            )

    def test_explanation_requirement_preserved(self):

        for scenario in get_scenarios():

            self.assertEqual(
                self.records[
                    scenario.scenario_id
                ]["explanation_required"],
                scenario.explanation_required,
            )

    def test_actual_customer_resolution(self):

        facts = self.records["E06"]["reference_facts"]

        self.assertEqual(
            facts["customer_query"],
            "Michael Brown",
        )

        self.assertEqual(
            facts["resolution_status"],
            "not_found",
        )

        self.assertFalse(facts["customer_found"])

    def test_existing_customer_resolution(self):

        manager = KnowledgeSnapshotManager()

        generator = GroundTruthService(
            manager.active_service,
            SnapshotIdentity(
                manager.active_version,
                manager.revision,
                "baseline",
            ),
        )

        scenario = replace(
            get_scenario("E06"),
            customer_query="John Smith",
            expected_outcome="customer_found",
        )

        record = generator.generate_for_scenario(
            scenario
        )

        self.assertEqual(
            record["reference_facts"][
                "resolution_status"
            ],
            "resolved",
        )

        self.assertEqual(
            record["reference_facts"][
                "resolution_result"
            ]["customer"]["customer_id"],
            "C001",
        )

    def test_governance_category(self):

        self.assertEqual(
            self.records["E11"]["category"],
            EvaluationCategory
            .ARCHITECTURAL_CAPABILITY.value,
            )

    def test_candidate_rejected(self):

        facts = self.records["E11"]["reference_facts"]

        self.assertEqual(
            facts["candidate_status"], "REJECTED"
        )

        self.assertTrue(
            facts["checks"]["candidate_rejected"]
        )

    def test_publication_actually_blocked(self):

        facts = self.records["E11"]["reference_facts"]

        self.assertTrue(
            facts["checks"]["publication_blocked"]
        )

        self.assertIsNotNone(
            facts["publication_error"]
        )

    def test_rejection_preserves_active_knowledge(self):

        facts = self.records["E11"]["reference_facts"]

        self.assertTrue(
            facts["checks"][
                "active_knowledge_unchanged"
            ]
        )

        self.assertEqual(
            facts["before_snapshot"],
            facts["after_snapshot"],
        )

    def test_baseline_equity_not_established(self):

        self.assertEqual(
            self.records["E04"]["observed_outcome"],
            "not_established",
        )

    def test_product_launch_isolation(self):

        self.assertEqual(
            self.records["E08"]["observed_outcome"],
            "not_established",
        )

    def test_published_holding_establishes_exposure(self):

        self.assertEqual(
            self.records["E09"]["observed_outcome"],
            "established",
        )

    def test_additional_evidence_products(self):

        facts = self.records["E10"]["reference_facts"]

        products = {
            path["product_name"]
            for path in facts["evidence_paths"]
        }

        self.assertEqual(
            products,
            {
                "Aurora Bond Fund",
                "Aurora Global Diversified Income Fund",
            },
        )

    def test_rollback_removes_established_equity(self):

        self.assertEqual(
            self.records["E12"]["observed_outcome"],
            "not_established",
        )

    def test_rollback_restores_graph_content(self):

        before = self.records["E08"]["snapshot"]

        after = self.records["E12"]["snapshot"]

        self.assertEqual(
            before["graph_fingerprint"],
            after["graph_fingerprint"],
        )

        self.assertEqual(
            before["version"],
            after["version"],
        )

        self.assertNotEqual(
            before["activation_revision"],
            after["activation_revision"],
        )

    def test_actual_activation_history(self):

        events = self.dataset["activation_events"]

        actual = [
            (
                event["action"],
                event["version"],
                event["revision"],
            )
            for event in events
        ]

        self.assertEqual(
            actual,
            [
                ("INITIALIZE", 1, 0),
                ("PUBLISH", 2, 1),
                ("PUBLISH", 3, 2),
                ("ROLLBACK", 2, 3),
            ],
        )

    def test_lifecycle_event_count(self):

        self.assertEqual(
            len(self.dataset["lifecycle_events"]), 5
        )

    def test_evidence_product_discrepancy(self):

        manager = KnowledgeSnapshotManager()

        generator = GroundTruthService(
            manager.active_service,
            SnapshotIdentity(1, 0, "baseline"),
        )

        scenario = replace(
            get_scenario("E02"),
            expected_evidence_products=(
                "Incorrect Financial Product",
            ),
        )

        record = generator.generate_for_scenario(
            scenario
        )

        self.assertEqual(
            record["verification_status"],
            "DISCREPANCY",
        )

        self.assertIn(
            "evidence_products",
            {
                item["field"]
                for item in record["discrepancies"]
            },
        )

    def test_governance_not_routed_to_answer_generator(self):

        manager = KnowledgeSnapshotManager()

        generator = GroundTruthService(
            manager.active_service,
            SnapshotIdentity(
                1,
                0,
                KnowledgeState.BASELINE.value,
            ),
        )

        with self.assertRaises(ValueError):

            generator.generate_for_scenario(
                get_scenario("E11")
            )

    def test_dataset_serialization(self):

        restored = json.loads(
            json.dumps(self.dataset)
        )

        self.assertEqual(
            restored["total_references"], 12
        )

    def test_evaluation_run_cannot_be_reused(self):

        with self.assertRaises(RuntimeError):

            self.lifecycle.run()


if __name__ == "__main__":
    unittest.main()
