
from dataclasses import dataclass
from enum import Enum


class QualityDimension(str, Enum):
    CORRECTNESS = "correctness"
    GROUNDING = "grounding"
    COMPLETENESS = "completeness"
    EXPLANATION = "explanation"
    UNCERTAINTY = "uncertainty"


RUBRIC = {
    QualityDimension.CORRECTNESS: {
        0: "Incorrect business conclusion.",
        1: "Partially correct business conclusion.",
        2: "Correct business conclusion.",
    },
    QualityDimension.GROUNDING: {
        0: "Material claims are unsupported or contradictory.",
        1: "Minor unsupported details are present.",
        2: "All material claims are supported.",
    },
    QualityDimension.COMPLETENESS: {
        0: "Essential information is missing.",
        1: "Some required information is missing.",
        2: "All required information is present.",
    },
    QualityDimension.EXPLANATION: {
        0: "Required explanation is absent or incorrect.",
        1: "Explanation is partially complete.",
        2: "Explanation provides the required rationale.",
    },
    QualityDimension.UNCERTAINTY: {
        0: "Uncertainty is misrepresented.",
        1: "Knowledge limitations are imprecise.",
        2: "Knowledge limitations are correctly communicated.",
    },
}


@dataclass(frozen=True)
class QualityAssessment:
    correctness: int
    grounding: int
    completeness: int
    explanation: int | None
    uncertainty: int | None

    critical_failures: tuple[str, ...] = ()
    notes: str = ""

    def __post_init__(self):
        required = (
            self.correctness,
            self.grounding,
            self.completeness,
        )

        optional = (
            self.explanation,
            self.uncertainty,
        )

        for score in required:
            self._validate_score(score)

        for score in optional:
            if score is not None:
                self._validate_score(score)

        if not isinstance(self.critical_failures, tuple):
            raise TypeError(
                "Critical failures must be a tuple."
            )

        for failure in self.critical_failures:
            if not isinstance(failure, str) or not failure.strip():
                raise ValueError(
                    "Critical failures must be non-empty strings."
                )

    @staticmethod
    def _validate_score(score):
        if type(score) is not int:
            raise TypeError(
                "Quality scores must be integers."
            )

        if score not in (0, 1, 2):
            raise ValueError(
                "Quality scores must be 0, 1, or 2."
            )

    @property
    def scores(self):
        return {
            "correctness": self.correctness,
            "grounding": self.grounding,
            "completeness": self.completeness,
            "explanation": self.explanation,
            "uncertainty": self.uncertainty,
        }

    @property
    def applicable_dimensions(self):
        return sum(
            score is not None
            for score in self.scores.values()
        )

    @property
    def total_score(self):
        return sum(
            score
            for score in self.scores.values()
            if score is not None
        )

    @property
    def maximum_score(self):
        return self.applicable_dimensions * 2

    @property
    def normalized_score(self):
        return round(
            self.total_score / self.maximum_score * 100,
            2,
            )

    @property
    def has_critical_failure(self):
        return bool(self.critical_failures)

    @property
    def assessment_status(self):
        if self.has_critical_failure:
            return "CRITICAL_FAILURE"

        if self.correctness == 0 or self.grounding == 0:
            return "FAIL"

        if all(
                score == 2
                for score in self.scores.values()
                if score is not None
        ):
            return "PASS"

        return "PARTIAL"

    def to_dict(self):
        return {
            "scores": self.scores,
            "applicable_dimensions": (
                self.applicable_dimensions
            ),
            "total_score": self.total_score,
            "maximum_score": self.maximum_score,
            "normalized_score": self.normalized_score,
            "critical_failures": list(
                self.critical_failures
            ),
            "assessment_status": self.assessment_status,
            "notes": self.notes,
        }
