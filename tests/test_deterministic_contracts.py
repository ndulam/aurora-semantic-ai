
import json
import unittest

from dataclasses import FrozenInstanceError

from evaluation.deterministic_contracts import (
    CheckStatus,
    CheckCategory,
    DeterministicCheckResult,
)


class TestDeterministicContracts(unittest.TestCase):

    def make_result(self, **changes):

        values = {
            "check_id": "portfolio_mention",
            "category": CheckCategory.EVIDENCE,
            "status": CheckStatus.PASS,
            "description": "Portfolio mention detected.",
            "expected": ("PF101",),
            "observed": ("PF101",),
        }

        values.update(changes)

        return DeterministicCheckResult(
            **values
        )

    def test_valid_result(self):

        result = self.make_result()

        self.assertEqual(
            result.status,
            CheckStatus.PASS,
        )

    def test_status_values(self):

        self.assertEqual(
            {status.value for status in CheckStatus},
            {
                "PASS",
                "FAIL",
                "REVIEW",
                "NOT_APPLICABLE",
                "NOT_EVALUATED",
            },
        )

    def test_category_values(self):

        self.assertEqual(
            len(CheckCategory),
            6,
        )

    def test_empty_check_id_rejected(self):

        with self.assertRaises(ValueError):

            self.make_result(check_id=" ")

    def test_invalid_category_rejected(self):

        with self.assertRaises(TypeError):

            self.make_result(
                category="invalid"
            )

    def test_invalid_status_rejected(self):

        with self.assertRaises(TypeError):

            self.make_result(
                status="invalid"
            )

    def test_empty_description_rejected(self):

        with self.assertRaises(ValueError):

            self.make_result(
                description=""
            )

    def test_list_rejected(self):

        with self.assertRaises(TypeError):

            self.make_result(
                expected=["PF101"]
            )

    def test_empty_expected_value_rejected(self):

        with self.assertRaises(ValueError):

            self.make_result(
                expected=("",)
            )

    def test_invalid_notes_rejected(self):

        with self.assertRaises(TypeError):

            self.make_result(notes=None)

    def test_result_is_immutable(self):

        result = self.make_result()

        with self.assertRaises(
                FrozenInstanceError
        ):

            result.status = CheckStatus.FAIL

    def test_json_serialization(self):

        result = self.make_result()

        encoded = json.dumps(
            result.to_dict()
        )

        decoded = json.loads(encoded)

        self.assertEqual(
            decoded["status"],
            "PASS",
        )

        self.assertEqual(
            decoded["expected"],
            ["PF101"],
        )


if __name__ == "__main__":

    unittest.main()
