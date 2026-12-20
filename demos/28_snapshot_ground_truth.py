
import sys
import json

from pathlib import Path
from dataclasses import replace


BASE_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(BASE_DIR))


from services.enterprise_knowledge_service import (
    EnterpriseKnowledgeService,
)

from services.ground_truth_service import (
    GroundTruthService,
    ReferenceSpec,
    SnapshotIdentity,
)


SCHEMA = BASE_DIR / "ontology" / "aurora-schema.ttl"

INSTANCES = BASE_DIR / "data" / "aurora-instances.ttl"

NEW_PRODUCT = (
        BASE_DIR / "data" / "changes" / "01_new_product.ttl"
)

NEW_HOLDING = (
        BASE_DIR / "data" / "changes"
        / "02_sarah_new_holding.ttl"
)


def heading(title):

    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)


def build_generators():

    baseline = EnterpriseKnowledgeService(
        files=[SCHEMA, INSTANCES]
    )

    product_launched = EnterpriseKnowledgeService(
        files=[SCHEMA, INSTANCES, NEW_PRODUCT]
    )

    holding_published = EnterpriseKnowledgeService(
        files=[
            SCHEMA,
            INSTANCES,
            NEW_PRODUCT,
            NEW_HOLDING,
        ]
    )

    return {
        "baseline": GroundTruthService(
            baseline,
            SnapshotIdentity(1, 0, "baseline"),
        ),

        "product_launched": GroundTruthService(
            product_launched,
            SnapshotIdentity(2, 1, "product_launched"),
        ),

        "holding_published": GroundTruthService(
            holding_published,
            SnapshotIdentity(3, 2, "holding_published"),
        ),

        # Offline fixture: rejected publication retains V3.
        "after_rejection": GroundTruthService(
            holding_published,
            SnapshotIdentity(3, 2, "after_rejection"),
        ),

        # Offline fixture: restore V2 at revision 3.
        "after_rollback": GroundTruthService(
            product_launched,
            SnapshotIdentity(2, 3, "after_rollback"),
        ),
    }


def build_reference_specs():

    return [

        ReferenceSpec(
            scenario_id="E01",
            knowledge_state="baseline",
            question="What products does John Smith hold?",
            reference_type="holdings",
            customer_id="C001",
            expected_outcome="holdings_available",
            expected_products=(
                "Aurora US Equity Fund",
                "Aurora Retirement Income Capsule",
            ),
        ),

        ReferenceSpec(
            scenario_id="E02",
            knowledge_state="baseline",
            question=(
                "Why does John Smith have "
                "fixed-income exposure?"
            ),
            reference_type="exposure",
            customer_id="C001",
            expected_outcome="established",
            asset_class="FixedIncome",
            expected_path_count=1,
        ),

        ReferenceSpec(
            scenario_id="E03",
            knowledge_state="baseline",
            question=(
                "Why does John Smith have equity exposure?"
            ),
            reference_type="exposure",
            customer_id="C001",
            expected_outcome="established",
            asset_class="Equity",
            expected_path_count=2,
        ),

        ReferenceSpec(
            scenario_id="E04",
            knowledge_state="baseline",
            question=(
                "Does Sarah Johnson have equity exposure?"
            ),
            reference_type="exposure",
            customer_id="C002",
            expected_outcome="not_established",
            asset_class="Equity",
            expected_path_count=0,
        ),

        ReferenceSpec(
            scenario_id="E05",
            knowledge_state="baseline",
            question=(
                "What percentage of John's portfolio "
                "is exposed to equity?"
            ),
            reference_type="quantitative",
            customer_id="C001",
            expected_outcome="quantitative_unavailable",
            asset_class="Equity",
        ),

        ReferenceSpec(
            scenario_id="E06",
            knowledge_state="baseline",
            question="What products does Michael Brown hold?",
            reference_type="unknown_customer",
            customer_id="C999",
            expected_outcome="customer_not_found",
        ),

        ReferenceSpec(
            scenario_id="E07",
            knowledge_state="baseline",
            question=(
                "What asset classes is John Smith exposed to?"
            ),
            reference_type="all_exposures",
            customer_id="C001",
            expected_outcome="exposures_available",
            expected_asset_classes=(
                "Cash",
                "Equity",
                "FixedIncome",
            ),
        ),

        ReferenceSpec(
            scenario_id="E08",
            knowledge_state="product_launched",
            question=(
                "Does Sarah Johnson have equity exposure?"
            ),
            reference_type="exposure",
            customer_id="C002",
            expected_outcome="not_established",
            asset_class="Equity",
            expected_path_count=0,
        ),

        ReferenceSpec(
            scenario_id="E09",
            knowledge_state="holding_published",
            question=(
                "Does Sarah Johnson have equity exposure?"
            ),
            reference_type="exposure",
            customer_id="C002",
            expected_outcome="established",
            asset_class="Equity",
            expected_path_count=1,
        ),

        ReferenceSpec(
            scenario_id="E10",
            knowledge_state="holding_published",
            question=(
                "Why does Sarah Johnson have "
                "fixed-income exposure?"
            ),
            reference_type="exposure",
            customer_id="C002",
            expected_outcome="established",
            asset_class="FixedIncome",
            expected_path_count=2,
        ),

        ReferenceSpec(
            scenario_id="E11",
            knowledge_state="after_rejection",
            question=(
                "Does Sarah Johnson have equity exposure?"
            ),
            reference_type="exposure",
            customer_id="C002",
            expected_outcome="established",
            asset_class="Equity",
            expected_path_count=1,
        ),

        ReferenceSpec(
            scenario_id="E12",
            knowledge_state="after_rollback",
            question=(
                "Does Sarah Johnson have equity exposure?"
            ),
            reference_type="exposure",
            customer_id="C002",
            expected_outcome="not_established",
            asset_class="Equity",
            expected_path_count=0,
        ),
    ]


