
import sys
import json

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(BASE_DIR))


from services.evaluation_lifecycle_service import (
    EvaluationLifecycleService,
)


def heading(title):

    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)


def main():

    lifecycle = EvaluationLifecycleService()

    dataset = lifecycle.run()

    records = {
        record["scenario_id"]: record
        for record in dataset["records"]
    }

    heading("EXPERIMENT 1 - ACTUAL KNOWLEDGE LIFECYCLE")

    for event in dataset["lifecycle_events"]:

        print(
            f"{event['action']} | "
            f"{event['knowledge_state']} | "
            f"V{event['version']} | "
            f"Revision {event['activation_revision']}"
        )

    heading("EXPERIMENT 2 - AUTHORITATIVE SCENARIO REFERENCES")

    for record in dataset["records"]:

        print(
            f"{record['scenario_id']} | "
            f"{record['category']} | "
            f"{record['observed_outcome']} | "
            f"{record['verification_status']}"
        )

    heading("EXPERIMENT 3 - ACTUAL CUSTOMER RESOLUTION")

    print(json.dumps(
        records["E06"]["reference_facts"],
        indent=2,
    ))

    heading("EXPERIMENT 4 - GOVERNANCE VERIFICATION")

    governance = records["E11"]

    print("Question:", governance["question"])

    print(
        "Expected:",
        governance["expected_outcome"],
    )

    print(
        "Observed:",
        governance["observed_outcome"],
    )

    print(json.dumps(
        governance["reference_facts"]["checks"],
        indent=2,
    ))

    heading("EXPERIMENT 5 - KNOWLEDGE FRESHNESS")

    for scenario_id in ("E04", "E08", "E09", "E12"):

        record = records[scenario_id]

        print(
            f"{scenario_id} | "
            f"V{record['snapshot']['version']} | "
            f"{record['observed_outcome']} | "
            f"paths="
            f"{record['reference_facts']['evidence_path_count']}"
        )

    heading("EXPERIMENT 6 - ROLLBACK CONTENT IDENTITY")

    launch = records["E08"]["snapshot"]

    rollback = records["E12"]["snapshot"]

    print(
        "Same graph content:",
        launch["graph_fingerprint"]
        == rollback["graph_fingerprint"],
        )

    print(
        "Same knowledge version:",
        launch["version"] == rollback["version"],
        )

    print(
        "Same activation revision:",
        launch["activation_revision"]
        == rollback["activation_revision"],
        )

    heading("EXPERIMENT 7 - ACTIVATION HISTORY")

    for event in dataset["activation_events"]:

        print(
            f"{event['action']} | "
            f"V{event['version']} | "
            f"Revision {event['revision']}"
        )

    heading("EXPERIMENT 8 - EXPORT INTEGRATED DATASET")

    output_dir = BASE_DIR / "output"

    output_dir.mkdir(exist_ok=True)

    output_file = (
            output_dir / "integrated_ground_truth_dataset.json"
    )

    output_file.write_text(
        json.dumps(dataset, indent=2),
        encoding="utf-8",
    )

    print(
        "Total references:",
        dataset["total_references"],
    )

    print(
        "Verified references:",
        dataset["verified_references"],
    )

    print(
        "Discrepancies:",
        dataset["discrepancy_count"],
    )

    print("Output:", output_file)

    print("OpenAI API requests: 0")

    if dataset["discrepancy_count"]:

        raise RuntimeError(
            "Integrated reference verification failed."
        )


if __name__ == "__main__":
    main()
