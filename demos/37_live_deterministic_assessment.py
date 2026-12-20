
import argparse
import json
import sys

from datetime import datetime, timezone
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(BASE_DIR))


from services.deterministic_dataset_service import (
    DeterministicDatasetService,
)

from services.evaluation_integrity_service import (
    EvaluationIntegrityService,
)

from services.evaluation_metrics_service import (
    EvaluationMetricsService,
)


OUTPUT_DIR = BASE_DIR / "output"

MODES = ("A", "B", "C")

ARCHITECTURES = {
    "A": "Standalone LLM",
    "B": "Context-augmented LLM",
    "C": "Semantic AI agent",
}

LIFECYCLE_SCENARIOS = (
    "E04",
    "E08",
    "E09",
    "E12",
)


def print_header(title):

    print("\n" + "=" * 90)
    print(title)
    print("=" * 90)


def format_number(value, decimals=2):

    if value is None:
        return "N/A"

    return f"{value:.{decimals}f}"


def format_percentage(value):

    if value is None:
        return "N/A"

    return f"{value:.2f}%"


def find_live_dataset():

    candidates = list(
        OUTPUT_DIR.glob(
            "live_full_evaluation_*.json"
        )
    )

    if not candidates:

        raise FileNotFoundError(
            "No existing full live benchmark "
            "dataset found in the output directory."
        )

    return max(
        candidates,
        key=lambda path: path.stat().st_mtime,
    )


def load_dataset(path):

    with path.open(
            "r",
            encoding="utf-8",
    ) as file:

        dataset = json.load(file)

    if (
            dataset.get("execution_mode")
            != "live_openai"
    ):

        raise ValueError(
            "This demonstration requires an "
            "actual full live benchmark dataset."
        )

    return dataset


def validate_dataset(dataset):

    validator = EvaluationIntegrityService()

    result = validator.validate(dataset)

    print_header("SOURCE DATASET INTEGRITY")

    print("Status:", result["status"])
    print("References:", result["reference_count"])
    print(
        "Expected executions:",
        result["expected_executions"],
    )
    print(
        "Actual executions:",
        result["actual_executions"],
    )
    print("Issues:", result["issue_count"])

    if result["status"] != "PASSED":

        for issue in result["issues"]:

            print(
                f"[{issue['code']}] "
                f"{issue['message']}"
            )

        raise RuntimeError(
            "Source dataset integrity validation failed."
        )

    return result


def build_architecture_comparison(
        deterministic_report,
        operational_metrics,
):

    comparison = {}

    deterministic_architectures = (
        deterministic_report["summary"]
        ["architectures"]
    )

    operational_architectures = (
        operational_metrics["architectures"]
    )

    for mode in MODES:

        deterministic = (
            deterministic_architectures[mode]
        )

        operational = (
            operational_architectures[mode]
        )

        mentions = (
            deterministic["mention_coverage"]
        )

        successful_metrics = (
            operational[
                "successful_execution_metrics"
            ]
        )

        all_metrics = (
            operational[
                "all_execution_metrics"
            ]
        )

        comparison[mode] = {
            "architecture": ARCHITECTURES[mode],

            "total_executions": (
                operational["total_executions"]
            ),

            "successful_executions": (
                operational["successful_executions"]
            ),

            "execution_success_rate": (
                operational["execution_success_rate"]
            ),

            "evaluated_answers": (
                deterministic["evaluated_answers"]
            ),

            "evaluation_coverage_percentage": (
                deterministic[
                    "evaluation_coverage_percentage"
                ]
            ),

            "answers_requiring_review": (
                deterministic[
                    "answers_requiring_review"
                ]
            ),

            "review_rate_percentage": (
                deterministic[
                    "review_rate_percentage"
                ]
            ),

            "mention_applicable_answers": (
                mentions["applicable_answers"]
            ),

            "expected_mentions": (
                mentions["expected_mentions"]
            ),

            "observed_mentions": (
                mentions["observed_mentions"]
            ),

            "missing_mentions": (
                mentions["missing_mentions"]
            ),

            "micro_mention_coverage": (
                mentions[
                    "micro_coverage_percentage"
                ]
            ),

            "macro_mention_coverage": (
                mentions[
                    "macro_coverage_percentage"
                ]
            ),

            "quantitative_reviews": (
                deterministic[
                    "answers_with_quantitative_reviews"
                ]
            ),

            "knowledge_boundary_reviews": (
                deterministic[
                    "answers_with_boundary_reviews"
                ]
            ),

            "average_latency_seconds": (
                successful_metrics[
                    "elapsed_seconds"
                ]["average"]
            ),

            "p95_latency_seconds": (
                successful_metrics[
                    "elapsed_seconds"
                ]["p95"]
            ),

            "average_total_tokens": (
                successful_metrics[
                    "total_tokens"
                ]["average"]
            ),

            "observed_total_tokens": (
                all_metrics[
                    "total_tokens"
                ]["observed_total"]
            ),

            "observed_api_calls": (
                all_metrics[
                    "api_calls"
                ]["observed_total"]
            ),

            "observed_tool_calls": (
                all_metrics[
                    "tool_calls"
                ]["observed_total"]
            ),

            "answer_quality_scored": False,
        }

    return comparison


