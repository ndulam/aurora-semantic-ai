
import json
from pathlib import Path

from services.semantic_pipeline import SemanticPipeline

BASE_DIR = Path(__file__).resolve().parent

ontology_file = (
        BASE_DIR / "ontology" / "aurora-ontology.ttl"
)

invalid_file = (
        BASE_DIR / "data" / "invalid_portfolio.ttl"
)

# Experiment A: Valid data
print("--- VALID BUSINESS DATA ---")

valid_pipeline = SemanticPipeline(
    files=[ontology_file]
)

print(
    json.dumps(
        valid_pipeline.run(),
        indent=2
    )
)

# Experiment B: Invalid data
print("\n--- INVALID BUSINESS DATA ---")

invalid_pipeline = SemanticPipeline(
    files=[ontology_file, invalid_file]
)

print(
    json.dumps(
        invalid_pipeline.run(),
        indent=2
    )
)
