
import sys
import json

from copy import deepcopy
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(BASE_DIR))


from services.evaluation_integrity_service import (
    EvaluationIntegrityService,
)


def print_result(title, result):

    print("\n" + title)
    print("-" * 70)

    print("Status:", result["status"])

    print(
        "Expected executions:",
        result["expected_executions"],
    )

    print(
        "Actual executions:",
        result["actual_executions"],
    )

    print("Issues:", result["issue_count"])

    for issue in result["issues"]:

        print(
            f'  {issue["code"]}: '
            f'{issue["message"]}'
        )


def main():

    print("=" * 75)
    print("AURORA WEALTH")
    print("EVALUATION BENCHMARK READINESS")
    print("=" * 75)

    input_file = (
            BASE_DIR
            / "output"
            / "automated_evaluation_mock.json"
    )

    if not input_file.exists():

        raise FileNotFoundError(
            "Run demos/30_automated_evaluation.py first."
        )

    dataset = json.loads(
        input_file.read_text(
            encoding="utf-8"
        )
    )

    validator = EvaluationIntegrityService()

    # Experiment 1: Validate original dataset.

    original = validator.validate(dataset)

    print_result(
        "EXPERIMENT 1: ORIGINAL DATASET",
        original,
    )

    if original["status"] != "PASSED":

        raise RuntimeError(
            "Original dataset failed validation."
        )

    # Experiment 2: Incorrect knowledge snapshot.

    wrong_snapshot = deepcopy(dataset)

    record = next(
        item
        for item in wrong_snapshot["executions"]
        if item["scenario_id"] == "E09"
        and item["mode"] == "C"
    )

    record["knowledge_version"] = 1

    result = validator.validate(
        wrong_snapshot
    )

    print_result(
        "EXPERIMENT 2: INCORRECT SNAPSHOT",
        result,
    )

    # Experiment 3: Missing execution.

    missing = deepcopy(dataset)

    missing["executions"].pop()

    result = validator.validate(missing)

    print_result(
        "EXPERIMENT 3: MISSING EXECUTION",
        result,
    )

    # Experiment 4: Context leakage.

    leaked = deepcopy(dataset)

    record = next(
        item
        for item in leaked["executions"]
        if item["mode"] == "A"
    )

    record["context"] = {
        "customer_id": "C001",
        "product": "Aurora US Equity Fund",
    }

    result = validator.validate(leaked)

    print_result(
        "EXPERIMENT 4: CONTEXT LEAKAGE",
        result,
    )

    # Experiment 5: Model inconsistency.

    inconsistent = deepcopy(dataset)

    inconsistent["executions"][0][
        "model"
    ] = "different-model"

    result = validator.validate(
        inconsistent
    )

    print_result(
        "EXPERIMENT 5: MODEL INCONSISTENCY",
        result,
    )

    output_file = (
            BASE_DIR
            / "output"
            / "evaluation_readiness_report.json"
    )

    output_file.write_text(
        json.dumps(original, indent=2),
        encoding="utf-8",
    )

    print("\n" + "=" * 75)
    print("FINAL SUMMARY")
    print("=" * 75)

    print(
        "Dataset integrity:",
        original["status"],
    )

    print("Answer quality evaluated: NO")
    print("OpenAI API requests: 0")
    print("Report:", output_file)


if __name__ == "__main__":

    main()