def print_architecture_comparison(comparison):

    print_header(
        "ARCHITECTURE COMPARISON"
    )

    print(
        f"{'Metric':<42}"
        f"{'Mode A':>15}"
        f"{'Mode B':>15}"
        f"{'Mode C':>15}"
    )

    print("-" * 90)

    rows = (
        (
            "Total executions",
            "total_executions",
            str,
        ),
        (
            "Successful executions",
            "successful_executions",
            str,
        ),
        (
            "Execution success rate",
            "execution_success_rate",
            format_percentage,
        ),
        (
            "Evaluated answers",
            "evaluated_answers",
            str,
        ),
        (
            "Evaluation coverage",
            "evaluation_coverage_percentage",
            format_percentage,
        ),
        (
            "Answers requiring review",
            "answers_requiring_review",
            str,
        ),
        (
            "Review rate",
            "review_rate_percentage",
            format_percentage,
        ),
        (
            "Mention-applicable answers",
            "mention_applicable_answers",
            str,
        ),
        (
            "Expected mentions",
            "expected_mentions",
            str,
        ),
        (
            "Observed mentions",
            "observed_mentions",
            str,
        ),
        (
            "Missing mentions",
            "missing_mentions",
            str,
        ),
        (
            "Micro mention coverage",
            "micro_mention_coverage",
            format_percentage,
        ),
        (
            "Macro mention coverage",
            "macro_mention_coverage",
            format_percentage,
        ),
        (
            "Quantitative reviews",
            "quantitative_reviews",
            str,
        ),
        (
            "Knowledge boundary reviews",
            "knowledge_boundary_reviews",
            str,
        ),
        (
            "Average latency (seconds)",
            "average_latency_seconds",
            format_number,
        ),
        (
            "P95 latency (seconds)",
            "p95_latency_seconds",
            format_number,
        ),
        (
            "Average total tokens",
            "average_total_tokens",
            format_number,
        ),
        (
            "Observed total tokens",
            "observed_total_tokens",
            str,
        ),
        (
            "Observed generation API calls",
            "observed_api_calls",
            str,
        ),
        (
            "Observed tool calls",
            "observed_tool_calls",
            str,
        ),
    )

    for label, field, formatter in rows:

        values = [
            formatter(comparison[mode][field])
            for mode in MODES
        ]

        print(
            f"{label:<42}"
            f"{values[0]:>15}"
            f"{values[1]:>15}"
            f"{values[2]:>15}"
        )


def build_review_queue(
        dataset,
        deterministic_report,
):

    execution_index = {
        execution["execution_id"]: execution
        for execution in dataset["executions"]
    }

    queue = []

    for assessment in (
            deterministic_report["assessments"]
    ):

        flagged_checks = [
            check
            for check in assessment["checks"]
            if check["status"] in (
                "REVIEW",
                "FAIL",
                "NOT_EVALUATED",
            )
        ]

        if not flagged_checks:
            continue

        execution = execution_index[
            assessment["execution_id"]
        ]

        queue.append({
            "execution_id": (
                execution["execution_id"]
            ),
            "reference_id": (
                execution["reference_id"]
            ),
            "scenario_id": (
                execution["scenario_id"]
            ),
            "mode": execution["mode"],
            "trial": execution["trial"],
            "question": execution["question"],
            "answer": execution["answer"],
            "knowledge_state": (
                execution["knowledge_state"]
            ),
            "knowledge_version": (
                execution["knowledge_version"]
            ),
            "activation_revision": (
                execution["activation_revision"]
            ),
            "evaluation_status": (
                assessment["evaluation_status"]
            ),
            "flagged_checks": flagged_checks,
        })

    return queue


