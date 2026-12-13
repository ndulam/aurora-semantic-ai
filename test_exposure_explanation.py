
import json

from services.enterprise_knowledge_service import (
    EnterpriseKnowledgeService
)

service = EnterpriseKnowledgeService()

questions = [
    ("C001", "FixedIncome"),
    ("C001", "Equity"),
    ("C001", "Cash"),
    ("C002", "FixedIncome"),
    ("C002", "Equity")
]

for customer_id, asset_class in questions:

    print(
        f"\n--- {customer_id}: {asset_class} ---"
    )

    explanation = service.explain_customer_exposure(
        customer_id,
        asset_class
    )

    print(json.dumps(explanation, indent=2))
