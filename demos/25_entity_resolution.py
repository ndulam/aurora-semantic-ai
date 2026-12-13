
import sys
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(BASE_DIR))

from services.enterprise_knowledge_service import (
    EnterpriseKnowledgeService
)

from services.entity_resolution_service import (
    EntityResolutionService
)

knowledge_service = EnterpriseKnowledgeService()

resolver = EntityResolutionService(knowledge_service)

queries = [
    "John Smith",
    "John",
    "C001",
    "Sarah",
    "sarah johnson",
    "C002",
    "Michael Brown"
]

for query in queries:

    print(f"\n--- RESOLVE: {query} ---")

    result = resolver.resolve_customer(query)

    print(json.dumps(result, indent=2))
