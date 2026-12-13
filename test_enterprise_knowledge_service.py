
import json

from services.enterprise_knowledge_service import (
    EnterpriseKnowledgeService
)

service = EnterpriseKnowledgeService()


def display(title, result):

    print(f"\n--- {title} ---")
    print(json.dumps(result, indent=2))


display(
    "CUSTOMER PROFILE",
    service.get_customer_profile("C001")
)

display(
    "CUSTOMER HOLDINGS",
    service.get_customer_holdings("C001")
)

display(
    "CUSTOMER EXPOSURES",
    service.get_customer_exposures("C001")
)

display(
    "SARAH'S EXPOSURES",
    service.get_customer_exposures("C002")
)

display(
    "VALIDATION STATUS",
    service.get_validation_status()
)
