
import json

from services.enterprise_knowledge_service import (
    EnterpriseKnowledgeService
)

from services.knowledge_tools import KnowledgeTools

service = EnterpriseKnowledgeService()

tools = KnowledgeTools(service)

# Simulate a tool request from an AI model
tool_request = {
    "name": "explain_customer_exposure",
    "arguments": {
        "customer_id": "C001",
        "asset_class": "FixedIncome"
    }
}

print("--- TOOL REQUEST ---")
print(json.dumps(tool_request, indent=2))

response = tools.execute(
    tool_request["name"],
    tool_request["arguments"]
)

print("\n--- TOOL RESPONSE ---")
print(json.dumps(response, indent=2))

print("\n--- UNKNOWN TOOL TEST ---")

print(
    tools.execute(
        "delete_customer",
        {"customer_id": "C001"}
    )
)
