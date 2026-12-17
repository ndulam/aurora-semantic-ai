
import unittest

from pathlib import Path
from unittest.mock import patch

from ui import resources

from services.knowledge_snapshot_manager import (
    KnowledgeSnapshotManager
)


BASE_DIR = Path(__file__).resolve().parents[1]

CHANGES = BASE_DIR / "data" / "changes"

PRODUCT = CHANGES / "01_new_product.ttl"

HOLDING = CHANGES / "02_sarah_new_holding.ttl"

INVALID = CHANGES / "03_invalid_product.ttl"


class TestKnowledgeResources(unittest.TestCase):

    def setUp(self):

        self.state = {}

        self.state_patch = patch.object(
            resources.st,
            "session_state",
            self.state,
        )

        self.state_patch.start()

        self.addCleanup(
            self.state_patch.stop
        )

        self.manager = (
            resources.get_snapshot_manager()
        )

        resources.synchronize_knowledge()

    def publish_holding(self):

        self.manager.evaluate_candidate(
            [PRODUCT, HOLDING],
            "Sarah acquires new product"
        )

        return self.manager.publish_candidate()

    def test_manager_reused(self):

        self.assertIs(
            resources.get_snapshot_manager(),
            self.manager
        )

    def test_service_is_active_service(self):

        self.assertIs(
            resources.get_knowledge_service(),
            self.manager.active_service
        )

    def test_publication_changes_service(self):

        original = (
            resources.get_knowledge_service()
        )

        self.publish_holding()

        current = (
            resources.get_knowledge_service()
        )

        self.assertIsNot(
            original,
            current
        )

        self.assertIs(
            current,
            self.manager.active_service
        )

    def test_candidate_preserves_conversation(self):

        self.state[
            "aurora_assistant_messages"
        ] = ["Existing conversation"]

        self.manager.evaluate_candidate(
            [PRODUCT],
            "Product launch"
        )

        resources.synchronize_knowledge()

        self.assertEqual(
            self.state[
                "aurora_assistant_messages"
            ],
            ["Existing conversation"]
        )

    def test_publication_clears_conversation(self):

        self.state[
            "aurora_assistant_messages"
        ] = ["Old conversation"]

        self.publish_holding()

        resources.synchronize_knowledge()

        self.assertNotIn(
            "aurora_assistant_messages",
            self.state
        )

    def test_publication_clears_comparison(self):

        self.state["comparison_results"] = {
            "old": True
        }

        self.publish_holding()

        resources.synchronize_knowledge()

        self.assertNotIn(
            "comparison_results",
            self.state
        )

    def test_rejection_preserves_resources(self):

        original = (
            resources.get_knowledge_service()
        )

        self.state[
            "aurora_assistant_messages"
        ] = ["Existing conversation"]

        self.manager.evaluate_candidate(
            [INVALID],
            "Invalid product"
        )

        resources.synchronize_knowledge()

        self.assertIs(
            resources.get_knowledge_service(),
            original
        )

        self.assertIn(
            "aurora_assistant_messages",
            self.state
        )

    def test_rollback_clears_resources(self):

        self.publish_holding()

        resources.synchronize_knowledge()

        self.state["comparison_results"] = {
            "old": True
        }

        self.manager.rollback(1)

        resources.synchronize_knowledge()

        self.assertNotIn(
            "comparison_results",
            self.state
        )

    def test_refresh_preserves_snapshot(self):

        self.publish_holding()

        resources.synchronize_knowledge()

        original = self.manager.active_service

        resources.refresh_knowledge()

        self.assertIs(
            resources.get_knowledge_service(),
            original
        )

        self.assertEqual(
            self.manager.active_version,
            2
        )

    def test_reset_reloads_baseline(self):

        self.publish_holding()

        new_manager = (
            resources.reset_knowledge()
        )

        self.assertIsNot(
            new_manager,
            self.manager
        )

        self.assertEqual(
            new_manager.active_version,
            1
        )

        self.assertEqual(
            len(new_manager.get_history()),
            1
        )

        self.assertEqual(
            len(new_manager.active_service.asserted),
            114
        )

    @patch("services.openai_agent.OpenAIAgent")
    def test_agent_reused_without_change(
            self,
            agent_class,
    ):

        first = resources.get_ai_agent()

        second = resources.get_ai_agent()

        self.assertIs(first, second)

        self.assertEqual(
            agent_class.call_count,
            1
        )

    @patch("services.openai_agent.OpenAIAgent")
    def test_agent_rebuilt_after_publication(
            self,
            agent_class,
    ):

        agent_class.side_effect = (
            lambda service: object()
        )

        first = resources.get_ai_agent()

        self.publish_holding()

        second = resources.get_ai_agent()

        self.assertIsNot(first, second)

        self.assertEqual(
            agent_class.call_count,
            2
        )

        agent_class.assert_called_with(
            self.manager.active_service
        )

    @patch("services.openai_agent.OpenAIAgent")
    def test_agent_rebuilt_after_rollback(
            self,
            agent_class,
    ):

        agent_class.side_effect = (
            lambda service: object()
        )

        self.publish_holding()

        first = resources.get_ai_agent()

        self.manager.rollback(1)

        second = resources.get_ai_agent()

        self.assertIsNot(first, second)

        agent_class.assert_called_with(
            self.manager.active_service
        )

    def test_session_isolation(self):

        self.publish_holding()

        with patch.object(
                resources.st,
                "session_state",
                {},
        ):

            other_manager = (
                resources.get_snapshot_manager()
            )

            self.assertIsNot(
                other_manager,
                self.manager
            )

            self.assertEqual(
                other_manager.active_version,
                1
            )

        self.assertEqual(
            self.manager.active_version,
            2
        )


if __name__ == "__main__":

    unittest.main()
