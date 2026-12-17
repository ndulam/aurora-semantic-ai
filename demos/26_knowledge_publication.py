import sys
import json

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(
    0,
    str(BASE_DIR)
)

from services.knowledge_snapshot_manager import (
    KnowledgeSnapshotManager
)


CHANGES = BASE_DIR / "data" / "changes"

PRODUCT = CHANGES / "01_new_product.ttl"

HOLDING = CHANGES / "02_sarah_new_holding.ttl"

INVALID = CHANGES / "03_invalid_product.ttl"


def print_state(manager, title):

    service = manager.active_service

    equity = service.explain_customer_exposure(
        "C002",
        "Equity"
    )

    fixed_income = (
        service.explain_customer_exposure(
            "C002",
            "FixedIncome"
        )
    )

    print("\n" + "=" * 65)

    print(title)

    print("=" * 65)

    print(
        "Active version:",
        manager.active_version
    )

    print(
        "Activation revision:",
        manager.revision
    )

    print(
        "Asserted triples:",
        len(service.asserted)
    )

    print(
        "Reasoned triples:",
        len(service.reasoned)
    )

    print(
        "Sarah equity established:",
        equity["established"]
    )

    print(
        "Sarah fixed-income paths:",
        len(fixed_income["evidence_paths"])
    )


def main():

    manager = KnowledgeSnapshotManager()

    print_state(
        manager,
        "INITIAL BASELINE"
    )

    candidate = manager.evaluate_candidate(
        [PRODUCT],
        "New product launch"
    )

    print(
        "\nCandidate status:",
        candidate["result"]["status"]
    )

    print_state(
        manager,
        "PRODUCT EVALUATED BUT NOT PUBLISHED"
    )

    manager.publish_candidate()

    print_state(
        manager,
        "PRODUCT PUBLISHED"
    )

    candidate = manager.evaluate_candidate(
        [PRODUCT, HOLDING],
        "Sarah acquires new product"
    )

    print(
        "\nCandidate status:",
        candidate["result"]["status"]
    )

    manager.publish_candidate()

    print_state(
        manager,
        "HOLDING PUBLISHED"
    )

    candidate = manager.evaluate_candidate(
        [PRODUCT, HOLDING, INVALID],
        "Invalid product"
    )

    print(
        "\nInvalid candidate status:",
        candidate["result"]["status"]
    )

    try:

        manager.publish_candidate()

    except ValueError as error:

        print(
            "Publication blocked:",
            error
        )

    print_state(
        manager,
        "ACTIVE KNOWLEDGE AFTER REJECTION"
    )

    manager.rollback(2)

    print_state(
        manager,
        "ROLLBACK TO PRODUCT LAUNCH"
    )

    manager.rollback(3)

    print_state(
        manager,
        "RESTORE HOLDING SNAPSHOT"
    )

    manager.evaluate_candidate(
        [PRODUCT],
        "Holding correction"
    )

    manager.publish_candidate()

    print_state(
        manager,
        "CORRECTION PUBLISHED"
    )

    print("\nSNAPSHOT HISTORY")

    print(
        json.dumps(
            manager.get_history(),
            indent=2
        )
    )

    print("\nACTIVATION EVENTS")

    print(
        json.dumps(
            manager.get_events(),
            indent=2
        )
    )


if __name__ == "__main__":

    main()