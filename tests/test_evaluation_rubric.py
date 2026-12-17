
import unittest

from evaluation.rubric import (
    QualityAssessment,
    QualityDimension,
    RUBRIC,
)


class TestEvaluationRubric(unittest.TestCase):

    def test_rubric_dimensions(self):
        self.assertEqual(len(RUBRIC), 5)

    def test_rubric_score_definitions(self):
        for dimension in QualityDimension:
            self.assertEqual(
                set(RUBRIC[dimension]),
                {0, 1, 2},
            )

    def test_perfect_score(self):
        result = QualityAssessment(2, 2, 2, 2, 2)

        self.assertEqual(result.total_score, 10)
        self.assertEqual(result.maximum_score, 10)
        self.assertEqual(result.normalized_score, 100)
        self.assertEqual(result.assessment_status, "PASS")

    def test_partial_score(self):
        result = QualityAssessment(2, 2, 1, 1, 2)

        self.assertEqual(result.total_score, 8)
        self.assertEqual(result.normalized_score, 80)
        self.assertEqual(
            result.assessment_status,
            "PARTIAL",
        )

    def test_not_applicable_dimensions(self):
        result = QualityAssessment(
            2, 2, 2, None, None
        )

        self.assertEqual(
            result.applicable_dimensions,
            3,
        )

        self.assertEqual(result.maximum_score, 6)
        self.assertEqual(result.total_score, 6)
        self.assertEqual(result.normalized_score, 100)

    def test_zero_not_treated_as_not_applicable(self):
        result = QualityAssessment(2, 2, 2, 0, 2)

        self.assertEqual(
            result.applicable_dimensions,
            5,
        )

        self.assertEqual(result.maximum_score, 10)
        self.assertEqual(result.total_score, 8)

    def test_critical_failure_overrides_score(self):
        result = QualityAssessment(
            2, 2, 2, 2, 2,
            critical_failures=("Material error",),
        )

        self.assertEqual(result.normalized_score, 100)

        self.assertEqual(
            result.assessment_status,
            "CRITICAL_FAILURE",
        )

    def test_incorrect_answer_fails(self):
        result = QualityAssessment(0, 2, 2, 2, 2)

        self.assertEqual(result.assessment_status, "FAIL")

    def test_ungrounded_answer_fails(self):
        result = QualityAssessment(2, 0, 2, 2, 2)

        self.assertEqual(result.assessment_status, "FAIL")

    def test_invalid_high_score(self):
        with self.assertRaises(ValueError):
            QualityAssessment(3, 2, 2, 2, 2)

    def test_invalid_negative_score(self):
        with self.assertRaises(ValueError):
            QualityAssessment(-1, 2, 2, 2, 2)

    def test_invalid_string_score(self):
        with self.assertRaises(TypeError):
            QualityAssessment("2", 2, 2, 2, 2)

    def test_invalid_boolean_score(self):
        with self.assertRaises(TypeError):
            QualityAssessment(True, 2, 2, 2, 2)

    def test_required_dimension_cannot_be_none(self):
        with self.assertRaises(TypeError):
            QualityAssessment(None, 2, 2, 2, 2)

    def test_invalid_optional_score(self):
        with self.assertRaises(ValueError):
            QualityAssessment(2, 2, 2, 5, None)

    def test_invalid_critical_failure_type(self):
        with self.assertRaises(TypeError):
            QualityAssessment(
                2, 2, 2, 2, 2,
                critical_failures="Material error",
            )

    def test_empty_critical_failure(self):
        with self.assertRaises(ValueError):
            QualityAssessment(
                2, 2, 2, 2, 2,
                critical_failures=("",),
            )

    def test_serialization(self):
        result = QualityAssessment(
            2, 2, 2, None, None,
            notes="Human assessment",
        )

        data = result.to_dict()

        self.assertEqual(data["total_score"], 6)
        self.assertEqual(data["maximum_score"], 6)
        self.assertEqual(data["normalized_score"], 100)
        self.assertEqual(
            data["assessment_status"],
            "PASS",
        )
        self.assertEqual(
            data["notes"],
            "Human assessment",
        )
        self.assertEqual(data["critical_failures"], [])


if __name__ == "__main__":
    unittest.main()
