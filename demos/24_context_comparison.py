
import sys
import json

from pathlib import Path
from time import perf_counter

from openai import OpenAI
from rdflib import Namespace, Literal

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

validate_openai_config()

AW = Namespace("https://example.org/aurora#")

client = OpenAI(
    api_key=OPENAI_API_KEY,
    timeout=60.0
)

service = EnterpriseKnowledgeService()

QUESTION = (
    "Does John Smith have fixed-income exposure "
    "at Aurora Wealth? Explain why."
)

INSTRUCTIONS = """
You are a wealth management knowledge assistant.

Answer accurately using available information.
Do not invent customer records or product details.
If information is insufficient, clearly say so.
Distinguish known facts from assumptions.
Keep the response concise.
"""


def retrieve_asserted_facts(customer_id):

    query = """
    PREFIX aw: <https://example.org/aurora#>

    SELECT DISTINCT
        ?customerName
        ?portfolioId
        ?productName
        ?asset
    WHERE {
        ?customer aw:customerId ?requestedId .
        ?customer aw:customerName ?customerName .
        ?customer aw:ownsPortfolio ?portfolio .

        ?portfolio aw:portfolioId ?portfolioId .
        ?portfolio aw:holdsProduct ?product .

        ?product aw:productName ?productName .
        ?product aw:providesExposureTo ?asset .
    }
    ORDER BY ?portfolioId ?productName ?asset
    """

    rows = service.asserted.query(
        query,
        initBindings={
            "requestedId": Literal(customer_id)
        }
    )

    facts = []

    for row in rows:

        facts.append({
            "customer": str(row.customerName),
            "portfolio": str(row.portfolioId),
            "held_product": str(row.productName),
            "product_provides_exposure_to": (
                str(row.asset).rsplit("#", 1)[-1]
            )
        })

    return facts


def ask_model(label, context=None):

    print(f"\n{'=' * 60}")
    print(label)
    print("=" * 60)

    prompt = QUESTION

    if context is not None:

        context_json = json.dumps(
            context,
            indent=2
        )

        print("\n--- SUPPLIED CONTEXT ---")
        print(context_json)

        prompt = (
            f"Enterprise context:\n{context_json}\n\n"
            f"Question:\n{QUESTION}"
        )

    start = perf_counter()

    response = client.responses.create(
        model=OPENAI_MODEL,
        instructions=INSTRUCTIONS,
        input=prompt,
        max_output_tokens=1500,
        store=False
    )

    elapsed = perf_counter() - start

    result = {
        "experiment": label,
        "answer": response.output_text,
        "status": response.status,
        "latency_seconds": round(elapsed, 3),
        "input_tokens": (
            response.usage.input_tokens
            if response.usage else None
        ),
        "output_tokens": (
            response.usage.output_tokens
            if response.usage else None
        )
    }

    print("\n--- MODEL ANSWER ---")
    print(result["answer"])

    print("\n--- STATISTICS ---")
    print(json.dumps({
        key: value
        for key, value in result.items()
        if key != "answer"
    }, indent=2))

    return result


# Experiment A: No enterprise context
baseline = ask_model(
    "A - LLM WITHOUT ENTERPRISE CONTEXT"
)

# Experiment B: Retrieve original business facts
asserted_facts = retrieve_asserted_facts("C001")

facts_response = ask_model(
    "B - LLM WITH ASSERTED FACTS",
    context=asserted_facts
)

# Experiment C: Retrieve established knowledge
reasoned_knowledge = (
    service.explain_customer_exposure(
        "C001",
        "FixedIncome"
    )
)

knowledge_response = ask_model(
    "C - LLM WITH REASONED KNOWLEDGE",
    context=reasoned_knowledge
)

# Save results for comparison
output_dir = BASE_DIR / "output"
output_dir.mkdir(exist_ok=True)

output_file = output_dir / "llm_context_comparison.json"

output_file.write_text(
    json.dumps([
        baseline,
        facts_response,
        knowledge_response
    ], indent=2),
    encoding="utf-8"
)

print("\nResults saved to:", output_file)
