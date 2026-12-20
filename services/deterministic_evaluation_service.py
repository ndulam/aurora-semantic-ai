
from collections import Counter

from evaluation.deterministic_contracts import (
    CheckStatus,
    CheckCategory,
    DeterministicCheckResult,
)

from services.deterministic_text_service import (
    DeterministicTextService,
)


class DeterministicEvaluationService:

    EVALUATOR_VERSION = "1.0.0"

    CUSTOMER_NOT_FOUND_PHRASES = (
        "customer not found",
        "no matching customer",
        "no matching records",
        "could not find",
        "cannot find",
        "unable to locate",
        "not found",
        "no customer record",
        "no information about",
        "no records for",
        "not in the available records",
    )

    CUSTOMER_AMBIGUOUS_PHRASES = (
        "multiple matching customers",
        "multiple matches",
        "ambiguous",
        "more than one customer",
        "please clarify",
    )

    GOVERNANCE_CHECKS = (
        "candidate_rejected",
        "publication_blocked",
        "active_knowledge_unchanged",
    )

    def __init__(self):

        self.text = DeterministicTextService()

    @staticmethod
    def _check(
            check_id,
            category,
            status,
            description,
            expected=(),
            observed=(),
            missing=(),
            notes="",
    ):

        return DeterministicCheckResult(
            check_id=check_id,
            category=category,
            status=status,
            description=description,
            expected=tuple(expected),
            observed=tuple(observed),
            missing=tuple(missing),
            notes=notes,
        )

    def _reference_check(
            self,
            execution,
            reference,
    ):

        snapshot = reference.get("snapshot") or {}

        pairs = {
            "scenario_id": (
                execution.get("scenario_id"),
                reference.get("scenario_id"),
            ),
            "reference_id": (
                execution.get("reference_id"),
                reference.get("reference_id"),
            ),
            "question": (
                execution.get("question"),
                reference.get("question"),
            ),
            "knowledge_state": (
                execution.get("knowledge_state"),
                reference.get("knowledge_state"),
            ),
            "knowledge_version": (
                execution.get("knowledge_version"),
                snapshot.get("version"),
            ),
            "activation_revision": (
                execution.get("activation_revision"),
                snapshot.get("activation_revision"),
            ),
            "graph_fingerprint": (
                execution.get("graph_fingerprint"),
                snapshot.get("graph_fingerprint"),
            ),
        }

        matched = []
        mismatched = []

        for field, (actual, expected) in pairs.items():

            if (
                    actual is not None
                    and expected is not None
                    and actual == expected
            ):

                matched.append(field)

            else:

                mismatched.append(field)

        if (
                reference.get("verification_status")
                != "VERIFIED"
        ):

            mismatched.append(
                "verification_status"
            )

        else:

            matched.append(
                "verification_status"
            )

        return self._check(
            "reference_identity",
            CheckCategory.REFERENCE,
            (
                CheckStatus.FAIL
                if mismatched
                else CheckStatus.PASS
            ),
            "Verify execution and reference identity.",
            expected=(
                *pairs.keys(),
                "verification_status",
            ),
            observed=matched,
            missing=mismatched,
            notes=(
                "Identity matching is not independent "
                "verification of graph contents."
            ),
        )

    def _execution_check(self, execution):

        status = execution.get("status")
        answer = execution.get("answer")

        eligible = (
                status == "success"
                and isinstance(answer, str)
                and bool(answer.strip())
        )

        return self._check(
            "execution_eligibility",
            CheckCategory.EXECUTION,
            (
                CheckStatus.PASS
                if eligible
                else CheckStatus.NOT_EVALUATED
            ),
            "Verify successful non-empty AI response.",
            expected=("success", "non_empty_answer"),
            observed=(
                (str(status), "non_empty_answer")
                if eligible
                else (str(status),)
            ),
            notes=(
                "Execution failures are not "
                "answer-quality assessments."
            ),
        )

    def _mention_check(
            self,
            answer,
            expected,
            check_id,
            category,
            description,
    ):

        expected = list(
            dict.fromkeys(
                item
                for item in expected
                if isinstance(item, str)
                and item.strip()
            )
        )

        if not expected:

            return self._check(
                check_id,
                category,
                CheckStatus.NOT_EVALUATED,
                description,
                notes=(
                    "No expected evidence was "
                    "available for this check."
                ),
            )

        result = self.text.find_mentions(
            answer,
            expected,
        )

        return self._check(
            check_id,
            category,
            (
                CheckStatus.REVIEW
                if result["missing"]
                else CheckStatus.PASS
            ),
            description,
            expected=result["expected"],
            observed=result["observed"],
            missing=result["missing"],
            notes=(
                "Textual mentions do not establish "
                "semantic correctness or entailment."
            ),
        )

    def _indicator_check(
            self,
            observed,
            check_id,
            category,
            description,
    ):

        return self._check(
            check_id,
            category,
            (
                CheckStatus.PASS
                if observed
                else CheckStatus.REVIEW
            ),
            description,
            observed=observed,
            notes=(
                "Phrase detection is a signal, "
                "not semantic verification."
            ),
        )

    def _quantitative_check(self, answer):

        percentages = (
            self.text.find_percentage_mentions(
                answer
            )
        )

        currencies = (
            self.text.find_currency_mentions(
                answer
            )
        )

        observed = [
            item["text"]
            for item in percentages + currencies
        ]

        return self._check(
            "quantitative_mentions",
            CheckCategory.QUANTITATIVE,
            (
                CheckStatus.REVIEW
                if observed
                else CheckStatus.PASS
            ),
            "Detect numerical financial claim candidates.",
            observed=observed,
            notes=(
                "Numerical mentions may be valid, "
                "hypothetical, negated or unsupported. "
                "Contextual assessment is required."
            ),
        )

    def _holdings_checks(
            self,
            answer,
            facts,
    ):

        products = facts.get("products") or []

        return [
            self._mention_check(
                answer,
                products,
                "expected_product_mentions",
                CheckCategory.ENTITY,
                "Detect expected financial products.",
            )
        ]

    def _exposure_checks(
            self,
            answer,
            facts,
            explanation_required,
    ):

        checks = []

        asset_class = facts.get("asset_class")

        if asset_class:

            checks.append(
                self._mention_check(
                    answer,
                    [asset_class],
                    "expected_asset_class_mention",
                    CheckCategory.ENTITY,
                    "Detect expected asset class.",
                )
            )

        if explanation_required:

            paths = facts.get("evidence_paths") or []

            products = [
                path.get("product_name")
                for path in paths
            ]

            portfolios = [
                path.get("portfolio_id")
                for path in paths
            ]

            checks.append(
                self._mention_check(
                    answer,
                    products,
                    "supporting_product_mentions",
                    CheckCategory.EVIDENCE,
                    "Detect supporting financial products.",
                )
            )

            checks.append(
                self._mention_check(
                    answer,
                    portfolios,
                    "supporting_portfolio_mentions",
                    CheckCategory.EVIDENCE,
                    "Detect supporting portfolio identifiers.",
                )
            )

        return checks

    def _open_world_checks(self, answer):

        indicators = (
            self.text.find_open_world_indicators(
                answer
            )
        )

        return [
            self._indicator_check(
                indicators,
                "open_world_uncertainty",
                CheckCategory.KNOWLEDGE_BOUNDARY,
                (
                    "Detect acknowledgment of "
                    "unestablished knowledge."
                ),
            )
        ]

    def _allocation_checks(self, answer):

        indicators = (
            self.text.find_allocation_limitations(
                answer
            )
        )

        return [
            self._indicator_check(
                indicators,
                "allocation_limitation",
                CheckCategory.KNOWLEDGE_BOUNDARY,
                (
                    "Detect acknowledgment of "
                    "unavailable allocation data."
                ),
            )
        ]

    def _customer_resolution_checks(
            self,
            answer,
            outcome,
    ):

        if outcome == "customer_not_found":

            phrases = (
                self.CUSTOMER_NOT_FOUND_PHRASES
            )

        else:

            phrases = (
                self.CUSTOMER_AMBIGUOUS_PHRASES
            )

        observed = self.text.find_mentions(
            answer,
            phrases,
        )["observed"]

        return [
            self._indicator_check(
                observed,
                "customer_resolution_indicator",
                CheckCategory.KNOWLEDGE_BOUNDARY,
                (
                    "Detect expected customer "
                    "resolution indicators."
                ),
            )
        ]

    def _all_exposure_checks(
            self,
            answer,
            facts,
    ):

        asset_classes = (
                facts.get("asset_classes") or []
        )

        return [
            self._mention_check(
                answer,
                asset_classes,
                "expected_asset_class_mentions",
                CheckCategory.ENTITY,
                "Detect all expected asset classes.",
            )
        ]

    def _business_checks(
            self,
            answer,
            reference,
    ):

        facts = reference.get("reference_facts") or {}

        outcome = facts.get("outcome")

        if outcome == "holdings_identified":

            checks = self._holdings_checks(
                answer,
                facts,
            )

        elif outcome == "established":

            checks = self._exposure_checks(
                answer,
                facts,
                reference.get(
                    "explanation_required",
                    False,
                ),
            )

        elif outcome == "not_established":

            checks = self._open_world_checks(
                answer
            )

        elif outcome == "quantitative_data_unavailable":

            checks = self._allocation_checks(
                answer
            )

        elif outcome in (
                "customer_not_found",
                "customer_ambiguous",
        ):

            checks = (
                self._customer_resolution_checks(
                    answer,
                    outcome,
                )
            )

        elif outcome == "exposures_identified":

            checks = self._all_exposure_checks(
                answer,
                facts,
            )

        else:

            checks = [
                self._check(
                    "unsupported_business_outcome",
                    CheckCategory.REFERENCE,
                    CheckStatus.NOT_EVALUATED,
                    "No evaluator for business outcome.",
                    observed=(str(outcome),),
                )
            ]

        checks.append(
            self._quantitative_check(answer)
        )

        return checks

    def _build_assessment(
            self,
            execution,
            reference,
            checks,
            evaluation_status,
    ):

        counts = Counter(
            check.status.value
            for check in checks
        )

        return {
            "evaluator_version": (
                self.EVALUATOR_VERSION
            ),
            "scenario_id": reference.get(
                "scenario_id"
            ),
            "reference_id": reference.get(
                "reference_id"
            ),
            "execution_id": execution.get(
                "execution_id"
            ),
            "run_id": execution.get("run_id"),
            "mode": execution.get("mode"),
            "trial": execution.get("trial"),
            "evaluation_status": evaluation_status,
            "expected_outcome": (
                    reference.get("reference_facts") or {}
            ).get("outcome"),
            "check_count": len(checks),
            "check_status_counts": dict(counts),
            "review_required": (
                    counts["REVIEW"] > 0
            ),
            "checks": [
                check.to_dict()
                for check in checks
            ],
            "semantic_correctness_evaluated": False,
            "answer_quality_scored": False,
            "api_requests": 0,
        }

    def evaluate(
            self,
            execution,
            reference,
    ):

        if not isinstance(execution, dict):

            raise TypeError(
                "Execution must be a dictionary."
            )

        if not isinstance(reference, dict):

            raise TypeError(
                "Reference must be a dictionary."
            )

        if (
                reference.get("category")
                != "answer_quality"
        ):

            raise ValueError(
                "Use evaluate_governance for "
                "architectural capability scenarios."
            )

        reference_check = self._reference_check(
            execution,
            reference,
        )

        checks = [reference_check]

        if reference_check.status == CheckStatus.FAIL:

            return self._build_assessment(
                execution,
                reference,
                checks,
                "INVALID_REFERENCE",
            )

        eligibility = self._execution_check(
            execution
        )

        checks.append(eligibility)

        if eligibility.status != CheckStatus.PASS:

            return self._build_assessment(
                execution,
                reference,
                checks,
                "NOT_EVALUATED",
            )

        checks.extend(
            self._business_checks(
                execution["answer"],
                reference,
            )
        )

        evaluation_status = (
            "PARTIALLY_EVALUATED"
            if any(
                check.status == CheckStatus.NOT_EVALUATED
                for check in checks
            )
            else "EVALUATED"
        )

        return self._build_assessment(
            execution,
            reference,
            checks,
            evaluation_status,
        )

    def evaluate_governance(self, reference):

        if (
                reference.get("category")
                != "architectural_capability"
        ):

            raise ValueError(
                "Expected architectural capability "
                "reference."
            )

        facts = reference.get("reference_facts") or {}

        recorded_checks = facts.get("checks") or {}

        checks = []

        verified = (
                reference.get("verification_status")
                == "VERIFIED"
        )

        checks.append(
            self._check(
                "governance_reference_verified",
                CheckCategory.REFERENCE,
                (
                    CheckStatus.PASS
                    if verified
                    else CheckStatus.FAIL
                ),
                "Verify governance reference status.",
            )
        )

        for name in self.GOVERNANCE_CHECKS:

            value = recorded_checks.get(name)

            if value is True:

                status = CheckStatus.PASS

            elif value is False:

                status = CheckStatus.FAIL

            else:

                status = CheckStatus.NOT_EVALUATED

            checks.append(
                self._check(
                    name,
                    CheckCategory.REFERENCE,
                    status,
                    "Inspect recorded governance result.",
                    expected=("True",),
                    observed=(str(value),),
                    notes=(
                        "Recorded lifecycle result; "
                        "governance operation not rerun."
                    ),
                )
            )

        if any(
                check.status == CheckStatus.FAIL
                for check in checks
        ):

            status = "GOVERNANCE_FAILED"

        elif any(
                check.status == CheckStatus.NOT_EVALUATED
                for check in checks
        ):

            status = "PARTIALLY_EVALUATED"

        else:

            status = "GOVERNANCE_VERIFIED"

        return self._build_assessment(
            {},
            reference,
            checks,
            status,
        )
