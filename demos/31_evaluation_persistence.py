
import argparse
import json
import sys

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(BASE_DIR))


from services.evaluation_metrics_service import (
    EvaluationMetricsService,
)

from services.evaluation_results_repository import (
    EvaluationResultsRepository,
)


def format_value(value):

    if value is None:
        return "N/A"

    return f"{value:,.2f}"


def main():

    parser = argparse.ArgumentParser()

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

    print("=" * 70)
    print("AURORA WEALTH - EVALUATION PERSISTENCE")
    print("=" * 70)

    with args.input.open(
            "r",
            encoding="utf-8",
    ) as file:

        dataset = json.load(file)

    print(f"\nInput dataset: {args.input}")
    print(f"Run ID: {dataset['run_id']}")
    print(
        f"Execution mode: "
        f"{dataset.get('execution_mode')}"
    )

    metrics_service = EvaluationMetricsService()

    metrics = metrics_service.summarize(dataset)

    print("\nARCHITECTURE PERFORMANCE")
    print("-" * 70)

    for mode, summary in metrics["architectures"].items():

        successful_metrics = summary[
            "successful_execution_metrics"
        ]

        all_metrics = summary[
            "all_execution_metrics"
        ]

        print(f"\nMode {mode}: {summary['architecture']}")

        print(
            f"Executions: "
            f"{summary['total_executions']}"
        )

        print(
            f"Successful executions: "
            f"{summary['successful_executions']}"
        )

        print(
            "Execution success rate: "
            + format_value(
                summary["execution_success_rate"]
            )
            + "%"
        )

        print(
            "Average successful latency: "
            + format_value(
                successful_metrics[
                    "elapsed_seconds"
                ]["average"]
            )
            + " seconds"
        )

        print(
            "P95 successful latency: "
            + format_value(
                successful_metrics[
                    "elapsed_seconds"
                ]["p95"]
            )
            + " seconds"
        )

        print(
            "Average successful tokens: "
            + format_value(
                successful_metrics[
                    "total_tokens"
                ]["average"]
            )
        )

        print(
            "Token measurement coverage: "
            + format_value(
                successful_metrics[
                    "total_tokens"
                ]["coverage_percentage"]
            )
            + "%"
        )

        print(
            "Observed API requests: "
            + format_value(
                all_metrics["api_calls"]["sum"]
            )
        )

        print(
            "Observed tool calls: "
            + format_value(
                all_metrics["tool_calls"]["sum"]
            )
        )

    repository = EvaluationResultsRepository()

    print("\nPERSISTING EVALUATION")
    print("-" * 70)

    try:

        path = repository.save(
            dataset,
            metrics,
        )

        print(f"Saved: {path}")

    except FileExistsError:

        existing = repository.load(
            dataset["run_id"]
        )

        if (
                existing["dataset"] != dataset
                or existing["metrics"] != metrics
        ):
            raise RuntimeError(
                "Existing run contains different content."
            )

        print(
            "Identical evaluation already persisted."
        )

    restored = repository.load(
        dataset["run_id"]
    )

    assert restored["dataset"] == dataset
    assert restored["metrics"] == metrics

    print("\nINTEGRITY VERIFICATION")
    print("-" * 70)

    print("Checksum verification: PASSED")
    print("Dataset restoration: PASSED")
    print("Metrics restoration: PASSED")

    print("\nEVALUATION HISTORY")
    print("-" * 70)

    for run in repository.list_runs():

        print(
            f"{run['run_id']} | "
            f"{run['execution_mode']} | "
            f"{run['total_executions']} executions"
        )

    print("\nSUMMARY")
    print("-" * 70)

    print(
        f"Total executions analyzed: "
        f"{metrics['total_executions']}"
    )

    print("New API requests made: 0")
    print("Answer quality evaluated: No")
    print("Persistence verification: PASSED")


if __name__ == "__main__":
    main()
