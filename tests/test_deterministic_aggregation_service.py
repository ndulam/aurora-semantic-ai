
import json
import unittest

from services.deterministic_aggregation_service import (
    DeterministicAggregationService,
)


class TestDeterministicAggregationService(
    unittest.TestCase
):

    def setUp(self):

        self.service = (
            DeterministicAggregationService()
        )

    def record(
            self,
            mode="A",
            scenario_id="E01",
            status="EVALUATED",
            checks=None,
    ):

        return {
            "mode": mode,
            "scenario_id": scenario_id,
            "evaluation_status": status,
            "checks": checks or [],
        }

    def mention(
            self,
            expected,
            observed,
            category="evidence",
    ):

        return {
            "check_id": "product_mentions",
            "category": category,
            "status": (
                "PASS"
                if set(expected) <= set(observed)
                else "REVIEW"
            ),
            "expected": expected,
            "observed": observed,
        }

    def overall(self, records):

        return self.service.summarize(
            records
        )["overall"]

    def test_total_executions(self):

        result = self.overall([
            self.record(),
            self.record(mode="B"),
        ])

        self.assertEqual(
            result["total_executions"], 2
        )

    def test_architecture_grouping(self):

        result = self.service.summarize([
            self.record(mode="A"),
            self.record(mode="C"),
        ])

        self.assertEqual(
            result["architectures"]["A"][
                "total_executions"
            ],
            1,
        )

        self.assertEqual(
            result["architectures"]["B"][
                "total_executions"
            ],
            0,
        )

    def test_evaluation_coverage(self):

        result = self.overall([
            self.record(),
            self.record(status="NOT_EVALUATED"),
        ])

        self.assertEqual(
            result["evaluation_coverage_percentage"],
            50.0,
        )

    def test_partial_evaluation_counted(self):

        result = self.overall([
            self.record(
                status="PARTIALLY_EVALUATED"
            ),
        ])

        self.assertEqual(
            result["evaluated_answers"], 1
        )

        self.assertEqual(
            result["partially_evaluated_answers"], 1
        )

    def test_invalid_reference_count(self):

        result = self.overall([
            self.record(status="INVALID_REFERENCE"),
        ])

        self.assertEqual(
            result["invalid_reference_answers"], 1
        )

        self.assertEqual(
            result["evaluated_answers"], 0
        )

    def test_review_rate(self):

        result = self.overall([
            self.record(checks=[
                self.mention(["Fund A"], [])
            ]),
            self.record(),
        ])

        self.assertEqual(
            result["review_rate_percentage"], 50.0
        )

    def test_multiple_reviews_count_once(self):

        result = self.overall([
            self.record(checks=[
                self.mention(["Fund A"], []),
                self.mention(["Fund B"], []),
            ])
        ])

        self.assertEqual(
            result["answers_requiring_review"], 1
        )

        self.assertEqual(
            result["check_status_counts"]["REVIEW"], 2
        )

    def test_review_denominator(self):

        result = self.overall([
            self.record(checks=[
                self.mention(["Fund A"], [])
            ]),
            self.record(status="NOT_EVALUATED"),
        ])

        self.assertEqual(
            result["review_rate_percentage"], 100.0
        )

    def test_micro_coverage(self):

        result = self.overall([
            self.record(checks=[
                self.mention(["A", "B", "C"], ["A"])
            ]),
            self.record(checks=[
                self.mention(["D"], ["D"])
            ]),
        ])

        self.assertEqual(
            result["mention_coverage"][
                "micro_coverage_percentage"
            ],
            50.0,
        )

    def test_macro_coverage(self):

        result = self.overall([
            self.record(checks=[
                self.mention(["A", "B", "C"], ["A"])
            ]),
            self.record(checks=[
                self.mention(["D"], ["D"])
            ]),
        ])

        self.assertEqual(
            result["mention_coverage"][
                "macro_coverage_percentage"
            ],
            66.67,
        )

    def test_missing_mentions(self):

        result = self.overall([
            self.record(checks=[
                self.mention(["A", "B"], ["A"])
            ])
        ])

        self.assertEqual(
            result["mention_coverage"][
                "missing_mentions"
            ],
            1,
        )

    def test_duplicate_mentions_removed(self):

        result = self.overall([
            self.record(checks=[
                self.mention(
                    ["A", "A"],
                    ["A", "A"],
                )
            ])
        ])

        self.assertEqual(
            result["mention_coverage"][
                "expected_mentions"
            ],
            1,
        )

    def test_unexpected_mentions_not_counted(self):

        result = self.overall([
            self.record(checks=[
                self.mention(["A"], ["A", "B"])
            ])
        ])

        self.assertEqual(
            result["mention_coverage"][
                "observed_mentions"
            ],
            1,
        )

    def test_reference_checks_excluded(self):

        result = self.overall([
            self.record(checks=[
                self.mention(
                    ["reference_id"],
                    ["reference_id"],
                    category="reference",
                )
            ])
        ])

        self.assertIsNone(
            result["mention_coverage"][
                "micro_coverage_percentage"
            ]
        )

    def test_not_evaluated_mentions_excluded(self):

        result = self.overall([
            self.record(checks=[
                {
                    "check_id": "products",
                    "category": "entity",
                    "status": "NOT_EVALUATED",
                    "expected": ["A"],
                    "observed": [],
                }
            ])
        ])

        self.assertEqual(
            result["mention_coverage"][
                "expected_mentions"
            ],
            0,
        )

    def test_quantitative_review_count(self):

        result = self.overall([
            self.record(checks=[
                {
                    "check_id": "quantitative",
                    "category": "quantitative",
                    "status": "REVIEW",
                }
            ])
        ])

        self.assertEqual(
            result[
                "answers_with_quantitative_reviews"
            ],
            1,
        )

    def test_boundary_review_count(self):

        result = self.overall([
            self.record(checks=[
                {
                    "check_id": "uncertainty",
                    "category": "knowledge_boundary",
                    "status": "REVIEW",
                }
            ])
        ])

        self.assertEqual(
            result["answers_with_boundary_reviews"],
            1,
        )

    def test_check_distributions(self):

        result = self.overall([
            self.record(checks=[
                self.mention(["A"], ["A"])
            ]),
            self.record(checks=[
                self.mention(["A"], [])
            ]),
        ])

        self.assertEqual(
            result["check_distributions"][
                "product_mentions"
            ],
            {"PASS": 1, "REVIEW": 1},
        )

    def test_scenario_grouping(self):

        result = self.service.summarize([
            self.record(scenario_id="E02"),
            self.record(scenario_id="E09"),
        ])

        self.assertEqual(
            set(result["scenarios"]),
            {"E02", "E09"},
        )

    def test_governance_separate(self):

        result = self.service.summarize(
            [self.record()],
            [{
                "evaluation_status":
                    "GOVERNANCE_VERIFIED"
            }],
        )

        self.assertEqual(
            result["overall"]["total_executions"],
            1,
        )

        self.assertEqual(
            result["governance"]["verified"], 1
        )

    def test_empty_group(self):

        result = self.overall([])

        self.assertIsNone(
            result["evaluation_coverage_percentage"]
        )

        self.assertIsNone(
            result["review_rate_percentage"]
        )

    def test_unknown_mode_rejected(self):

        with self.assertRaises(ValueError):

            self.service.summarize([
                self.record(mode="D")
            ])

    def test_no_answer_quality_score(self):

        result = self.service.summarize([])

        self.assertFalse(
            result["answer_quality_scored"]
        )

    def test_json_serialization(self):

        result = self.service.summarize([
            self.record()
        ])

        self.assertEqual(
            json.loads(json.dumps(result)),
            result,
        )


if __name__ == "__main__":

    unittest.main()