def print_review_queue(queue):

    print_header("DETERMINISTIC REVIEW QUEUE")

    print(
        "Answers with review, failed or "
        "unevaluated checks:",
        len(queue),
    )

    for item in queue:

        print("\n" + "-" * 90)

        print(
            f"{item['scenario_id']} | "
            f"Mode {item['mode']} | "
            f"Trial {item['trial']}"
        )

        print("Question:", item["question"])
        print("Answer:", item["answer"])

        for check in item["flagged_checks"]:

            print(
                f"  [{check['status']}] "
                f"{check['check_id']}"
            )

            if check.get("missing"):

                print(
                    "    Missing:",
                    check["missing"],
                )

            if check.get("observed"):

                print(
                    "    Observed:",
                    check["observed"],
                )

    print(
        "\nReview flags are not confirmed "
        "hallucinations or incorrect answers."
    )


def build_lifecycle_comparison(
        dataset,
        deterministic_report,
):

    references = {
        reference["scenario_id"]: reference
        for reference in dataset[
            "ground_truth"
        ]["records"]
    }

    assessments = {
        assessment["execution_id"]: assessment
        for assessment in (
            deterministic_report["assessments"]
        )
    }

    lifecycle = []

    for scenario_id in LIFECYCLE_SCENARIOS:

        reference = references[scenario_id]

        responses = []

        for execution in dataset["executions"]:

            if (
                    execution["scenario_id"]
                    != scenario_id
            ):

                continue

            assessment = assessments[
                execution["execution_id"]
            ]

            responses.append({
                "execution_id": (
                    execution["execution_id"]
                ),
                "mode": execution["mode"],
                "trial": execution["trial"],
                "answer": execution["answer"],
                "execution_status": (
                    execution["status"]
                ),
                "evaluation_status": (
                    assessment["evaluation_status"]
                ),
                "review_required": (
                    assessment["review_required"]
                ),
                "checks": assessment["checks"],
                "metrics": execution["metrics"],
            })

        lifecycle.append({
            "scenario_id": scenario_id,
            "question": reference["question"],
            "reference_id": (
                reference["reference_id"]
            ),
            "knowledge_state": (
                reference["knowledge_state"]
            ),
            "snapshot": reference["snapshot"],
            "expected_outcome": (
                reference["expected_outcome"]
            ),
            "observed_outcome": (
                reference["observed_outcome"]
            ),
            "reference_facts": (
                reference["reference_facts"]
            ),
            "responses": responses,
        })

    return lifecycle


def print_lifecycle_comparison(lifecycle):

    print_header(
        "KNOWLEDGE LIFECYCLE COMPARISON"
    )

    for item in lifecycle:

        snapshot = item["snapshot"]

        print("\n" + "-" * 90)

        print(
            f"{item['scenario_id']} | "
            f"{item['knowledge_state']} | "
            f"Version {snapshot['version']} | "
            f"Revision "
            f"{snapshot['activation_revision']}"
        )

        print("Question:", item["question"])

        print(
            "Verified business outcome:",
            item["observed_outcome"],
        )

        for response in item["responses"]:

            print(
                f"\nMode {response['mode']} "
                f"(Trial {response['trial']})"
            )

            print(response["answer"])

            print(
                "Deterministic review required:",
                response["review_required"],
            )


def print_governance_results(report):

    print_header(
        "ARCHITECTURAL GOVERNANCE ASSESSMENT"
    )

    for assessment in (
            report["governance_assessments"]
    ):

        print(
            "Scenario:",
            assessment["scenario_id"],
        )

        print(
            "Status:",
            assessment["evaluation_status"],
        )

        for check in assessment["checks"]:

            print(
                f"  [{check['status']}] "
                f"{check['check_id']}"
            )

    print(
        "\nGovernance results are separate "
        "from AI answer evaluation."
    )


