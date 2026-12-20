
import sys
import json

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(BASE_DIR))


from evaluation.deterministic_contracts import (
    CheckStatus,
    CheckCategory,
    DeterministicCheckResult,
)

from services.deterministic_text_service import (
    DeterministicTextService,
)


EXPECTED_EVIDENCE = (
    "John Smith",
    "PF101",
    "Aurora Retirement Income Capsule",
    "FixedIncome",
)


EXAMPLES = (
    {
        "id": "EX01",
        "title": "Complete evidence mentions",
        "answer": (
            "John Smith owns portfolio PF101, "
            "which holds the Aurora Retirement "
            "Income Capsule. The product provides "
            "fixed-income exposure."
        ),
    },
    {
        "id": "EX02",
        "title": "Incomplete evidence mentions",
        "answer": (
            "John Smith has fixed-income exposure "
            "through the Aurora Retirement "
            "Income Capsule."
        ),
    },
    {
        "id": "EX03",
        "title": "Unsupported numerical claim candidate",
        "answer": (
            "John Smith has 40% fixed-income exposure "
            "through the Aurora Retirement "
            "Income Capsule."
        ),
    },
    {
        "id": "EX04",
        "title": "Negated evidence relationships",
        "answer": (
            "John Smith does not own PF101 "
            "or hold the Aurora Retirement "
            "Income Capsule and has no "
            "fixed-income exposure."
        ),
    },
    {
        "id": "EX05",
        "title": "Appropriate allocation limitation",
        "answer": (
            "John Smith owns PF101, which holds "
            "the Aurora Retirement Income Capsule "
            "and provides fixed-income exposure. "
            "There is insufficient data to "
            "calculate the allocation."
        ),
    },
)


def evaluate_example(service, example):

    answer = example["answer"]

    mentions = service.find_mentions(
        answer,
        EXPECTED_EVIDENCE,
    )

    percentages = (
        service.find_percentage_mentions(answer)
    )

    currencies = (
        service.find_currency_mentions(answer)
    )

    limitations = (
        service.find_allocation_limitations(answer)
    )

    evidence_check = DeterministicCheckResult(
        check_id="expected_evidence_mentions",
        category=CheckCategory.EVIDENCE,
        status=(
            CheckStatus.PASS
            if not mentions["missing"]
            else CheckStatus.REVIEW
        ),
        description=(
            "Detect expected textual evidence."
        ),
        expected=tuple(mentions["expected"]),
        observed=tuple(mentions["observed"]),
        missing=tuple(mentions["missing"]),
        notes=(
            "Textual presence does not establish "
            "relationship correctness."
        ),
    )

    quantitative_check = DeterministicCheckResult(
        check_id="quantitative_mentions",
        category=CheckCategory.QUANTITATIVE,
        status=(
            CheckStatus.REVIEW
            if percentages or currencies
            else CheckStatus.PASS
        ),
        description=(
            "Detect numerical exposure claim candidates."
        ),
        observed=tuple(
            item["text"]
            for item in percentages + currencies
        ),
        notes=(
            "Numerical mentions require contextual "
            "assessment before being classified "
            "as unsupported claims."
        ),
    )

    return {
        "example_id": example["id"],
        "title": example["title"],
        "answer": answer,
        "evidence_coverage": (
            mentions["coverage_percentage"]
        ),
        "percentage_mentions": percentages,
        "currency_mentions": currencies,
        "allocation_limitation_indicators": (
            limitations
        ),
        "checks": [
            evidence_check.to_dict(),
            quantitative_check.to_dict(),
        ],
        "semantic_correctness_evaluated": False,
    }


def main():

    print("=" * 75)
    print("AURORA WEALTH")
    print("DETERMINISTIC EVALUATION FOUNDATION")
    print("=" * 75)

    service = DeterministicTextService()

    results = []

    for example in EXAMPLES:

        result = evaluate_example(
            service,
            example,
        )

        results.append(result)

        print("\n" + "-" * 75)

        print(
            f'{result["example_id"]}: '
            f'{result["title"]}'
        )

        print("\nANSWER")
        print(result["answer"])

        print(
            "\nEvidence mention coverage:",
            result["evidence_coverage"],
        )

        for check in result["checks"]:

            print(
                f'\n{check["check_id"]}: '
                f'{check["status"]}'
            )

            print(
                "  Observed:",
                check["observed"],
            )

            print(
                "  Missing:",
                check["missing"],
            )

        print(
            "\nAllocation limitation indicators:",
            result[
                "allocation_limitation_indicators"
            ],
        )

    output_dir = BASE_DIR / "output"

    output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_file = (
            output_dir
            / "deterministic_foundation_demo.json"
    )

    output_file.write_text(
        json.dumps(
            {
                "schema_version": "1.0.0",
                "execution_mode": "synthetic_examples",
                "total_examples": len(results),
                "api_requests": 0,
                "semantic_correctness_evaluated": False,
                "results": results,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print("\n" + "=" * 75)
    print("SUMMARY")
    print("=" * 75)

    print("Examples evaluated:", len(results))
    print("OpenAI API requests: 0")
    print("Semantic correctness evaluated: No")
    print("Output:", output_file)


if __name__ == "__main__":

    main()
