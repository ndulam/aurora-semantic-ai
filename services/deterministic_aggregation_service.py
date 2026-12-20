
from collections import Counter, defaultdict
from statistics import mean


class DeterministicAggregationService:

    MODES = ("A", "B", "C")

    EVALUATED_STATUSES = {
        "EVALUATED",
        "PARTIALLY_EVALUATED",
    }

    MENTION_CATEGORIES = {
        "entity",
        "evidence",
    }

    MENTION_STATUSES = {
        "PASS",
        "REVIEW",
    }

    @staticmethod
    def _percentage(numerator, denominator):

        if denominator == 0:
            return None

        return round(
            numerator / denominator * 100,
            2,
            )

    def _mention_coverage(self, assessments):

        expected_total = 0
        observed_total = 0

        answer_coverages = []

        for assessment in assessments:

            answer_expected = 0
            answer_observed = 0

            for check in assessment["checks"]:

                if (
                        check["category"]
                        not in self.MENTION_CATEGORIES
                ):
                    continue

                if (
                        check["status"]
                        not in self.MENTION_STATUSES
                ):
                    continue

                expected = set(
                    check.get("expected", [])
                )

                observed = set(
                    check.get("observed", [])
                )

                if not expected:
                    continue

                answer_expected += len(expected)

                answer_observed += len(
                    expected.intersection(observed)
                )

            if answer_expected:

                expected_total += answer_expected
                observed_total += answer_observed

                answer_coverages.append(
                    answer_observed
                    / answer_expected
                    * 100
                )

        return {
            "applicable_answers": len(
                answer_coverages
            ),
            "expected_mentions": expected_total,
            "observed_mentions": observed_total,
            "missing_mentions": (
                    expected_total - observed_total
            ),
            "micro_coverage_percentage": (
                self._percentage(
                    observed_total,
                    expected_total,
                )
            ),
            "macro_coverage_percentage": (
                round(mean(answer_coverages), 2)
                if answer_coverages
                else None
            ),
        }

    def _check_distributions(self, assessments):

        distributions = defaultdict(Counter)

        for assessment in assessments:

            for check in assessment["checks"]:

                distributions[
                    check["check_id"]
                ][check["status"]] += 1

        return {
            check_id: dict(counts)
            for check_id, counts
            in sorted(distributions.items())
        }

    def _summarize_group(self, assessments):

        total = len(assessments)

        statuses = Counter(
            assessment["evaluation_status"]
            for assessment in assessments
        )

        evaluated = [
            assessment
            for assessment in assessments
            if assessment["evaluation_status"]
               in self.EVALUATED_STATUSES
        ]

        reviewed = [
            assessment
            for assessment in evaluated
            if any(
                check["status"] == "REVIEW"
                for check in assessment["checks"]
            )
        ]

        failed_checks = [
            assessment
            for assessment in evaluated
            if any(
                check["status"] == "FAIL"
                for check in assessment["checks"]
            )
        ]

        quantitative_reviews = [
            assessment
            for assessment in evaluated
            if any(
                check["category"] == "quantitative"
                and check["status"] == "REVIEW"
                for check in assessment["checks"]
            )
        ]

        boundary_reviews = [
            assessment
            for assessment in evaluated
            if any(
                check["category"]
                == "knowledge_boundary"
                and check["status"] == "REVIEW"
                for check in assessment["checks"]
            )
        ]

        check_counts = Counter(
            check["status"]
            for assessment in assessments
            for check in assessment["checks"]
        )

        return {
            "total_executions": total,

            "evaluated_answers": len(evaluated),

            "fully_evaluated_answers": (
                statuses["EVALUATED"]
            ),

            "partially_evaluated_answers": (
                statuses["PARTIALLY_EVALUATED"]
            ),

            "not_evaluated_answers": (
                statuses["NOT_EVALUATED"]
            ),

            "invalid_reference_answers": (
                statuses["INVALID_REFERENCE"]
            ),

            "evaluation_coverage_percentage": (
                self._percentage(
                    len(evaluated),
                    total,
                )
            ),

            "answers_requiring_review": len(reviewed),

            "review_rate_percentage": (
                self._percentage(
                    len(reviewed),
                    len(evaluated),
                )
            ),

            "answers_with_failed_checks": len(
                failed_checks
            ),

            "answers_with_quantitative_reviews": len(
                quantitative_reviews
            ),

            "answers_with_boundary_reviews": len(
                boundary_reviews
            ),

            "evaluation_status_counts": dict(statuses),

            "check_status_counts": dict(check_counts),

            "check_distributions": (
                self._check_distributions(
                    assessments
                )
            ),

            "mention_coverage": (
                self._mention_coverage(evaluated)
            ),
        }

    def summarize(
            self,
            assessments,
            governance_assessments=None,
    ):

        if governance_assessments is None:
            governance_assessments = []

        for assessment in assessments:

            if assessment.get("mode") not in self.MODES:

                raise ValueError(
                    "Unknown architecture mode."
                )

        architectures = {}

        for mode in self.MODES:

            records = [
                assessment
                for assessment in assessments
                if assessment["mode"] == mode
            ]

            architectures[mode] = (
                self._summarize_group(records)
            )

        scenario_groups = defaultdict(list)

        for assessment in assessments:

            scenario_groups[
                assessment["scenario_id"]
            ].append(assessment)

        scenarios = {}

        for scenario_id, records in sorted(
                scenario_groups.items()
        ):

            scenarios[scenario_id] = {
                mode: self._summarize_group([
                    record
                    for record in records
                    if record["mode"] == mode
                ])
                for mode in self.MODES
            }

        governance_statuses = Counter(
            assessment["evaluation_status"]
            for assessment in governance_assessments
        )

        return {
            "architectures": architectures,

            "scenarios": scenarios,

            "overall": self._summarize_group(
                assessments
            ),

            "governance": {
                "total_assessments": len(
                    governance_assessments
                ),
                "verified": (
                    governance_statuses[
                        "GOVERNANCE_VERIFIED"
                    ]
                ),
                "failed": (
                    governance_statuses[
                        "GOVERNANCE_FAILED"
                    ]
                ),
                "status_counts": dict(
                    governance_statuses
                ),
            },

            "answer_quality_scored": False,

            "semantic_correctness_evaluated": False,
        }