def save_report(report):

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%dT%H%M%S%fZ")

    output_file = (
            OUTPUT_DIR
            / (
                "deterministic_live_assessment_"
                f"{timestamp}_"
                f"{report['source_run_id']}.json"
            )
    )

    with output_file.open(
            "x",
            encoding="utf-8",
    ) as file:

        json.dump(
            report,
            file,
            indent=2,
            ensure_ascii=False,
            allow_nan=False,
        )

    return output_file


def main():

    parser = argparse.ArgumentParser(
        description=(
            "Assess existing live AI responses "
            "without making additional API calls."
        )
    )

    parser.add_argument(
        "--input",
        type=Path,
        default=None,
    )

    args = parser.parse_args()

    input_file = (
        args.input
        if args.input is not None
        else find_live_dataset()
    )

    print_header(
        "AURORA WEALTH - LIVE BENCHMARK ASSESSMENT"
    )

    print("Source dataset:", input_file)

    dataset = load_dataset(input_file)

    integrity = validate_dataset(dataset)

    # Reuse the existing dataset evaluator.
    # Do not recreate deterministic business rules.

    evaluator = DeterministicDatasetService()

    deterministic_report = evaluator.evaluate(
        dataset
    )

    if (
            deterministic_report["source_integrity"]
            ["status"] != "PASSED"
    ):

        raise RuntimeError(
            "Deterministic dataset assessment "
            "failed source integrity validation."
        )

    if (
            deterministic_report["assessment_count"]
            != dataset["total_executions"]
    ):

        raise RuntimeError(
            "Assessment count does not match "
            "the source execution count."
        )

    if deterministic_report["api_requests"] != 0:

        raise RuntimeError(
            "Unexpected assessment API requests."
        )

    # Reuse the existing operational metrics service.

    metrics_service = EvaluationMetricsService()

    operational_metrics = (
        metrics_service.summarize(
            dataset["executions"]
        )
    )

    comparison = build_architecture_comparison(
        deterministic_report,
        operational_metrics,
    )

    review_queue = build_review_queue(
        dataset,
        deterministic_report,
    )

    lifecycle = build_lifecycle_comparison(
        dataset,
        deterministic_report,
    )

    print_architecture_comparison(comparison)

    print_review_queue(review_queue)

    print_lifecycle_comparison(lifecycle)

    print_governance_results(
        deterministic_report
    )

    report = {
        **deterministic_report,

        "source_filename": input_file.name,

        "source_integrity": integrity,

        "assessment_type": (
            "actual_live_benchmark"
        ),

        "configured_model": (
            dataset.get("configured_model")
        ),

        "operational_metrics": (
            operational_metrics
        ),

        "architecture_comparison": comparison,

        "review_queue": review_queue,

        "knowledge_lifecycle_comparison": (
            lifecycle
        ),

        "new_api_requests": 0,

        "answer_quality_scored": False,

        "semantic_correctness_evaluated": False,

        "limitations": [
            "Textual evidence coverage does not "
            "establish semantic correctness.",

            "Review indicators are not confirmed "
            "hallucinations.",

            "Absence of review flags does not "
            "establish answer correctness.",

            "Operational metrics describe the "
            "original generation experiment.",

            "Mode B receives externally supplied "
            "customer identity when available.",

            "Single-trial results are not "
            "statistically robust.",
        ],
    }

    output_file = save_report(report)

    print_header("FINAL ASSESSMENT SUMMARY")

    print("Source run ID:", report["source_run_id"])

    print("Source integrity:", integrity["status"])

    print(
        "Answers assessed:",
        report["assessment_count"],
    )

    print(
        "Governance assessments:",
        report["governance_assessment_count"],
    )

    print(
        "Review queue size:",
        len(review_queue),
    )

    print("New API requests: 0")

    print("Answer quality scored: No")

    print("Semantic correctness evaluated: No")

    print("Output file:", output_file)

    print("\nLive benchmark assessment completed.")


if __name__ == "__main__":

    main()
