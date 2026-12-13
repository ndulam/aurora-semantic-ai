
from pathlib import Path

from services.reasoning_service import ReasoningService
from services.validation_service import ValidationService

BASE_DIR = Path(__file__).resolve().parents[1]


class SemanticPipeline:

    def __init__(self, files=None):

        self.reasoner = ReasoningService(files=files)

        self.input_validator = ValidationService(
            BASE_DIR / "validation" / "aurora-shapes.ttl"
        )

        self.inferred_validator = ValidationService(
            BASE_DIR / "validation" / "inferred-shapes.ttl"
        )

        self.approved_graph = None

    def run(self):

        self.approved_graph = None

        # Stage 1: Validate asserted data
        asserted = self.reasoner.get_graph(
            inferred=False
        )

        input_result = (
            self.input_validator.validate_graph(asserted)
        )

        if not input_result["conforms"]:
            return {
                "status": "REJECTED",
                "stage": "INPUT_VALIDATION",
                "validation": input_result
            }

        # Stage 2: Execute reasoning
        expanded = self.reasoner.run_reasoning()

        # Stage 3: Validate inferred knowledge
        inferred_result = (
            self.inferred_validator.validate_graph(expanded)
        )

        if not inferred_result["conforms"]:
            return {
                "status": "REJECTED",
                "stage": "INFERRED_VALIDATION",
                "validation": inferred_result
            }

        # Publish the approved graph
        self.approved_graph = expanded

        return {
            "status": "ACCEPTED",
            "input_validation": input_result,
            "reasoning": self.reasoner.get_statistics(),
            "inferred_validation": inferred_result
        }

    def get_approved_graph(self):

        if self.approved_graph is None:
            raise RuntimeError(
                "No validated graph is available."
            )

        return self.approved_graph
