
from pathlib import Path

from services.enterprise_knowledge_service import (
    EnterpriseKnowledgeService
)

BASE_DIR = Path(__file__).resolve().parent

service = EnterpriseKnowledgeService()

context = service.get_exposure_context_graph(
    "C001",
    "FixedIncome"
)

print("--- CONTEXT GRAPH ---")
print("Full reasoned graph:", len(service.reasoned))
print("Context graph:", len(context))

print(context.serialize(format="turtle"))

output_dir = BASE_DIR / "output"
output_dir.mkdir(exist_ok=True)

context.serialize(
    destination=output_dir / "fixed_income_context.ttl",
    format="turtle"
)
