
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(BASE_DIR))

from services.enterprise_knowledge_service import (
    EnterpriseKnowledgeService
)

from services.openai_agent import OpenAIAgent

service = EnterpriseKnowledgeService()

agent = OpenAIAgent(service)

print("=" * 60)
print("AURORA WEALTH - ENTERPRISE AI ASSISTANT")
print("=" * 60)

print("Type 'exit' to quit.")
print("Each question is processed independently.")

while True:

    question = input("\nYou: ").strip()

    if question.lower() in {"exit", "quit"}:
        break

    if not question:
        continue

    result = agent.ask(question)

    print("\nAssistant:")
    print(result["answer"])

    print("\n--- EXECUTION TRACE ---")

    for step in result["tool_trace"]:

        print(
            f"{step['tool']} "
            f"{step['arguments']}"
        )

    statistics = result["statistics"]

    print("\n--- STATISTICS ---")

    print("Status:", result["status"])
    print("API calls:", statistics["api_calls"])
    print("Tool calls:", statistics["tool_calls"])
    print("Total tokens:", statistics["total_tokens"])
    print(
        "Elapsed:",
        statistics["elapsed_seconds"],
        "seconds"
    )

print("\nGoodbye!")
