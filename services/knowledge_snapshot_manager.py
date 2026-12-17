from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from services.enterprise_knowledge_service import (
    EnterpriseKnowledgeService
)

from services.knowledge_evolution_service import (
    KnowledgeEvolutionService
)


@dataclass(frozen=True)
class KnowledgeSnapshot:

    version: int
    description: str
    created_at: str
    change_files: tuple
    service: EnterpriseKnowledgeService


class KnowledgeSnapshotManager:

    def __init__(self, evolution_service=None):

        self.evolution = (
                evolution_service
                or KnowledgeEvolutionService()
        )

        baseline = KnowledgeSnapshot(
            version=1,
            description="Baseline knowledge",
            created_at=self.timestamp(),
            change_files=(),
            service=self.evolution.baseline_service,
        )

        self._snapshots = {
            1: baseline
        }

        self._active_version = 1

        self._next_version = 2

        self._revision = 0

        self._candidate = None

        self._events = []

        self._record_event(
            "INITIALIZE",
            1
        )

    @staticmethod
    def timestamp():

        return datetime.now(
            timezone.utc
        ).isoformat()

    @property
    def active_snapshot(self):

        return self._snapshots[
            self._active_version
        ]

    @property
    def active_service(self):

        return self.active_snapshot.service

    @property
    def active_version(self):

        return self._active_version

    @property
    def revision(self):

        return self._revision

    def _record_event(self, action, version):

        self._events.append({
            "action": action,
            "version": version,
            "revision": self._revision,
            "timestamp": self.timestamp(),
        })

    def get_history(self):

        return [
            {
                "version": snapshot.version,
                "description": snapshot.description,
                "created_at": snapshot.created_at,
                "active": (
                        snapshot.version
                        == self._active_version
                ),
                "asserted_triples": len(
                    snapshot.service.asserted
                ),
                "reasoned_triples": len(
                    snapshot.service.reasoned
                ),
                "change_files": [
                    str(file)
                    for file in snapshot.change_files
                ],
            }
            for snapshot in self._snapshots.values()
        ]

    def get_events(self):

        return [
            dict(event)
            for event in self._events
        ]

    def evaluate_candidate(
            self,
            change_files,
            description,
    ):

        self._candidate = None

        files = tuple(
            dict.fromkeys(
                Path(file).resolve()
                for file in change_files
            )
        )

        result = self.evolution.evaluate(
            change_files=files,
            before_service=self.active_service,
        )

        self._candidate = {
            "base_version": self.active_version,
            "base_revision": self.revision,
            "description": description,
            "change_files": files,
            "result": result,
        }

        return self.get_candidate()

    def get_candidate(self):

        if self._candidate is None:

            return None

        from copy import deepcopy

        candidate = self._candidate

        result = {
            key: value
            for key, value
            in candidate["result"].items()
            if key != "candidate_service"
        }

        return {
            "base_version": candidate["base_version"],
            "base_revision": candidate["base_revision"],
            "description": candidate["description"],
            "change_files": [
                str(file)
                for file in candidate["change_files"]
            ],
            "result": deepcopy(result),
        }

    def discard_candidate(self):

        self._candidate = None

    def publish_candidate(self):

        if self._candidate is None:

            raise RuntimeError(
                "No candidate is available."
            )

        candidate = self._candidate

        if (
                candidate["base_revision"]
                != self.revision
        ):

            raise RuntimeError(
                "Candidate is stale. "
                "Evaluate it again."
            )

        result = candidate["result"]

        if result["status"] != "ACCEPTED":

            raise ValueError(
                "Only accepted candidates "
                "can be published."
            )

        service = result["candidate_service"]

        if service is None:

            raise RuntimeError(
                "Candidate service is missing."
            )

        if (
                service.get_validation_status()["status"]
                != "ACCEPTED"
        ):

            raise ValueError(
                "Candidate knowledge is not accepted."
            )

        version = self._next_version

        snapshot = KnowledgeSnapshot(
            version=version,
            description=candidate["description"],
            created_at=self.timestamp(),
            change_files=candidate["change_files"],
            service=service,
        )

        self._snapshots[version] = snapshot

        self._active_version = version

        self._next_version += 1

        self._revision += 1

        self._candidate = None

        self._record_event(
            "PUBLISH",
            version
        )

        return snapshot

    def rollback(self, version):

        if version not in self._snapshots:

            raise LookupError(
                f"Unknown snapshot version: {version}"
            )

        if version == self._active_version:

            return self.active_snapshot

        self._active_version = version

        self._revision += 1

        self._candidate = None

        self._record_event(
            "ROLLBACK",
            version
        )

        return self.active_snapshot