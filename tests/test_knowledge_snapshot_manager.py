import unittest

from pathlib import Path

from services.knowledge_snapshot_manager import (
    KnowledgeSnapshotManager
)

from services.knowledge_evolution_service import (
    KnowledgeEvolutionService
)


BASE_DIR = Path(__file__).resolve().parents[1]

CHANGES = BASE_DIR / "data" / "changes"

PRODUCT = CHANGES / "01_new_product.ttl"

HOLDING = CHANGES / "02_sarah_new_holding.ttl"

INVALID = CHANGES / "03_invalid_product.ttl"


class TestKnowledgeSnapshotManager(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.evolution = KnowledgeEvolutionService()

    def setUp(self):

        self.manager = KnowledgeSnapshotManager(
            evolution_service=self.evolution
        )

    def publish_product(self):

        self.manager.evaluate_candidate(
            [PRODUCT],
            "Product launch"
        )

        return self.manager.publish_candidate()

    def publish_holding(self):

        self.manager.evaluate_candidate(
            [PRODUCT, HOLDING],
            "New holding"
        )

        return self.manager.publish_candidate()

    def equity_established(self):

        result = (
            self.manager.active_service
            .explain_customer_exposure(
                "C002",
                "Equity"
            )
        )

        return result["established"]

    def test_initial_version(self):

        self.assertEqual(
            self.manager.active_version,
            1
        )

    def test_initial_revision(self):

        self.assertEqual(
            self.manager.revision,
            0
        )

    def test_initial_graph(self):

        self.assertEqual(
            len(self.manager.active_service.asserted),
            114
        )

    def test_candidate_evaluation_isolated(self):

        original = self.manager.active_service

        candidate = self.manager.evaluate_candidate(
            [PRODUCT, HOLDING],
            "New holding"
        )

        self.assertEqual(
            candidate["result"]["status"],
            "ACCEPTED"
        )

        self.assertIs(
            self.manager.active_service,
            original
        )

        self.assertFalse(
            self.equity_established()
        )

    def test_publish_product(self):

        self.publish_product()

        self.assertEqual(
            self.manager.active_version,
            2
        )

        self.assertEqual(
            len(self.manager.active_service.asserted),
            121
        )

    def test_publish_holding(self):

        self.publish_product()

        self.publish_holding()

        self.assertEqual(
            self.manager.active_version,
            3
        )

        self.assertTrue(
            self.equity_established()
        )

    def test_revision_increases(self):

        self.publish_product()

        self.assertEqual(
            self.manager.revision,
            1
        )

    def test_rejected_candidate_cannot_publish(self):

        self.manager.evaluate_candidate(
            [INVALID],
            "Invalid product"
        )

        with self.assertRaises(ValueError):

            self.manager.publish_candidate()

        self.assertEqual(
            self.manager.active_version,
            1
        )

    def test_rejection_preserves_active_service(self):

        self.publish_holding()

        original = self.manager.active_service

        self.manager.evaluate_candidate(
            [PRODUCT, HOLDING, INVALID],
            "Invalid product"
        )

        with self.assertRaises(ValueError):

            self.manager.publish_candidate()

        self.assertIs(
            self.manager.active_service,
            original
        )

        self.assertTrue(
            self.equity_established()
        )

    def test_publish_without_candidate(self):

        with self.assertRaises(RuntimeError):

            self.manager.publish_candidate()

    def test_discard_candidate(self):

        self.manager.evaluate_candidate(
            [PRODUCT],
            "Product launch"
        )

        self.manager.discard_candidate()

        self.assertIsNone(
            self.manager.get_candidate()
        )

    def test_rollback(self):

        self.publish_product()

        self.publish_holding()

        self.manager.rollback(2)

        self.assertEqual(
            self.manager.active_version,
            2
        )

        self.assertFalse(
            self.equity_established()
        )

    def test_restore_previous_snapshot(self):

        self.publish_product()

        self.publish_holding()

        self.manager.rollback(2)

        self.manager.rollback(3)

        self.assertTrue(
            self.equity_established()
        )

    def test_rollback_unknown_version(self):

        with self.assertRaises(LookupError):

            self.manager.rollback(999)

    def test_rollback_invalidates_candidate(self):

        self.publish_product()

        self.manager.evaluate_candidate(
            [PRODUCT, HOLDING],
            "New holding"
        )

        self.manager.rollback(1)

        self.assertIsNone(
            self.manager.get_candidate()
        )

        with self.assertRaises(RuntimeError):

            self.manager.publish_candidate()

    def test_version_not_reused_after_rollback(self):

        self.publish_product()

        self.publish_holding()

        self.manager.rollback(1)

        snapshot = self.publish_product()

        self.assertEqual(
            snapshot.version,
            4
        )

    def test_correction_publication(self):

        self.publish_product()

        self.publish_holding()

        self.publish_product()

        self.assertFalse(
            self.equity_established()
        )

        self.assertEqual(
            len(self.manager.active_service.asserted),
            121
        )

    def test_history(self):

        self.publish_product()

        self.publish_holding()

        history = self.manager.get_history()

        self.assertEqual(
            len(history),
            3
        )

        active = [
            snapshot
            for snapshot in history
            if snapshot["active"]
        ]

        self.assertEqual(
            len(active),
            1
        )

        self.assertEqual(
            active[0]["version"],
            3
        )

    def test_activation_events(self):

        self.publish_product()

        self.manager.rollback(1)

        events = self.manager.get_events()

        self.assertEqual(
            [event["action"] for event in events],
            [
                "INITIALIZE",
                "PUBLISH",
                "ROLLBACK",
            ]
        )

    def test_candidate_report_isolated(self):

        candidate = self.manager.evaluate_candidate(
            [PRODUCT],
            "Product launch"
        )

        candidate["result"]["status"] = "REJECTED"

        snapshot = self.manager.publish_candidate()

        self.assertEqual(
            snapshot.version,
            2
        )


if __name__ == "__main__":

    unittest.main()