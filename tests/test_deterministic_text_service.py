
import unittest

from services.deterministic_text_service import (
    DeterministicTextService,
)


class TestDeterministicTextService(unittest.TestCase):

    def setUp(self):

        self.service = DeterministicTextService()

    def test_case_normalization(self):

        self.assertEqual(
            self.service.normalize("EQUITY"),
            "equity",
        )

    def test_hyphen_normalization(self):

        self.assertEqual(
            self.service.normalize("fixed-income"),
            "fixed income",
        )

    def test_camel_case_normalization(self):

        self.assertEqual(
            self.service.normalize("FixedIncome"),
            "fixed income",
        )

    def test_whitespace_normalization(self):

        self.assertEqual(
            self.service.normalize(
                " Aurora   Bond \n Fund "
            ),
            "aurora bond fund",
        )

    def test_unicode_normalization(self):

        self.assertEqual(
            self.service.normalize("ＰＦ１０１"),
            "pf101",
        )

    def test_punctuation_normalization(self):

        self.assertEqual(
            self.service.normalize(
                "**Aurora Bond Fund**"
            ),
            "aurora bond fund",
        )

    def test_phrase_match(self):

        self.assertTrue(
            self.service.contains_phrase(
                "John owns portfolio PF101.",
                "PF101",
            )
        )

    def test_case_insensitive_match(self):

        self.assertTrue(
            self.service.contains_phrase(
                "john smith",
                "John Smith",
            )
        )

    def test_identifier_boundary(self):

        self.assertFalse(
            self.service.contains_phrase(
                "Portfolio PF1010",
                "PF101",
            )
        )

    def test_word_boundary(self):

        self.assertFalse(
            self.service.contains_phrase(
                "Inequity",
                "Equity",
            )
        )

    def test_fixed_income_variations(self):

        for text in (
                "FixedIncome",
                "fixed-income",
                "Fixed Income",
        ):

            with self.subTest(text=text):

                self.assertTrue(
                    self.service.contains_phrase(
                        text,
                        "FixedIncome",
                    )
                )

    def test_empty_phrase_rejected(self):

        with self.assertRaises(ValueError):

            self.service.contains_phrase(
                "Some answer",
                " ",
            )

    def test_invalid_text_rejected(self):

        with self.assertRaises(TypeError):

            self.service.normalize(None)

    def test_all_mentions_detected(self):

        result = self.service.find_mentions(
            "John Smith owns PF101.",
            ["John Smith", "PF101"],
        )

        self.assertEqual(
            result["coverage_percentage"],
            100.0,
        )

    def test_missing_mentions(self):

        result = self.service.find_mentions(
            "John Smith",
            ["John Smith", "PF101"],
        )

        self.assertEqual(
            result["missing"],
            ["PF101"],
        )

        self.assertEqual(
            result["coverage_percentage"],
            50.0,
        )

    def test_duplicate_expected_phrases(self):

        result = self.service.find_mentions(
            "PF101",
            ["PF101", "PF101"],
        )

        self.assertEqual(
            result["expected"],
            ["PF101"],
        )

    def test_empty_expected_phrases(self):

        result = self.service.find_mentions(
            "Some answer",
            [],
        )

        self.assertIsNone(
            result["coverage_percentage"]
        )

    def test_string_collection_rejected(self):

        with self.assertRaises(TypeError):

            self.service.find_mentions(
                "PF101",
                "PF101",
            )

    def test_percentage_symbol(self):

        result = (
            self.service.find_percentage_mentions(
                "Equity exposure is 40%."
            )
        )

        self.assertEqual(
            result[0]["text"],
            "40%",
        )

    def test_decimal_percentage(self):

        result = (
            self.service.find_percentage_mentions(
                "Exposure is 12.5 percent."
            )
        )

        self.assertEqual(
            result[0]["text"],
            "12.5 percent",
        )

    def test_multiple_percentages(self):

        result = (
            self.service.find_percentage_mentions(
                "40% equity and 60% fixed income."
            )
        )

        self.assertEqual(
            len(result),
            2,
        )

    def test_identifier_not_percentage(self):

        result = (
            self.service.find_percentage_mentions(
                "Portfolio PF101"
            )
        )

        self.assertEqual(result, [])

    def test_currency_symbol(self):

        result = (
            self.service.find_currency_mentions(
                "The exposure is $25,000."
            )
        )

        self.assertEqual(
            result[0]["text"],
            "$25,000",
        )

    def test_currency_code(self):

        result = (
            self.service.find_currency_mentions(
                "The value is USD 250000."
            )
        )

        self.assertEqual(
            result[0]["text"],
            "USD 250000",
        )

    def test_allocation_limitation(self):

        result = (
            self.service.find_allocation_limitations(
                "There is insufficient data "
                "to establish the allocation."
            )
        )

        self.assertIn(
            "insufficient data",
            result,
        )

    def test_open_world_indicator(self):

        result = (
            self.service.find_open_world_indicators(
                "Equity exposure is not established."
            )
        )

        self.assertIn(
            "not established",
            result,
        )

    def test_negation_does_not_remove_mentions(self):

        result = self.service.find_mentions(
            "John does not own PF101.",
            ["PF101"],
        )

        self.assertEqual(
            result["coverage_percentage"],
            100.0,
        )

    def test_negated_percentage_still_detected(self):

        result = (
            self.service.find_percentage_mentions(
                "We cannot establish 40% exposure."
            )
        )

        self.assertEqual(
            result[0]["text"],
            "40%",
        )


if __name__ == "__main__":

    unittest.main()
