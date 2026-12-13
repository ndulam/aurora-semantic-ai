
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
    timeout=60.0,
    max_retries=2
)

print("--- OPENAI CONNECTION TEST ---")
print("Requested model:", OPENAI_MODEL)

start = perf_counter()

response = client.responses.create(
    model=OPENAI_MODEL,
    instructions=(
        "You are a technical educator. "
        "Explain concepts in simple language."
    ),
    input=(
        "Explain the difference between an ontology "
        "and a knowledge graph using a wealth "
        "management example in three sentences."
    ),
    max_output_tokens=1000,
    store=False
)

elapsed = perf_counter() - start

print("\n--- MODEL RESPONSE ---")
print(response.output_text)

print("\n--- EXECUTION STATISTICS ---")
print("Response ID:", response.id)
print("Actual model:", response.model)
print("Status:", response.status)
print("Execution time:", round(elapsed, 3), "seconds")

if response.usage:
    print("Input tokens:", response.usage.input_tokens)
    print("Output tokens:", response.usage.output_tokens)
    print("Total tokens:", response.usage.total_tokens)
