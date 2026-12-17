from pathlib import Path
from time import perf_counter

from services.semantic_pipeline import (
    SemanticPipeline
)

from services.enterprise_knowledge_service import (
    EnterpriseKnowledgeService
)

from services.knowledge_diff_service import (
    KnowledgeDiffService
)


BASE_DIR = Path(__file__).resolve().parents[1]


class KnowledgeEvolutionService:

    def __init__(self, baseline_files=None):

        if baseline_files is None:

            baseline_files = [
                BASE_DIR
                / "ontology"
                / "aurora-schema.ttl",

                BASE_DIR
                / "data"
                / "aurora-instances.ttl",
                ]

        self.baseline_files = tuple(
            Path(file).resolve()
            for file in baseline_files
        )

        self.baseline_service = (
            EnterpriseKnowledgeService(
                files=self.baseline_files
            )
        )

    def evaluate(
            self,
            change_files,
            before_service=None,
    ):

        start = perf_counter()

        if before_service is None:

            before_service = (
                self.baseline_service
            )

        candidate_files = list(
            dict.fromkeys([
                *self.baseline_files,
                *[
                    Path(file).resolve()
                    for file in change_files
                ],
            ])
        )

        result = {
            "status": "PENDING",
            "candidate_files": [
                str(file)
                for file in candidate_files
            ],
            "pipeline_result": None,
            "changes": None,
            "candidate_service": None,
            "elapsed_seconds": None,
        }

        try:

            pipeline = SemanticPipeline(
                files=candidate_files
            )

            pipeline_result = pipeline.run()

            result["pipeline_result"] = (
                pipeline_result
            )

            if (
                    pipeline_result["status"]
                    != "ACCEPTED"
            ):

                result["status"] = "REJECTED"

                return result

            candidate_service = (
                EnterpriseKnowledgeService(
                    files=candidate_files
                )
            )

            changes = (
                KnowledgeDiffService.compare(
                    before_service,
                    candidate_service
                )
            )

            result["status"] = "ACCEPTED"

            result["changes"] = changes

            result["candidate_service"] = (
                candidate_service
            )

            return result

        except Exception as error:

            result["status"] = "ERROR"

            result["error_type"] = (
                type(error).__name__
            )

            return result

        finally:

            result["elapsed_seconds"] = round(
                perf_counter() - start,
                4
            )