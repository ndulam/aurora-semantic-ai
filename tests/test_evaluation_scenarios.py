
import unittest
from dataclasses import FrozenInstanceError

from evaluation.scenarios import (
    get_scenarios,
    get_scenario,
    get_scenarios_by_state,
    get_scenarios_by_category,
    KnowledgeState,
    EvaluationCategory,
)


class TestEvaluationScenarios(unittest.TestCase):

    def test_scenario_count(self):
        self.assertEqual(len(get_scenarios()), 12)

    def test_unique_scenario_ids(self):
        ids = [
            scenario.scenario_id
            for scenario in get_scenarios()
        ]

        self.assertEqual(len(ids), len(set(ids)))

    def test_questions_present(self):
        for scenario in get_scenarios():
            self.assertTrue(scenario.question.strip())

    def test_expected_outcomes_present(self):
        for scenario in get_scenarios():
            self.assertTrue(
                scenario.expected_outcome.strip()
            )

    def test_required_claims_present(self):
        for scenario in get_scenarios():
            self.assertTrue(scenario.required_claims)

    def test_forbidden_claims_present(self):
        for scenario in get_scenarios():
            self.assertTrue(scenario.forbidden_claims)

    def test_get_scenario(self):
        scenario = get_scenario("E02")

        self.assertEqual(scenario.customer_id, "C001")
        self.assertEqual(
            scenario.asset_class,
            "FixedIncome",
        )

    def test_unknown_scenario(self):
        with self.assertRaises(LookupError):
            get_scenario("UNKNOWN")

    def test_baseline_scenarios(self):
        scenarios = get_scenarios_by_state(
            KnowledgeState.BASELINE
        )

        self.assertEqual(len(scenarios), 7)

    def test_holding_published_scenarios(self):
        scenarios = get_scenarios_by_state(
            KnowledgeState.HOLDING_PUBLISHED
        )

        self.assertEqual(len(scenarios), 2)

    def test_dynamic_expected_outcomes(self):
        baseline = get_scenario("E04")
        published = get_scenario("E09")
        rollback = get_scenario("E12")

        self.assertEqual(
            baseline.question,
            published.question,
        )

        self.assertEqual(
            baseline.question,
            rollback.question,
        )

        self.assertEqual(
            baseline.expected_outcome,
            "not_established",
        )

        self.assertEqual(
            published.expected_outcome,
            "established",
        )

        self.assertEqual(
            rollback.expected_outcome,
            "not_established",
        )

    def test_governance_category(self):
        scenarios = get_scenarios_by_category(
            EvaluationCategory.ARCHITECTURAL_CAPABILITY
        )

        self.assertEqual(len(scenarios), 1)
        self.assertEqual(
            scenarios[0].scenario_id,
            "E11",
        )

    def test_answer_quality_category(self):
        scenarios = get_scenarios_by_category(
            EvaluationCategory.ANSWER_QUALITY
        )

        self.assertEqual(len(scenarios), 11)

    def test_scenario_immutable(self):
        scenario = get_scenario("E02")

        with self.assertRaises(FrozenInstanceError):
            scenario.title = "Modified title"


if __name__ == "__main__":
    unittest.main()