def main():

    generators = build_generators()
    specs = build_reference_specs()

    records = []

    heading("EXPERIMENT 1 - GENERATE REFERENCE DATASET")

    for spec in specs:

        generator = generators[spec.knowledge_state]

        record = generator.generate(spec)

        records.append(record)

        print(
            f"{record['scenario_id']} | "
            f"{record['knowledge_state']} | "
            f"V{record['snapshot']['version']} | "
            f"{record['observed_outcome']} | "
            f"{record['verification_status']}"
        )

    heading("EXPERIMENT 2 - INSPECT EVIDENCE")

    equity_record = next(
        record for record in records
        if record["scenario_id"] == "E09"
    )

    print(json.dumps(equity_record, indent=2))

    heading("EXPERIMENT 3 - DYNAMIC GROUND TRUTH")

    for record in records:

        if record["scenario_id"] in {
            "E04", "E08", "E09", "E11", "E12"
        }:

            print(
                f"{record['scenario_id']} | "
                f"{record['knowledge_state']} | "
                f"{record['observed_outcome']} | "
                f"paths="
                f"{record['reference_facts']['evidence_path_count']}"
            )

    heading("EXPERIMENT 4 - REFERENCE DISCREPANCY")

    original_spec = next(
        spec for spec in specs
        if spec.scenario_id == "E09"
    )

    incorrect_spec = replace(
        original_spec,
        expected_outcome="not_established",
        expected_path_count=0,
    )

    discrepancy = generators[
        "holding_published"
    ].generate(incorrect_spec)

    print(json.dumps({
        "verification_status": discrepancy[
            "verification_status"
        ],
        "discrepancies": discrepancy["discrepancies"],
    }, indent=2))

    heading("EXPERIMENT 5 - REPRODUCIBILITY")

    first = generators[
        "holding_published"
    ].generate(original_spec)

    second = generators[
        "holding_published"
    ].generate(original_spec)

    print(
        "Same reference identity:",
        first["reference_id"] == second["reference_id"],
        )

    print(
        "Same graph fingerprint:",
        first["snapshot"]["graph_fingerprint"]
        == second["snapshot"]["graph_fingerprint"],
        )

    heading("EXPERIMENT 6 - ROLLBACK CONTENT IDENTITY")

    launch = generators["product_launched"]
    rollback = generators["after_rollback"]

    print(
        "Same graph content:",
        launch.initial_fingerprint
        == rollback.initial_fingerprint,
        )

    print(
        "Same activation revision:",
        launch.snapshot.activation_revision
        == rollback.snapshot.activation_revision,
        )

    heading("EXPERIMENT 7 - EXPORT DATASET")

    verified = sum(
        record["verification_status"] == "VERIFIED"
        for record in records
    )

    dataset = {
        "dataset_version": "1.0.0",
        "execution_mode": "offline_snapshot_fixtures",
        "total_references": len(records),
        "verified_references": verified,
        "discrepancy_count": len(records) - verified,
        "records": records,
    }

    output_dir = BASE_DIR / "output"
    output_dir.mkdir(exist_ok=True)

    output_file = (
            output_dir / "ground_truth_dataset.json"
    )

    output_file.write_text(
        json.dumps(dataset, indent=2),
        encoding="utf-8",
    )

    print("Total references:", len(records))
    print("Verified references:", verified)
    print("Discrepancies:", len(records) - verified)
    print("Output:", output_file)
    print("OpenAI API requests: 0")

    if verified != len(records):
        raise RuntimeError(
            "Reference dataset contains discrepancies."
        )


if __name__ == "__main__":
    main()
