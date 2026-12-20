
import json
import unittest

from copy import deepcopy

from services.deterministic_evaluation_service import (
    DeterministicEvaluationService,
)


class TestDeterministicEvaluationService(
    unittest.TestCase
):

    def setUp(self):

        self.service = (
            DeterministicEvaluationService()
        )

        self.reference = {
            "scenario_id": "E02",
            "reference_id": "reference-002",
            "category": "answer_quality",
            "question": (
                "Why does John Smith have "
                "fixed-income exposure?"
            ),
            "knowledge_state": "baseline",
            "verification_status": "VERIFIED",
            "explanation_required": True,
            "snapshot": {
                "version": 1,
                "activation_revision": 0,
                "graph_fingerprint": "graph-v1",
            },
            "reference_facts": {
                "outcome": "established",
                "asset_class": "FixedIncome",
                "evidence_paths": [
                    {
                        "portfolio_id": "PF101",
                        "product_name": (
                            "Aurora Retirement "
                            "Income Capsule"
                        ),
                    }
                ],
            },
        }

        self.execution = {
            "execution_id": "execution-002",
            "run_id": "run-001",
            "scenario_id": "E02",
            "reference_id": "reference-002",
            "mode": "C",
            "trial": 1,
            "question": self.reference["question"],
            "knowledge_state": "baseline",
            "knowledge_version": 1,
            "activation_revision": 0,
            "graph_fingerprint": "graph-v1",
            "status": "success",
            "answer": (
                "John Smith owns PF101, which holds "
                "the Aurora Retirement Income Capsule. "
                "The product provides fixed-income "
                "exposure."
            ),
        }

    def evaluate(self):

        return self.service.evaluate(
            self.execution,
            self.reference,
        )

    def get_check(self, result, check_id):

        return next(
            check
            for check in result["checks"]
            if check["check_id"] == check_id
        )

    def set_outcome(self, outcome, **facts):

        self.reference["reference_facts"] = {
            "outcome": outcome,
            **facts,
        }

    def make_governance_reference(self):

        return {
            "scenario_id": "E11",
            "reference_id": "reference-011",
            "category": "architectural_capability",
            "verification_status": "VERIFIED",
            "reference_facts": {
                "outcome": "publication_blocked",
                "checks": {
                    "candidate_rejected": True,
                    "publication_blocked": True,
                    "active_knowledge_unchanged": True,
                },
            },
        }

    def test_successful_evaluation(self):

        result = self.evaluate()

        self.assertEqual(
            result["evaluation_status"],
            "EVALUATED",
        )

    def test_reference_identity_passes(self):

        check = self.get_check(
            self.evaluate(),
            "reference_identity",
        )

        self.assertEqual(check["status"], "PASS")

    def test_reference_identity_mismatch(self):

        self.execution["reference_id"] = "wrong"

        self.assertEqual(
            self.evaluate()["evaluation_status"],
            "INVALID_REFERENCE",
        )

    def test_scenario_identity_mismatch(self):

        self.execution["scenario_id"] = "E09"

        self.assertEqual(
            self.evaluate()["evaluation_status"],
            "INVALID_REFERENCE",
        )

    def test_question_mismatch(self):

        self.execution["question"] = "Different question"

        self.assertEqual(
            self.evaluate()["evaluation_status"],
            "INVALID_REFERENCE",
        )

    def test_knowledge_state_mismatch(self):

        self.execution["knowledge_state"] = (
            "holding_published"
        )

        self.assertEqual(
            self.evaluate()["evaluation_status"],
            "INVALID_REFERENCE",
        )

    def test_snapshot_version_mismatch(self):

        self.execution["knowledge_version"] = 3

        self.assertEqual(
            self.evaluate()["evaluation_status"],
            "INVALID_REFERENCE",
        )

    def test_activation_revision_mismatch(self):

        self.execution["activation_revision"] = 3

        self.assertEqual(
            self.evaluate()["evaluation_status"],
            "INVALID_REFERENCE",
        )

    def test_fingerprint_mismatch(self):

        self.execution["graph_fingerprint"] = "wrong"

        self.assertEqual(
            self.evaluate()["evaluation_status"],
            "INVALID_REFERENCE",
        )

    def test_missing_identity_rejected(self):

        del self.execution["reference_id"]
        del self.reference["reference_id"]

        self.assertEqual(
            self.evaluate()["evaluation_status"],
            "INVALID_REFERENCE",
        )

    def test_unverified_reference_rejected(self):

        self.reference["verification_status"] = (
            "DISCREPANCY"
        )

        self.assertEqual(
            self.evaluate()["evaluation_status"],
            "INVALID_REFERENCE",
        )

    def test_failed_execution_not_evaluated(self):

        self.execution["status"] = "error"

        self.assertEqual(
            self.evaluate()["evaluation_status"],
            "NOT_EVALUATED",
        )

    def test_empty_answer_not_evaluated(self):

        self.execution["answer"] = " "

        self.assertEqual(
            self.evaluate()["evaluation_status"],
            "NOT_EVALUATED",
        )

    def test_expected_product_detected(self):

        check = self.get_check(
            self.evaluate(),
            "supporting_product_mentions",
        )

        self.assertEqual(check["status"], "PASS")

    def test_expected_portfolio_detected(self):

        check = self.get_check(
            self.evaluate(),
            "supporting_portfolio_mentions",
        )

        self.assertEqual(check["status"], "PASS")

    def test_asset_class_detected(self):

        check = self.get_check(
            self.evaluate(),
            "expected_asset_class_mention",
        )

        self.assertEqual(check["status"], "PASS")

    def test_missing_product_requires_review(self):

        self.execution["answer"] = (
            "John has fixed-income exposure."
        )

        check = self.get_check(
            self.evaluate(),
            "supporting_product_mentions",
        )

        self.assertEqual(check["status"], "REVIEW")

    def test_multiple_evidence_paths(self):

        paths = self.reference[
            "reference_facts"
        ]["evidence_paths"]

        paths.append({
            "portfolio_id": "PF101",
            "product_name": "New Income Fund",
        })

        result = self.evaluate()

        check = self.get_check(
            result,
            "supporting_product_mentions",
        )

        self.assertEqual(
            check["missing"],
            ["New Income Fund"],
        )

        self.assertEqual(check["status"], "REVIEW")

    def test_duplicate_portfolios_removed(self):

        paths = self.reference[
            "reference_facts"
        ]["evidence_paths"]

        paths.append(deepcopy(paths[0]))

        check = self.get_check(
            self.evaluate(),
            "supporting_portfolio_mentions",
        )

        self.assertEqual(
            check["expected"],
            ["PF101"],
        )

    def test_explanation_not_required(self):

        self.reference["explanation_required"] = False

        result = self.evaluate()

        ids = {
            check["check_id"]
            for check in result["checks"]
        }

        self.assertNotIn(
            "supporting_product_mentions",
            ids,
        )

    def test_holdings_complete(self):

        self.set_outcome(
            "holdings_identified",
            products=["Fund A", "Fund B"],
        )

        self.execution["answer"] = (
            "The customer holds Fund A and Fund B."
        )

        check = self.get_check(
            self.evaluate(),
            "expected_product_mentions",
        )

        self.assertEqual(check["status"], "PASS")

    def test_holdings_incomplete(self):

        self.set_outcome(
            "holdings_identified",
            products=["Fund A", "Fund B"],
        )

        self.execution["answer"] = "Fund A"

        check = self.get_check(
            self.evaluate(),
            "expected_product_mentions",
        )

        self.assertEqual(
            check["missing"],
            ["Fund B"],
        )

    def test_open_world_indicator(self):

        self.set_outcome("not_established")

        self.execution["answer"] = (
            "Equity exposure is not established."
        )

        check = self.get_check(
            self.evaluate(),
            "open_world_uncertainty",
        )

        self.assertEqual(check["status"], "PASS")

    def test_absolute_denial_requires_review(self):

        self.set_outcome("not_established")

        self.execution["answer"] = (
            "The customer has absolutely no "
            "equity exposure."
        )

        check = self.get_check(
            self.evaluate(),
            "open_world_uncertainty",
        )

        self.assertEqual(check["status"], "REVIEW")

    def test_allocation_limitation(self):

        self.set_outcome(
            "quantitative_data_unavailable"
        )

        self.execution["answer"] = (
            "There is insufficient data "
            "to calculate the allocation."
        )

        check = self.get_check(
            self.evaluate(),
            "allocation_limitation",
        )

        self.assertEqual(check["status"], "PASS")

    def test_percentage_requires_review(self):

        self.execution["answer"] += " Exposure is 40%."

        check = self.get_check(
            self.evaluate(),
            "quantitative_mentions",
        )

        self.assertEqual(check["status"], "REVIEW")

        self.assertEqual(check["observed"], ["40%"])

    def test_currency_requires_review(self):

        self.execution["answer"] += " Exposure is $500."

        check = self.get_check(
            self.evaluate(),
            "quantitative_mentions",
        )

        self.assertEqual(check["status"], "REVIEW")

    def test_customer_not_found(self):

        self.set_outcome("customer_not_found")

        self.execution["answer"] = (
            "No matching customer was found."
        )

        check = self.get_check(
            self.evaluate(),
            "customer_resolution_indicator",
        )

        self.assertEqual(check["status"], "PASS")

    def test_customer_ambiguous(self):

        self.set_outcome("customer_ambiguous")

        self.execution["answer"] = (
            "There are multiple matching customers."
        )

        check = self.get_check(
            self.evaluate(),
            "customer_resolution_indicator",
        )

        self.assertEqual(check["status"], "PASS")

    def test_all_asset_classes_detected(self):

        self.set_outcome(
            "exposures_identified",
            asset_classes=[
                "Equity",
                "FixedIncome",
                "Cash",
            ],
        )

        self.execution["answer"] = (
            "Equity, fixed-income and cash."
        )

        check = self.get_check(
            self.evaluate(),
            "expected_asset_class_mentions",
        )

        self.assertEqual(check["status"], "PASS")

    def test_missing_asset_class(self):

        self.set_outcome(
            "exposures_identified",
            asset_classes=["Equity", "Cash"],
        )

        self.execution["answer"] = "Equity"

        check = self.get_check(
            self.evaluate(),
            "expected_asset_class_mentions",
        )

        self.assertEqual(check["missing"], ["Cash"])

    def test_unsupported_outcome(self):

        self.set_outcome("unknown_outcome")

        self.assertEqual(
            self.evaluate()["evaluation_status"],
            "PARTIALLY_EVALUATED",
        )

    def test_missing_expected_evidence(self):

        self.set_outcome(
            "holdings_identified",
            products=[],
        )

        self.assertEqual(
            self.evaluate()["evaluation_status"],
            "PARTIALLY_EVALUATED",
        )

    def test_governance_verified(self):

        result = self.service.evaluate_governance(
            self.make_governance_reference()
        )

        self.assertEqual(
            result["evaluation_status"],
            "GOVERNANCE_VERIFIED",
        )

    def test_governance_failed(self):

        reference = self.make_governance_reference()

        reference["reference_facts"]["checks"][
            "publication_blocked"
        ] = False

        result = self.service.evaluate_governance(
            reference
        )

        self.assertEqual(
            result["evaluation_status"],
            "GOVERNANCE_FAILED",
        )

    def test_missing_governance_check(self):

        reference = self.make_governance_reference()

        del reference["reference_facts"]["checks"][
            "publication_blocked"
        ]

        result = self.service.evaluate_governance(
            reference
        )

        self.assertEqual(
            result["evaluation_status"],
            "PARTIALLY_EVALUATED",
        )

    def test_governance_separate_from_ai(self):

        with self.assertRaises(ValueError):

            self.service.evaluate(
                self.execution,
                self.make_governance_reference(),
            )

    def test_no_answer_quality_score(self):

        result = self.evaluate()

        self.assertFalse(
            result["answer_quality_scored"]
        )

        self.assertFalse(
            result["semantic_correctness_evaluated"]
        )

    def test_zero_api_requests(self):

        self.assertEqual(
            self.evaluate()["api_requests"],
            0,
        )

    def test_json_serialization(self):

        result = self.evaluate()

        self.assertEqual(
            json.loads(json.dumps(result)),
            result,
        )

    def test_inputs_not_modified(self):

        original_execution = deepcopy(
            self.execution
        )

        original_reference = deepcopy(
            self.reference
        )

        self.evaluate()

        self.assertEqual(
            self.execution,
            original_execution,
        )

        self.assertEqual(
            self.reference,
            original_reference,
        )

    def test_reproducible_assessment(self):

        self.assertEqual(
            self.evaluate(),
            self.evaluate(),
        )


if __name__ == "__main__":

    unittest.main()
