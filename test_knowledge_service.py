
import json
from services.knowledge_service import KnowledgeService

service = KnowledgeService()

print("\n--- Customers ---")
print(json.dumps(service.get_customers(), indent=2))

print("\n--- John's holdings ---")
print(
    json.dumps(
        service.get_customer_holdings("C001"),
        indent=2
    )
)

print("\n--- John's exposure evidence ---")
print(
    json.dumps(
        service.get_exposure_evidence("C001"),
        indent=2
    )
)
