
import sys
import json
import argparse

from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4


BASE_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(BASE_DIR))


from evaluation.scenarios import get_scenario

from services.knowledge_snapshot_manager import (
    KnowledgeSnapshotManager,
)

from services.ground_truth_service import (
    GroundTruthService,
    SnapshotIdentity,
)

from services.evaluation_execution_service import (
    EvaluationExecutionService,
)

from services.live_comparison_factory import (
    LiveComparisonFactory,
)


def timestamp():

    return datetime.now(
        timezone.utc
    ).isoformat()


def print_reference(reference):

    print("\nVERIFIED GROUND TRUTH")
    print("-" * 75)

    print(
        "Scenario:",
        reference["scenario_id"],
    )

    print(
        "Expected outcome:",
        reference["expected_outcome"],
    )

    print(
        "Observed outcome:",
        reference["observed_outcome"],
    )

    print(
        "Verification:",
        reference["verification_status"],
    )

    facts = reference["reference_facts"]

    print(
        "Evidence paths:",
        facts["evidence_path_count"],
    )

    for path in facts["evidence_paths"]:

        print(
            f'  Portfolio {path["portfolio_id"]}'
            f' -> {path["product_name"]}'
            f' -> {path["asset_class"]}'
        )


def print_execution(record):

    print("\n" + "=" * 75)

    print(
        f'MODE {record["mode"]}: '
        f'{record["architecture"]}'
    )

    print("=" * 75)

    print("Status:", record["status"])

    print("Model:", record["model"])

    print("\nANSWER")

    print(record["answer"])

    print("\nOPERATIONAL METRICS")

    for field, value in record["metrics"].items():

        print(f"  {field}: {value}")

    if record["error_type"]:

        print(
            "Error type:",
            record["error_type"],
        )

    if record["context"] is not None:

        print("\nRETRIEVED CONTEXT")

        print(
            json.dumps(
                record["context"],
                indent=2,
                ensure_ascii=False,
            )
        )

    if record["tool_trace"]:

        print("\nSEMANTIC TOOL TRACE")

        for call in record["tool_trace"]:

            print(
                "Tool:",
                call.get("name")
                or call.get("tool"),
                )

            print(
                "Arguments:",
                call.get("arguments"),
            )

            print(
                "Execution seconds:",
                call.get("execution_seconds"),
            )


def main():

    parser = argparse.ArgumentParser(
        description=(
            "Run the first live Aurora Wealth "
            "evaluation experiment."
        )
    )

    parser.add_argument(
        "--live",
        action="store_true",
        help="Authorize actual OpenAI API requests.",
    )

    args = parser.parse_args()

    print("=" * 75)
    print("AURORA WEALTH")
    print("LIVE SINGLE-SCENARIO EVALUATION")
    print("=" * 75)

    run_id = str(uuid4())

    started_at = timestamp()

    scenario = get_scenario("E02")

    manager = KnowledgeSnapshotManager()

    knowledge = manager.active_service

    generator = GroundTruthService(
        knowledge,
        SnapshotIdentity(
            version=manager.active_version,
            activation_revision=manager.revision,
            knowledge_state=(
                scenario.knowledge_state.value
            ),
        ),
    )

    reference = generator.generate_for_scenario(
        scenario
    )

    if (
            reference["verification_status"]
            != "VERIFIED"
    ):

        raise RuntimeError(
            "Ground truth verification failed."
        )

    snapshot = reference["snapshot"]

    print("\nQuestion:", scenario.question)

    print(
        "Knowledge version:",
        snapshot["version"],
    )

    print(
        "Activation revision:",
        snapshot["activation_revision"],
    )

    print_reference(reference)

    if not args.live:

        print("\nDRY RUN COMPLETE")

        print("OpenAI API requests: 0")

        print(
            "Add --live to execute the "
            "three AI architectures."
        )

        return

    factory = LiveComparisonFactory()

    comparison = factory(knowledge)

    if comparison.knowledge_service is not knowledge:

        raise RuntimeError(
            "Incorrect knowledge snapshot binding."
        )

    executor = EvaluationExecutionService(
        comparison
    )

    executions = []

    for mode in ("A", "B", "C"):

        print(
            f"\nExecuting Mode {mode}...",
            flush=True,
        )

        execution_started = timestamp()

        result = executor.execute(
            mode=mode,
            question=scenario.question,
            customer_id=scenario.customer_id,
        )

        generator._ensure_snapshot_unchanged()

        record = {
            "execution_id": str(uuid4()),
            "run_id": run_id,
            "scenario_id": scenario.scenario_id,
            "reference_id": reference["reference_id"],
            "knowledge_state": (
                scenario.knowledge_state.value
            ),
            "knowledge_version": snapshot["version"],
            "activation_revision": (
                snapshot["activation_revision"]
            ),
            "graph_fingerprint": (
                snapshot["graph_fingerprint"]
            ),
            "trial": 1,
            "started_at": execution_started,
            "completed_at": timestamp(),
            **result,
        }

        executions.append(record)

        print_execution(record)

    models = {
        record["model"]
        for record in executions
        if record["status"] == "success"
           and record["model"]
    }

    all_models_reported = all(
        bool(record["model"])
        for record in executions
    )

    same_reported_model = (
            len(models) == 1
            and all_models_reported
            and all(
        record["status"] == "success"
        for record in executions
    )
    )

    dataset = {
        "schema_version": "1.0.0",
        "run_id": run_id,
        "execution_mode": "live_single_scenario",
        "started_at": started_at,
        "completed_at": timestamp(),
        "scenario_id": scenario.scenario_id,
        "configured_model": factory.model,
        "total_executions": len(executions),
        "experiment_configuration": {
            "execution_order": ["A", "B", "C"],
            "sdk_max_retries": 0,
            "trials_per_architecture": 1,
            "answer_scoring_performed": False,
            "mode_b_customer_id_supplied": True,
        },
        "reference": reference,
        "executions": executions,
        "model_consistency": {
            "all_models_reported": (
                all_models_reported
            ),
            "same_reported_model": (
                same_reported_model
            ),
            "reported_models": sorted(models),
        },
    }

    output_dir = BASE_DIR / "output"

    output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_file = (
            output_dir
            / "live_single_evaluation_E02.json"
    )

    output_file.write_text(
        json.dumps(
            dataset,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print("\n" + "=" * 75)
    print("COMPARATIVE EXECUTION SUMMARY")
    print("=" * 75)

    print(
        f'{"Mode":<8}'
        f'{"Status":<14}'
        f'{"Latency":<14}'
        f'{"Tokens":<12}'
        f'{"API calls":<12}'
        f'{"Tools":<10}'
    )

    print("-" * 75)

    for record in executions:

        metrics = record["metrics"]

        print(
            f'{record["mode"]:<8}'
            f'{record["status"]:<14}'
            f'{str(metrics["elapsed_seconds"]):<14}'
            f'{str(metrics["total_tokens"]):<12}'
            f'{str(metrics["api_calls"]):<12}'
            f'{str(metrics["tool_calls"]):<10}'
        )

    print(
        "\nSuccessful executions:",
        sum(
            record["status"] == "success"
            for record in executions
        ),
    )

    print(
        "Total executions:",
        len(executions),
    )

    print(
        "Same reported model:",
        same_reported_model,
    )

    print(
        "Answer quality scoring: NOT PERFORMED"
    )

    print("Dataset:", output_file)

    if any(
            record["status"] != "success"
            for record in executions
    ):

        print(
            "\nWARNING: One or more "
            "architecture executions failed."
        )

        sys.exit(1)


if __name__ == "__main__":

    main()
