
import json
from services.knowledge_service import KnowledgeService

print("--- WITHOUT REASONING ---")

service_without = KnowledgeService(
    enable_reasoning=False
)

print(
    json.dumps(
        service_without.get_customer_exposures("C001"),
        indent=2
    )
)

print("\n--- WITH REASONING ---")

service_with = KnowledgeService(
    enable_reasoning=True
)

print(
    json.dumps(
        service_with.get_customer_exposures("C001"),
        indent=2
    )
)

print("\n--- SUPPORTING EVIDENCE ---")

print(
    json.dumps(
        service_with.get_exposure_evidence("C001"),
        indent=2
    )
)

print("\n--- REASONING STATISTICS ---")

print(
    json.dumps(
        service_with.get_reasoning_statistics(),
        indent=2
    )
)
