
import re
import unicodedata


class DeterministicTextService:

    PERCENTAGE_PATTERN = re.compile(
        r"(?<![\w.,])"
        r"[+-]?\d+(?:[.,]\d+)?"
        r"\s*(?:%|percent(?:age)?\b)",
        re.IGNORECASE,
    )

    CURRENCY_PATTERN = re.compile(
        r"(?:[$€£]\s*\d[\d,]*(?:\.\d+)?)"
        r"|"
        r"(?:\b(?:USD|EUR|GBP)\s+"
        r"\d[\d,]*(?:\.\d+)?)",
        re.IGNORECASE,
    )

    ALLOCATION_LIMITATION_PHRASES = (
        "cannot determine the percentage",
        "cannot determine the allocation",
        "percentage is not available",
        "allocation is not available",
        "insufficient information",
        "insufficient data",
        "allocation data is not provided",
        "allocation data is unavailable",
        "exact percentage cannot be determined",
        "do not show how much",
        "not enough information",
        "cannot calculate",
    )

    OPEN_WORLD_PHRASES = (
        "not established",
        "cannot establish",
        "cannot confirm",
        "cannot verify",
        "no evidence",
        "not supported by the available",
        "available records do not establish",
        "available records do not show",
        "insufficient evidence",
        "not demonstrated",
        "not documented",
        "not indicated",
    )

    @staticmethod
    def _require_text(text):

        if not isinstance(text, str):

            raise TypeError(
                "Text must be a string."
            )

    @classmethod
    def normalize(cls, text):

        cls._require_text(text)

        text = unicodedata.normalize(
            "NFKC", text
        )

        # Convert camel-case business concepts,
        # such as FixedIncome, into words.
        text = re.sub(
            r"(?<=[a-z])(?=[A-Z])",
            " ",
            text,
        )

        text = text.casefold()

        # Normalize punctuation and whitespace.
        text = re.sub(
            r"[\W_]+",
            " ",
            text,
        )

        return " ".join(text.split())

    @classmethod
    def contains_phrase(cls, text, phrase):

        normalized_text = cls.normalize(text)

        normalized_phrase = cls.normalize(
            phrase
        )

        if not normalized_phrase:

            raise ValueError(
                "Search phrase must not be empty."
            )

        pattern = (
                r"(?<!\w)"
                + re.escape(normalized_phrase)
                + r"(?!\w)"
        )

        return (
                re.search(
                    pattern,
                    normalized_text,
                )
                is not None
        )

    @classmethod
    def find_mentions(cls, text, expected):

        cls._require_text(text)

        if isinstance(expected, str):

            raise TypeError(
                "Expected phrases must be a collection."
            )

        observed = []
        missing = []

        unique_expected = list(
            dict.fromkeys(expected)
        )

        for phrase in unique_expected:

            if cls.contains_phrase(
                    text, phrase
            ):

                observed.append(phrase)

            else:

                missing.append(phrase)

        return {
            "expected": unique_expected,
            "observed": observed,
            "missing": missing,
            "coverage_percentage": (
                round(
                    len(observed)
                    / len(unique_expected)
                    * 100,
                    2,
                    )
                if unique_expected else None
            ),
        }

    @classmethod
    def find_percentage_mentions(cls, text):

        cls._require_text(text)

        text = unicodedata.normalize(
            "NFKC", text
        )

        return [
            {
                "text": match.group(),
                "start": match.start(),
                "end": match.end(),
            }
            for match in
            cls.PERCENTAGE_PATTERN.finditer(text)
        ]

    @classmethod
    def find_currency_mentions(cls, text):

        cls._require_text(text)

        text = unicodedata.normalize(
            "NFKC", text
        )

        return [
            {
                "text": match.group(),
                "start": match.start(),
                "end": match.end(),
            }
            for match in
            cls.CURRENCY_PATTERN.finditer(text)
        ]

    @classmethod
    def find_allocation_limitations(cls, text):

        return cls.find_mentions(
            text,
            cls.ALLOCATION_LIMITATION_PHRASES,
        )["observed"]

    @classmethod
    def find_open_world_indicators(cls, text):

        return cls.find_mentions(
            text,
            cls.OPEN_WORLD_PHRASES,
        )["observed"]
