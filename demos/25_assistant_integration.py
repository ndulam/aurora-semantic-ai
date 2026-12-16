import sys
import json

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(BASE_DIR))

from services.enterprise_knowledge_service import (
    EnterpriseKnowledgeService
)

from services.openai_agent import OpenAIAgent

from services.assistant_adapter import (
    create_agent_runner
)


def main():

    knowledge_service = EnterpriseKnowledgeService()

    agent = OpenAIAgent(
        knowledge_service
    )

    runner = create_agent_runner(agent)

    question = (
        "Why does John Smith have "
        "fixed-income exposure?"
    )

    result = runner(
        question,
        history=[]
    )

    print("\nQUESTION")
    print(question)

    print("\nSTATUS")
    print(result["status"])

    print("\nANSWER")
    print(result["answer"])

    print("\nMETRICS")
    print(json.dumps(
        result["metrics"],
        indent=4
    ))

    print("\nTOOL EXECUTION")

    for index, call in enumerate(
            result["tool_trace"], start=1
    ):

        print(f"\nTool call {index}")

        print(json.dumps(
            call,
            indent=4,
            ensure_ascii=False
        ))


if __name__ == "__main__":
    main()