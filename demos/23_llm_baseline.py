
import sys
from pathlib import Path
from time import perf_counter

from openai import OpenAI

BASE_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(BASE_DIR))

from config import (
    OPENAI_API_KEY,
    OPENAI_MODEL,
    validate_openai_config
)

validate_openai_config()

client = OpenAI(
    api_key=OPENAI_API_KEY,
    timeout=60.0
)

questions = [
    "What is the Aurora Retirement Income Capsule?",
    "What financial products does John Smith hold "
    "at Aurora Wealth?",
    "Does John Smith have fixed-income exposure "
    "at Aurora Wealth? Explain why.",
    "Does Sarah Johnson have equity exposure "
    "at Aurora Wealth?"
]

INSTRUCTIONS = """
You are a wealth management knowledge assistant.

Answer accurately using available information.
Do not invent customer records or product details.
If information is insufficient, clearly say so.
Distinguish known facts from assumptions.
Keep the response concise.
"""

for index, question in enumerate(questions, start=1):

    print(f"\n--- QUESTION {index} ---")
    print(question)

    start = perf_counter()

    response = client.responses.create(
        model=OPENAI_MODEL,
        instructions=INSTRUCTIONS,
        input=question,
        max_output_tokens=1500,
        store=False
    )

    elapsed = perf_counter() - start

    print("\nANSWER:")
    print(response.output_text)

    print("\nSTATISTICS:")
    print("Status:", response.status)
    print("Latency:", round(elapsed, 3), "seconds")

    if response.usage:
        print(
            "Total tokens:",
            response.usage.total_tokens
        )
