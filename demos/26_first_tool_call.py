
import sys
import json
from pathlib import Path

from openai import OpenAI

BASE_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(BASE_DIR))

from config import (
    OPENAI_API_KEY,
    OPENAI_MODEL,
    validate_openai_config
)

from services.enterprise_knowledge_service import (
    EnterpriseKnowledgeService
)

from services.knowledge_tools import KnowledgeTools

from services.openai_tool_definitions import (
    build_tool_definitions
)

validate_openai_config()

client = OpenAI(
    api_key=OPENAI_API_KEY,
    timeout=60.0
)

service = EnterpriseKnowledgeService()

dispatcher = KnowledgeTools(service)

tools = build_tool_definitions(service)

question = (
    "Why does customer C001 have fixed-income exposure?"
)

instructions = """
You are Aurora Wealth's knowledge assistant.

Use the available enterprise knowledge tools to
answer customer-specific questions.

Do not invent customer or product information.
"""

response = client.responses.create(
    model=OPENAI_MODEL,
    instructions=instructions,
    input=question,
    tools=tools,
    tool_choice="required",
    parallel_tool_calls=False,
    max_output_tokens=2000,
    store=False
)

print("--- USER QUESTION ---")
print(question)

print("\n--- RESPONSE STATUS ---")
print(response.status)

if response.status != "completed":
    raise RuntimeError("Model response did not complete.")

print("\n--- MODEL OUTPUT ITEMS ---")

for item in response.output:

    print(
        json.dumps(
            item.model_dump(mode="json"),
            indent=2
        )
    )

    if item.type == "function_call":

        print("\n--- FUNCTION CALL ---")
        print("Function:", item.name)
        print("Call ID:", item.call_id)

        arguments = json.loads(item.arguments)

        print("\nArguments:")
        print(json.dumps(arguments, indent=2))

        result = dispatcher.execute(
            item.name,
            arguments
        )

        print("\n--- LOCAL TOOL RESULT ---")
        print(json.dumps(result, indent=2))
