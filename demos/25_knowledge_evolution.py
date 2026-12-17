import sys
import json

from pathlib import Path


BASE_DIR = Path(
    __file__
).resolve().parents[1]

sys.path.insert(
    0,
    str(BASE_DIR)
)


from services.knowledge_evolution_service import (
    KnowledgeEvolutionService
)


CHANGES_DIR = (
        BASE_DIR / "data" / "changes"
)


NEW_PRODUCT = (
        CHANGES_DIR / "01_new_product.ttl"
)

NEW_HOLDING = (
        CHANGES_DIR / "02_sarah_new_holding.ttl"
)

INVALID_PRODUCT = (
        CHANGES_DIR / "03_invalid_product.ttl"
)


def print_heading(title):

    print("\n" + "=" * 70)

    print(title)

    print("=" * 70)


def print_exposures(service):

    result = service.get_customer_exposures(
        "C002"
    )

    print("\nSarah Johnson exposures:")

    print(
        json.dumps(
            result,
            indent=2
        )
    )

    for asset in [
        "Equity",
        "FixedIncome",
    ]:

        explanation = (
            service.explain_customer_exposure(
                "C002",
                asset
            )
        )

        print(
            f"\n{asset}: "
            f"established="
            f"{explanation['established']}, "
            f"evidence_paths="
            f"{len(explanation['evidence_paths'])}"
        )


def print_candidate(result):

    print(
        f"\nCandidate status: "
        f"{result['status']}"
    )

    print(
        f"Elapsed seconds: "
        f"{result['elapsed_seconds']}"
    )

    if result["status"] != "ACCEPTED":

        print(
            json.dumps(
                result["pipeline_result"],
                indent=2,
                default=str
            )
        )

        return

    changes = result["changes"]

    for category in [
        "asserted_changes",
        "reasoned_changes",
        "named_inferred_changes",
        "business_exposure_changes",
    ]:

        delta = changes[category]

        print(f"\n{category}:")

        print(
            f"  Before: {delta['before_count']}"
        )

        print(
            f"  After: {delta['after_count']}"
        )

        print(
            f"  Added: {delta['added_count']}"
        )

        print(
            f"  Removed: {delta['removed_count']}"
        )

    print("\nBusiness exposure changes:")

    print(
        json.dumps(
            changes["business_exposure_changes"],
            indent=2
        )
    )

    print("\nEvidence changes:")

    print(
        json.dumps(
            changes["evidence_changes"],
            indent=2
        )
    )

    print_exposures(
        result["candidate_service"]
    )


def main():

    evolution = KnowledgeEvolutionService()

    baseline = evolution.baseline_service

    print_heading(
        "STAGE 0 - BASELINE KNOWLEDGE"
    )

    print(
        f"Asserted triples: "
        f"{len(baseline.asserted)}"
    )

    print(
        f"Reasoned triples: "
        f"{len(baseline.reasoned)}"
    )

    print_exposures(baseline)

    print_heading(
        "STAGE 1 - NEW PRODUCT LAUNCH"
    )

    stage1 = evolution.evaluate([
        NEW_PRODUCT
    ])

    print_candidate(stage1)

    if stage1["status"] != "ACCEPTED":

        return

    print_heading(
        "STAGE 2 - SARAH ACQUIRES NEW PRODUCT"
    )

    stage2 = evolution.evaluate(
        [
            NEW_PRODUCT,
            NEW_HOLDING,
        ],
        before_service=(
            stage1["candidate_service"]
        )
    )

    print_candidate(stage2)

    if stage2["status"] != "ACCEPTED":

        return

    print_heading(
        "STAGE 3 - INVALID PRODUCT"
    )

    stage3 = evolution.evaluate(
        [
            NEW_PRODUCT,
            NEW_HOLDING,
            INVALID_PRODUCT,
        ],
        before_service=(
            stage2["candidate_service"]
        )
    )

    print_candidate(stage3)

    print_heading(
        "STAGE 4 - REMOVE NEW HOLDING"
    )

    stage4 = evolution.evaluate(
        [
            NEW_PRODUCT,
        ],
        before_service=(
            stage2["candidate_service"]
        )
    )

    print_candidate(stage4)

    print_heading(
        "STAGE 5 - VERIFY BASELINE UNCHANGED"
    )

    print(
        f"Baseline asserted triples: "
        f"{len(baseline.asserted)}"
    )

    print(
        f"Baseline reasoned triples: "
        f"{len(baseline.reasoned)}"
    )

    print_exposures(baseline)


if __name__ == "__main__":

    main()