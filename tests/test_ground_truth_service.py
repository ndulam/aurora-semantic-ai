
import unittest
import json
import runpy

from pathlib import Path
from dataclasses import replace

from rdflib import URIRef

from services.ground_truth_service import (
    GroundTruthService,
    SnapshotIdentity,
)


BASE_DIR = Path(__file__).resolve().parents[1]


class TestGroundTruthService(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        demo = runpy.run_path(
            str(
                BASE_DIR / "demos"
                / "28_snapshot_ground_truth.py"
            )
        )

        cls.generators = demo["build_generators"]()

        cls.specs = {
            spec.scenario_id: spec
            for spec in demo["build_reference_specs"]()
        }

    def generate(self, scenario_id):

        spec = self.specs[scenario_id]

        return self.generators[
            spec.knowledge_state
        ].generate(spec)

    def test_scenario_count(self):

        self.assertEqual(len(self.specs), 12)

    def test_all_references_verified(self):

        for scenario_id in self.specs:

            with self.subTest(scenario=scenario_id):

                record = self.generate(scenario_id)

                self.assertEqual(
                    record["verification_status"],
                    "VERIFIED",
                )

    def test_holdings_reference(self):

        facts = self.generate("E01")["reference_facts"]

        self.assertEqual(
            set(facts["products"]),
            {
                "Aurora US Equity Fund",
                "Aurora Retirement Income Capsule",
            },
        )

    def test_fixed_income_reference(self):

        facts = self.generate("E02")["reference_facts"]

        self.assertTrue(facts["established"])

        self.assertEqual(
            facts["knowledge_type"], "inferred"
        )

        self.assertEqual(
            facts["evidence_path_count"], 1
        )

    def test_multiple_evidence_paths(self):

        facts = self.generate("E03")["reference_facts"]

        self.assertEqual(
            facts["evidence_path_count"], 2
        )

    def test_open_world_semantics(self):

        facts = self.generate("E04")["reference_facts"]

        self.assertFalse(facts["established"])

        self.assertEqual(
            facts["knowledge_type"],
            "not_established",
        )

        self.assertEqual(
            facts["evidence_path_count"], 0
        )

    def test_quantitative_data_unavailable(self):

        facts = self.generate("E05")["reference_facts"]

        self.assertIsNone(
            facts["allocation_percentage"]
        )

        self.assertIsNone(
            facts["exposure_amount"]
        )

    def test_unknown_customer_id(self):

        facts = self.generate("E06")["reference_facts"]

        self.assertFalse(facts["customer_found"])

        self.assertEqual(
            facts["outcome"], "customer_not_found"
        )

    def test_complete_customer_exposure(self):

        facts = self.generate("E07")["reference_facts"]

        self.assertEqual(
            set(facts["asset_classes"]),
            {"Cash", "Equity", "FixedIncome"},
        )

    def test_product_launch_without_holding(self):

        record = self.generate("E08")

        self.assertEqual(
            record["observed_outcome"],
            "not_established",
        )

    def test_holding_published(self):

        record = self.generate("E09")

        self.assertEqual(
            record["observed_outcome"],
            "established",
        )

        self.assertEqual(
            record["snapshot"]["version"], 3
        )

    def test_additional_supporting_evidence(self):

        facts = self.generate("E10")["reference_facts"]

        self.assertEqual(
            facts["evidence_path_count"], 2
        )

    def test_rejection_fixture_preserves_content(self):

        before = self.generate("E09")
        after = self.generate("E11")

        self.assertEqual(
            before["snapshot"]["graph_fingerprint"],
            after["snapshot"]["graph_fingerprint"],
        )

        self.assertEqual(
            before["snapshot"]["activation_revision"],
            after["snapshot"]["activation_revision"],
        )

    def test_rollback_fixture_restores_content(self):

        launch = self.generate("E08")
        rollback = self.generate("E12")

        self.assertEqual(
            launch["snapshot"]["graph_fingerprint"],
            rollback["snapshot"]["graph_fingerprint"],
        )

        self.assertNotEqual(
            launch["snapshot"]["activation_revision"],
            rollback["snapshot"]["activation_revision"],
        )

    def test_outcome_discrepancy(self):

        spec = replace(
            self.specs["E09"],
            expected_outcome="not_established",
        )

        record = self.generators[
            "holding_published"
        ].generate(spec)

        self.assertEqual(
            record["verification_status"],
            "DISCREPANCY",
        )

        self.assertEqual(
            record["discrepancies"][0]["field"],
            "outcome",
        )

    def test_evidence_count_discrepancy(self):

        spec = replace(
            self.specs["E09"],
            expected_path_count=5,
        )

        record = self.generators[
            "holding_published"
        ].generate(spec)

        self.assertEqual(
            record["verification_status"],
            "DISCREPANCY",
        )

        self.assertEqual(
            record["discrepancies"][0]["field"],
            "evidence_path_count",
        )

    def test_product_discrepancy(self):

        spec = replace(
            self.specs["E01"],
            expected_products=("Incorrect Fund",),
        )

        record = self.generators[
            "baseline"
        ].generate(spec)

        self.assertEqual(
            record["verification_status"],
            "DISCREPANCY",
        )

    def test_asset_class_discrepancy(self):

        spec = replace(
            self.specs["E07"],
            expected_asset_classes=("Cash",),
        )

        record = self.generators[
            "baseline"
        ].generate(spec)

        self.assertEqual(
            record["verification_status"],
            "DISCREPANCY",
        )

    def test_wrong_knowledge_state_rejected(self):

        with self.assertRaises(ValueError):

            self.generators["baseline"].generate(
                self.specs["E09"]
            )

    def test_unsupported_reference_type(self):

        spec = replace(
            self.specs["E01"],
            reference_type="unsupported",
        )

        with self.assertRaises(ValueError):

            self.generators["baseline"].generate(spec)

    def test_reference_reproducibility(self):

        first = self.generate("E09")
        second = self.generate("E09")

        self.assertEqual(
            first["reference_id"],
            second["reference_id"],
        )

    def test_different_snapshots_different_references(self):

        baseline = self.generate("E04")
        published = self.generate("E09")

        self.assertNotEqual(
            baseline["reference_id"],
            published["reference_id"],
        )

        self.assertNotEqual(
            baseline["snapshot"]["graph_fingerprint"],
            published["snapshot"]["graph_fingerprint"],
        )

    def test_graph_mutation_detected(self):

        knowledge = self.generators["baseline"].knowledge

        generator = GroundTruthService(
            knowledge,
            SnapshotIdentity(1, 0, "baseline"),
        )

        triple = (
            URIRef("https://example.org/test#Subject"),
            URIRef("https://example.org/test#Predicate"),
            URIRef("https://example.org/test#Object"),
        )

        knowledge.asserted.add(triple)

        try:

            with self.assertRaises(RuntimeError):

                generator.generate(self.specs["E01"])

        finally:

            knowledge.asserted.remove(triple)

    def test_json_serialization(self):

        record = self.generate("E09")

        restored = json.loads(json.dumps(record))

        self.assertEqual(
            restored["reference_id"],
            record["reference_id"],
        )

    def test_generation_does_not_modify_graph(self):

        generator = self.generators["baseline"]

        before = generator._fingerprint()

        generator.generate(self.specs["E01"])

        after = generator._fingerprint()

        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
