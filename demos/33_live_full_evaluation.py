
import sys
import json
import argparse

from pathlib import Path
from datetime import datetime, timezone


BASE_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(BASE_DIR))


from evaluation.scenarios import (
    EvaluationCategory,
    get_scenarios,
)

from services.automated_evaluation_service import (
    AutomatedEvaluationService,
)

from services.live_comparison_factory import (
    LiveComparisonFactory,
)

from services.evaluation_preflight_service import (
    EvaluationPreflightService,
)

from services.evaluation_integrity_service import (
    EvaluationIntegrityService,
)

from services.evaluation_metrics_service import (
    EvaluationMetricsService,
)


def print_header():

    print("=" * 80)
    print("AURORA WEALTH")
    print("FULL LIVE COMPARATIVE EVALUATION")
    print("=" * 80)


def print_plan(trials):

    scenarios = get_scenarios()

    answer_scenarios = [
        scenario
        for scenario in scenarios
        if scenario.category
           == EvaluationCategory.ANSWER_QUALITY
    ]

    governance_scenarios = [
        scenario
        for scenario in scenarios
        if scenario.category
           == EvaluationCategory.ARCHITECTURAL_CAPABILITY
    ]

    executions = (
            len(answer_scenarios) * 3 * trials
    )

    maximum_requests = (
            len(answer_scenarios) * 10 * trials
    )

    print("\nEXPERIMENT PLAN")
    print("-" * 80)

    print(
        "Answer-quality scenarios:",
        len(answer_scenarios),
    )

    print(
        "Governance scenarios:",
        len(governance_scenarios),
    )

    print(
        "Trials per architecture:",
        trials,
    )

    print(
        "Architecture executions:",
        executions,
    )

    print(
        "Estimated maximum generation requests:",
        maximum_requests,
    )

    print("Preflight metadata requests: 1")

    print("\nSCENARIO CATALOG")

    for scenario in scenarios:

        print(
            f"{scenario.scenario_id:<6}"
            f"{scenario.knowledge_state.value:<22}"
            f"{scenario.title}"
        )


def format_value(value, decimals=3):

    if value is None:
        return "N/A"

    if isinstance(value, float):

        return f"{value:.{decimals}f}"

    return str(value)


def print_metrics(metrics):

    print("\n" + "=" * 80)
    print("ARCHITECTURE PERFORMANCE")
    print("=" * 80)

    print(
        f'{"Mode":<7}'
        f'{"Success":<12}'
        f'{"Avg sec":<12}'
        f'{"P95 sec":<12}'
        f'{"Tokens":<14}'
        f'{"API":<8}'
        f'{"Tools":<8}'
    )

    print("-" * 80)

    for mode, summary in (
            metrics["architectures"].items()
    ):

        successful = summary[
            "successful_execution_metrics"
        ]

        all_metrics = summary[
            "all_execution_metrics"
        ]

        success = (
            f'{summary["successful_executions"]}'
            f'/{summary["total_executions"]}'
        )

        avg_latency = format_value(
            successful[
                "elapsed_seconds"
            ]["average"]
        )

        p95_latency = format_value(
            successful[
                "elapsed_seconds"
            ]["p95"]
        )

        tokens = format_value(
            all_metrics[
                "total_tokens"
            ]["observed_total"]
        )

        api_calls = format_value(
            all_metrics[
                "api_calls"
            ]["observed_total"]
        )

        tool_calls = format_value(
            all_metrics[
                "tool_calls"
            ]["observed_total"]
        )

        print(
            f"{mode:<7}"
            f"{success:<12}"
            f"{avg_latency:<12}"
            f"{p95_latency:<12}"
            f"{tokens:<14}"
            f"{api_calls:<8}"
            f"{tool_calls:<8}"
        )

    print(
        "\nLatency statistics include "
        "successful executions only."
    )

    print(
        "Token and request totals are "
        "observed measurements."
    )

    print("\nMEASUREMENT COVERAGE")

    for mode, summary in (
            metrics["architectures"].items()
    ):

        print(f"\nMode {mode}")

        for field, measurement in (
                summary[
                    "all_execution_metrics"
                ].items()
        ):

            print(
                f"  {field}: "
                f'{measurement["measured_count"]}'
                f'/{summary["total_executions"]}'
            )


