
import hashlib
import json
import os
import re
import tempfile

from pathlib import Path
from datetime import datetime, timezone


BASE_DIR = Path(__file__).resolve().parents[1]


class EvaluationResultsRepository:

    SCHEMA_VERSION = "1.0.0"

    def __init__(self, output_dir=None):

        self.output_dir = (
            Path(output_dir)
            if output_dir is not None
            else BASE_DIR / "output" / "evaluation_runs"
        )

        self.output_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

    @staticmethod
    def _checksum(payload):

        serialized = json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        )

        return hashlib.sha256(
            serialized.encode("utf-8")
        ).hexdigest()

    def _get_path(self, run_id):

        if (
                not isinstance(run_id, str)
                or not re.fullmatch(
            r"[A-Za-z0-9_-]{1,128}",
            run_id,
        )
        ):
            raise ValueError("Invalid evaluation run ID.")

        return self.output_dir / f"{run_id}.json"

    def save(self, dataset, metrics):

        run_id = dataset.get("run_id")

        path = self._get_path(run_id)

        if metrics.get("run_id") != run_id:
            raise ValueError(
                "Dataset and metrics run IDs do not match."
            )

        if path.exists():
            raise FileExistsError(
                f"Evaluation run already exists: {run_id}"
            )

        payload = {
            "repository_schema_version": self.SCHEMA_VERSION,
            "run_id": run_id,
            "persisted_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "dataset": dataset,
            "metrics": metrics,
        }

        record = {
            "payload": payload,
            "checksum": self._checksum(payload),
        }

        temporary_path = None

        try:

            with tempfile.NamedTemporaryFile(
                    mode="w",
                    encoding="utf-8",
                    dir=self.output_dir,
                    suffix=".tmp",
                    delete=False,
            ) as temporary_file:

                temporary_path = Path(
                    temporary_file.name
                )

                json.dump(
                    record,
                    temporary_file,
                    indent=2,
                    ensure_ascii=False,
                    allow_nan=False,
                )

                temporary_file.flush()

                os.fsync(temporary_file.fileno())

            # Publish the completed file without
            # overwriting an existing evaluation run.
            os.link(temporary_path, path)

        finally:

            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)

        return path

    def load(self, run_id):

        path = self._get_path(run_id)

        with path.open(
                "r",
                encoding="utf-8",
        ) as file:

            record = json.load(file)

        payload = record["payload"]

        if record["checksum"] != self._checksum(payload):
            raise ValueError(
                f"Evaluation integrity check failed: {run_id}"
            )

        if payload["run_id"] != run_id:
            raise ValueError(
                "Persisted evaluation run ID does not match."
            )

        if (
                payload["repository_schema_version"]
                != self.SCHEMA_VERSION
        ):
            raise ValueError(
                "Unsupported repository schema version."
            )

        if (
                payload["dataset"].get("run_id") != run_id
                or payload["metrics"].get("run_id") != run_id
        ):
            raise ValueError(
                "Persisted dataset or metrics identity mismatch."
            )

        return payload

    def list_runs(self):

        runs = []

        for path in self.output_dir.glob("*.json"):

            payload = self.load(path.stem)

            dataset = payload["dataset"]

            runs.append({
                "run_id": payload["run_id"],
                "persisted_at": payload["persisted_at"],
                "execution_mode": dataset.get(
                    "execution_mode"
                ),
                "total_executions": len(
                    dataset.get("executions", [])
                ),
                "file": str(path),
            })

        return sorted(
            runs,
            key=lambda run: run["persisted_at"],
            reverse=True,
        )
