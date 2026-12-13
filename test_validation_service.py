
import json
from pathlib import Path

from rdflib import Graph
from services.validation_service import ValidationService

BASE_DIR = Path(__file__).resolve().parent

graph = Graph()

graph.parse(
    BASE_DIR / "ontology" / "aurora-ontology.ttl"
)

validator = ValidationService()

print("--- ORIGINAL DATA ---")

result = validator.validate_graph(graph)

print(json.dumps(result, indent=2))

# Add invalid business data
graph.parse(
    BASE_DIR / "data" / "invalid_portfolio.ttl"
)

print("\n--- INVALID DATA ---")

result = validator.validate_graph(graph)

print(json.dumps(result, indent=2))

validator.save_report(
    BASE_DIR / "validation" / "validation-report.ttl"
)