def print_lifecycle_comparison(dataset):

    print("\n" + "=" * 80)
    print("DYNAMIC KNOWLEDGE COMPARISON")
    print("=" * 80)

    references = {
        record["scenario_id"]: record
        for record in dataset[
            "ground_truth"
        ]["records"]
    }

    for scenario_id in (
            "E04", "E08", "E09", "E12"
    ):

        reference = references[
            scenario_id
        ]

        snapshot = reference["snapshot"]

        print("\n" + "-" * 80)

        print(
            f'{scenario_id} | '
            f'{reference["knowledge_state"]} | '
            f'V{snapshot["version"]} | '
            f'R{snapshot["activation_revision"]}'
        )

        print(
            "Question:",
            reference["question"],
        )

        print(
            "Ground truth:",
            reference["observed_outcome"],
        )

        for record in dataset["executions"]:

            if (
                    record["scenario_id"]
                    != scenario_id
            ):

                continue

            print(
                f'\nMode {record["mode"]}'
                f' | Trial {record["trial"]}'
                f' | {record["status"]}'
            )

            print(record["answer"])


def save_dataset(dataset):

    output_dir = (
            BASE_DIR / "output"
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%dT%H%M%S%fZ")

    output_file = (
            output_dir
            / (
                "live_full_evaluation_"
                f"{timestamp}_"
                f'{dataset["run_id"]}.json'
            )
    )

    output_file.write_text(
        json.dumps(
            dataset,
            indent=2,
            ensure_ascii=False,
            allow_nan=False,
        ),
        encoding="utf-8",
    )

    return output_file


def main():

    parser = argparse.ArgumentParser(
        description=(
            "Execute the complete Aurora Wealth "
            "live AI benchmark."
        )
    )

    parser.add_argument(
        "--live",
        action="store_true",
        help="Authorize live OpenAI requests.",
    )

    parser.add_argument(
        "--trials",
        type=int,
        choices=range(1, 6),
        default=1,
        help="Trials per architecture (1-5).",
    )

    args = parser.parse_args()

    print_header()

    print_plan(args.trials)

    if not args.live:

        print("\nOFFLINE PREVIEW COMPLETE")
        print("OpenAI API requests: 0")

        print(
            "Use --live to authorize "
            "the full benchmark."
        )

        return

    print("\nAUTHENTICATION PREFLIGHT")
    print("-" * 80)

    factory = LiveComparisonFactory()

    preflight = EvaluationPreflightService(
        client=factory.client,
        model=factory.model,
    ).validate()

    print(
        json.dumps(
            preflight,
            indent=2,
        )
    )

    if preflight["status"] != "PASSED":

        print(
            "\nBenchmark cancelled: "
            "preflight failed."
        )

        print(
            "Generation requests: 0"
        )

        sys.exit(1)

    print("\nSTARTING LIVE BENCHMARK")

    print(
        "This may take several minutes.",
        flush=True,
    )

    evaluator = AutomatedEvaluationService(
        comparison_factory=factory,
        trials=args.trials,
        execution_mode="live_openai",
    )

    dataset = evaluator.run()

    dataset["preflight"] = preflight

    dataset["configured_model"] = (
        factory.model
    )

    dataset["experiment_configuration"] = {
        "sdk_max_retries": 0,
        "trials_per_architecture": args.trials,
        "answer_scoring_performed": False,
        "mode_b_customer_id_supplied_when_known": True,
    }

    integrity = EvaluationIntegrityService(
    ).validate(dataset)

    dataset["integrity_validation"] = (
        integrity
    )

    metrics = EvaluationMetricsService(
    ).summarize(
        dataset["executions"]
    )

    dataset["operational_metrics"] = metrics

    output_file = save_dataset(dataset)

    print_metrics(metrics)

    print_lifecycle_comparison(dataset)

    print("\n" + "=" * 80)
    print("FINAL BENCHMARK SUMMARY")
    print("=" * 80)

    print(
        "Configured model:",
        factory.model,
    )

    print(
        "Ground truth references:",
        len(
            dataset[
                "ground_truth"
            ]["records"]
        ),
    )

    print(
        "Total AI executions:",
        metrics["total_executions"],
    )

    print(
        "Successful executions:",
        metrics["overall"][
            "successful_executions"
        ],
    )

    print(
        "Execution success rate:",
        metrics["overall"][
            "execution_success_rate"
        ],
    )

    print(
        "Integrity validation:",
        integrity["status"],
    )

    print(
        "Integrity issues:",
        integrity["issue_count"],
    )

    for issue in integrity["issues"]:

        print(
            f'  {issue["code"]}: '
            f'{issue["message"]}'
        )

    print(
        "Answer quality scoring: NOT PERFORMED"
    )

    print(
        "Dataset:",
        output_file,
    )

    if (
            integrity["status"] != "PASSED"
            or metrics["overall"][
        "unsuccessful_executions"
    ] > 0
    ):

        print(
            "\nWARNING: Benchmark requires review."
        )

        sys.exit(1)


if __name__ == "__main__":

    main()
