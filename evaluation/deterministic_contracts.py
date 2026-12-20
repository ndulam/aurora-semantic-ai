
from dataclasses import dataclass
from enum import Enum


class CheckStatus(str, Enum):

    PASS = "PASS"
    FAIL = "FAIL"
    REVIEW = "REVIEW"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    NOT_EVALUATED = "NOT_EVALUATED"


class CheckCategory(str, Enum):

    EXECUTION = "execution"
    REFERENCE = "reference"
    ENTITY = "entity"
    EVIDENCE = "evidence"
    QUANTITATIVE = "quantitative"
    KNOWLEDGE_BOUNDARY = "knowledge_boundary"


@dataclass(frozen=True)
class DeterministicCheckResult:

    check_id: str
    category: CheckCategory
    status: CheckStatus
    description: str

    expected: tuple[str, ...] = ()
    observed: tuple[str, ...] = ()
    missing: tuple[str, ...] = ()

    notes: str = ""

    def __post_init__(self):

        if (
                not isinstance(self.check_id, str)
                or not self.check_id.strip()
        ):
            raise ValueError(
                "Check ID must be a non-empty string."
            )

        if not isinstance(
                self.category, CheckCategory
        ):
            raise TypeError(
                "Invalid check category."
            )

        if not isinstance(
                self.status, CheckStatus
        ):
            raise TypeError(
                "Invalid check status."
            )

        if (
                not isinstance(self.description, str)
                or not self.description.strip()
        ):
            raise ValueError(
                "Description must be non-empty."
            )

        for field_name in (
                "expected",
                "observed",
                "missing",
        ):

            values = getattr(self, field_name)

            if not isinstance(values, tuple):

                raise TypeError(
                    f"{field_name} must be a tuple."
                )

            if any(
                    not isinstance(value, str)
                    or not value.strip()
                    for value in values
            ):

                raise ValueError(
                    f"{field_name} must contain "
                    "non-empty strings."
                )

        if not isinstance(self.notes, str):

            raise TypeError(
                "Notes must be a string."
            )

    def to_dict(self):

        return {
            "check_id": self.check_id,
            "category": self.category.value,
            "status": self.status.value,
            "description": self.description,
            "expected": list(self.expected),
            "observed": list(self.observed),
            "missing": list(self.missing),
            "notes": self.notes,
        }
