
from pathlib import Path
from dataclasses import asdict
from datetime import datetime, timezone
from hashlib import sha256
import json

from evaluation.scenarios import (
    KnowledgeState,
    get_scenarios,
    get_scenarios_by_state,
)

from services.knowledge_snapshot_manager import (
    KnowledgeSnapshotManager,
)

from services.ground_truth_service import (
    GroundTruthService,
    SnapshotIdentity,
)


BASE_DIR = Path(__file__).resolve().parents[1]

CHANGES_DIR = BASE_DIR / "data" / "changes"


class EvaluationLifecycleService:


    def __init__(self, on_reference_ready=None):

        if (
                on_reference_ready is not None
                and not callable(on_reference_ready)
        ):

            raise TypeError(
                "on_reference_ready must be callable."
            )

        self.on_reference_ready = on_reference_ready

        self.manager = KnowledgeSnapshotManager()

        self.records = []

        self.lifecycle_events = []

        self.product_file = (
                CHANGES_DIR / "01_new_product.ttl"
        )

        self.holding_file = (
                CHANGES_DIR / "02_sarah_new_holding.ttl"
        )

        self.invalid_file = (
                CHANGES_DIR / "03_invalid_product.ttl"
        )

        self.has_run = False


    def _generator(self, state):

        return GroundTruthService(
            self.manager.active_service,
            SnapshotIdentity(
                version=self.manager.active_version,
                activation_revision=self.manager.revision,
                knowledge_state=state.value,
            ),
        )

    def _active_metadata(self, state):

        return self._generator(
            state
        )._snapshot_metadata()

    def _record_event(self, action, state, **details):

        self.lifecycle_events.append({
            "action": action,
            "knowledge_state": state.value,
            "version": self.manager.active_version,
            "activation_revision": self.manager.revision,
            **details,
        })

    def _generate_state_references(self, state):

        generator = self._generator(state)

        for scenario in get_scenarios_by_state(state):

            record = generator.generate_for_scenario(
                scenario
            )

            self.records.append(record)

            if self.on_reference_ready is not None:

                if (
                        record["verification_status"]
                        != "VERIFIED"
                ):

                    raise RuntimeError(
                        "Cannot execute evaluation "
                        "against unverified ground truth: "
                        f"{scenario.scenario_id}"
                    )

                self.on_reference_ready(
                    scenario,
                    record,
                    self.manager.active_service,
                )

                generator._ensure_snapshot_unchanged()


    def _publish(self, files, description, state):

        candidate = self.manager.evaluate_candidate(
            change_files=files,
            description=description,
        )

        if candidate["result"]["status"] != "ACCEPTED":

            raise RuntimeError(
                f"Expected accepted candidate: "
                f"{description}"
            )

        snapshot = self.manager.publish_candidate()

        self._record_event(
            "PUBLISH",
            state,
            description=description,
        )

        return snapshot

    def _evaluate_governance(self):

        state = KnowledgeState.AFTER_REJECTION

        scenarios = get_scenarios_by_state(state)

        if len(scenarios) != 1:
            raise RuntimeError(
                "Expected one governance scenario."
            )

        scenario = scenarios[0]

        if scenario.reference_type != "governance":
            raise ValueError(
                "Expected a governance reference type."
            )

        before = self._active_metadata(state)

        before_service = self.manager.active_service

        before_history = self.manager.get_history()

        before_events = self.manager.get_events()

        files = [
            *self.manager.active_snapshot.change_files,
            self.invalid_file,
        ]

        candidate = self.manager.evaluate_candidate(
            change_files=files,
            description="Invalid product candidate",
        )

        candidate_status = candidate["result"]["status"]

        publication_blocked = False

        publication_error = None

        # Attempt publication to verify actual enforcement.
        try:

            self.manager.publish_candidate()

        except ValueError as error:

            publication_blocked = True

            publication_error = str(error)

        after = self._active_metadata(state)

        active_unchanged = (
                before["version"] == after["version"]
                and before["activation_revision"]
                == after["activation_revision"]
                and before["graph_fingerprint"]
                == after["graph_fingerprint"]
                and self.manager.active_service
                is before_service
                and self.manager.get_history()
                == before_history
                and self.manager.get_events()
                == before_events
        )

        checks = {
            "candidate_rejected": (
                    candidate_status == "REJECTED"
            ),
            "publication_blocked": publication_blocked,
            "active_knowledge_unchanged": active_unchanged,
        }

        discrepancies = [
            {
                "field": field,
                "expected": True,
                "observed": observed,
            }
            for field, observed in checks.items()
            if not observed
        ]

        observed_outcome = (
            "publication_blocked"
            if all(checks.values())
            else "governance_check_failed"
        )

        if observed_outcome != scenario.expected_outcome:

            discrepancies.append({
                "field": "outcome",
                "expected": scenario.expected_outcome,
                "observed": observed_outcome,
            })

        record = {
            "reference_schema_version": "1.1.0",
            "scenario_id": scenario.scenario_id,
            "category": scenario.category.value,
            "knowledge_state": state.value,
            "question": scenario.question,
            "snapshot": after,
            "curated_expectations": asdict(scenario),
            "expected_outcome": scenario.expected_outcome,
            "observed_outcome": observed_outcome,
            "required_claims": list(
                scenario.required_claims
            ),
            "forbidden_claims": list(
                scenario.forbidden_claims
            ),
            "explanation_required": (
                scenario.explanation_required
            ),
            "reference_facts": {
                "outcome": observed_outcome,
                "candidate_status": candidate_status,
                "checks": checks,
                "publication_error": publication_error,
                "candidate_result": candidate["result"],
                "before_snapshot": before,
                "after_snapshot": after,
            },
            "verification_status": (
                "VERIFIED"
                if not discrepancies
                else "DISCREPANCY"
            ),
            "discrepancies": discrepancies,
        }

        canonical_record = json.dumps(
            record,
            sort_keys=True,
            separators=(",", ":"),
        )

        record["reference_id"] = sha256(
            canonical_record.encode("utf-8")
        ).hexdigest()

        record["generated_at"] = datetime.now(
            timezone.utc
        ).isoformat()

        self.records.append(record)

        self._record_event(
            "REJECTION_CHECK",
            state,
            candidate_status=candidate_status,
            publication_blocked=publication_blocked,
            active_knowledge_unchanged=active_unchanged,
        )

        self.manager.discard_candidate()

        if discrepancies:

            raise RuntimeError(
                "Knowledge governance verification failed."
            )

    def run(self):

        if self.has_run:
            raise RuntimeError(
                "Create a new lifecycle service "
                "for each evaluation run."
            )

        self.has_run = True

        # Stage 1: Baseline knowledge.
        self._record_event(
            "INITIALIZE",
            KnowledgeState.BASELINE,
        )

        self._generate_state_references(
            KnowledgeState.BASELINE
        )

        # Stage 2: Publish the product only.
        product_snapshot = self._publish(
            files=[self.product_file],
            description="New product launch",
            state=KnowledgeState.PRODUCT_LAUNCHED,
        )

        self._generate_state_references(
            KnowledgeState.PRODUCT_LAUNCHED
        )

        # Stage 3: Publish Sarah's holding.
        self._publish(
            files=[
                self.product_file,
                self.holding_file,
            ],
            description="Sarah acquires new product",
            state=KnowledgeState.HOLDING_PUBLISHED,
        )

        self._generate_state_references(
            KnowledgeState.HOLDING_PUBLISHED
        )

        # Stage 4: Verify rejection and publication blocking.
        self._evaluate_governance()

        # Stage 5: Restore the product-only snapshot.
        self.manager.rollback(
            product_snapshot.version
        )

        self._record_event(
            "ROLLBACK",
            KnowledgeState.AFTER_ROLLBACK,
        )

        self._generate_state_references(
            KnowledgeState.AFTER_ROLLBACK
        )

        expected_ids = {
            scenario.scenario_id
            for scenario in get_scenarios()
        }

        actual_ids = {
            record["scenario_id"]
            for record in self.records
        }

        if (
                actual_ids != expected_ids
                or len(self.records) != len(expected_ids)
        ):
            raise RuntimeError(
                "Evaluation dataset does not match "
                "the authoritative scenario catalog."
            )

        verified = sum(
            record["verification_status"] == "VERIFIED"
            for record in self.records
        )

        return {
            "dataset_version": "1.1.0",
            "execution_mode": "actual_knowledge_lifecycle",
            "total_references": len(self.records),
            "verified_references": verified,
            "discrepancy_count": (
                    len(self.records) - verified
            ),
            "lifecycle_events": self.lifecycle_events,
            "snapshot_history": self.manager.get_history(),
            "activation_events": self.manager.get_events(),
            "records": self.records,
        }
