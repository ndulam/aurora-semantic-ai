
import sys
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(BASE_DIR))

from services.enterprise_knowledge_service import (
    EnterpriseKnowledgeService
)

from services.openai_agent import OpenAIAgent

service = EnterpriseKnowledgeService()

agent = OpenAIAgent(service)

question = (
    "Why does John Smith have fixed-income exposure?"
)

result = agent.ask(question)

print("--- USER QUESTION ---")
print(result["question"])

print("\n--- AGENT STATUS ---")
print(result["status"])

print("\n--- TOOL EXECUTION TRACE ---")

for index, step in enumerate(
        result["tool_trace"], start=1
):

    print(f"\nStep {index}")
    print("Round:", step["round"])
    print("Tool:", step["tool"])
    print(
        "Arguments:",
        json.dumps(step["arguments"], indent=2)
    )

    print(
        "Result:",
        json.dumps(step["result"], indent=2)
    )

print("\n--- FINAL ANSWER ---")
print(result["answer"])

print("\n--- STATISTICS ---")
print(
    json.dumps(
        result["statistics"],
        indent=2
    )
)

output_dir = BASE_DIR / "output"

output_dir.mkdir(exist_ok=True)

output_file = output_dir / "agent_execution_trace.json"

output_file.write_text(
    json.dumps(result, indent=2),
    encoding="utf-8"
)

print("\nTrace saved to:", output_file)
