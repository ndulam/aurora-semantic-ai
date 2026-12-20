
import argparse
import json
import sys

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(BASE_DIR))


from services.deterministic_dataset_service import (
    DeterministicDatasetService,
)


def format_percentage(value):

    if value is None:
        return "N/A"

    return f"{value:.2f}%"


def print_architecture_summary(summary):

    print("\n" + "=" * 100)
    print("ARCHITECTURE COMPARISON")
    print("=" * 100)

    print(
        f'{"Mode":<8}'
        f'{"Total":>8}'
        f'{"Evaluated":>12}'
        f'{"Coverage":>12}'
        f'{"Review":>10}'
        f'{"Review rate":>14}'
        f'{"Micro":>12}'
        f'{"Macro":>12}'
    )

    print("-" * 100)

    for mode, result in (
            summary["architectures"].items()
    ):

        mentions = result["mention_coverage"]

        coverage = format_percentage(
            result["evaluation_coverage_percentage"]
        )

        review_rate = format_percentage(
            result["review_rate_percentage"]
        )

        micro = format_percentage(
            mentions["micro_coverage_percentage"]
        )

        macro = format_percentage(
            mentions["macro_coverage_percentage"]
        )

        print(
            f'{mode:<8}'
            f'{result["total_executions"]:>8}'
            f'{result["evaluated_answers"]:>12}'
            f'{coverage:>12}'
            f'{result["answers_requiring_review"]:>10}'
            f'{review_rate:>14}'
            f'{micro:>12}'
            f'{macro:>12}'
        )

    print(
        "\nMicro and macro refer to textual "
        "mention coverage, not answer accuracy."
    )


def print_scenario_summary(summary):

    print("\n" + "=" * 75)
    print("SCENARIO-LEVEL COMPARISON")
    print("=" * 75)

    for scenario_id, architectures in (
            summary["scenarios"].items()
    ):

        print(f"\nScenario {scenario_id}")

        for mode, result in architectures.items():

            mentions = result["mention_coverage"]

            print(
                f'  Mode {mode}: '
                f'evaluated={result["evaluated_answers"]}, '
                f'review={result["answers_requiring_review"]}, '
                f'mentions='
                f'{mentions["observed_mentions"]}/'
                f'{mentions["expected_mentions"]}'
            )


def print_check_distributions(summary):

    print("\n" + "=" * 75)
    print("CHECK STATUS DISTRIBUTIONS")
    print("=" * 75)

    for mode, result in (
            summary["architectures"].items()
    ):

        print(f"\nMode {mode}")

        for check_id, counts in (
                result["check_distributions"].items()
        ):

            print(f"  {check_id}: {counts}")


def main():

    parser = argparse.ArgumentParser(
        description=(
            "Evaluate a persisted offline mock "
            "benchmark using deterministic checks."
        )
    )

    parser.add_argument(
        "--input",
        type=Path,
        default=(
                BASE_DIR
                / "output"
                / "automated_evaluation_mock.json"
        ),
    )

    args = parser.parse_args()

    input_file = args.input.resolve()

    if not input_file.is_file():

        raise SystemExit(
            f"Input dataset not found: {input_file}"
        )

    dataset = json.loads(
        input_file.read_text(encoding="utf-8")
    )

    # Prevent accidental interpretation of this
    # demonstration as a live benchmark analysis.
    if dataset.get("execution_mode") != "offline_mock":

        raise SystemExit(
            "This demonstration requires an "
            "offline_mock evaluation dataset."
        )

    print("=" * 75)
    print("AURORA WEALTH")
    print("DETERMINISTIC DATASET EVALUATION")
    print("=" * 75)

    print("Source dataset:", input_file)
    print("Source mode:", dataset["execution_mode"])
    print("Source run:", dataset["run_id"])

    print(
        "Source executions:",
        len(dataset["executions"]),
    )

    service = DeterministicDatasetService()

    report = service.evaluate(dataset)

    output_dir = BASE_DIR / "output"

    output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_file = output_dir / (
            "deterministic_mock_assessment_"
            + report["assessment_run_id"]
            + ".json"
    )

    report["source_filename"] = input_file.name

    output_file.write_text(
        json.dumps(
            report,
            indent=2,
            ensure_ascii=False,
            allow_nan=False,
        ),
        encoding="utf-8",
    )

    if report["status"] == "INVALID_DATASET":

        print("\nDATASET INTEGRITY FAILED")

        print(
            json.dumps(
                report["source_integrity"],
                indent=2,
            )
        )

        print("Report:", output_file)

        raise SystemExit(1)

    summary = report["summary"]

    print_architecture_summary(summary)

    print_scenario_summary(summary)

    print_check_distributions(summary)

    print("\n" + "=" * 75)
    print("GOVERNANCE")
    print("=" * 75)

    print(
        json.dumps(
            summary["governance"],
            indent=2,
        )
    )

    print("\n" + "=" * 75)
    print("FINAL SUMMARY")
    print("=" * 75)

    print("Assessment status:", report["status"])

    print(
        "Source integrity:",
        report["source_integrity"]["status"],
    )

    print(
        "Answer assessments:",
        report["assessment_count"],
    )

    print(
        "Governance assessments:",
        report["governance_assessment_count"],
    )

    print(
        "Dataset fingerprint:",
        report["source_dataset_fingerprint"],
    )

    print("OpenAI API requests: 0")

    print("Answer quality scored: No")

    print(
        "Semantic correctness evaluated: No"
    )

    print(
        "\nIMPORTANT: These are simulated answers. "
        "Do not use these measurements to rank "
        "AI architectures."
    )

    print("\nOutput:", output_file)

    if report["status"] != "COMPLETED":

        raise SystemExit(1)


if __name__ == "__main__":

    main()
