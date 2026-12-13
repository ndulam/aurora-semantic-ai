
from pathlib import Path
from rdflib import Graph, Namespace, RDF
from owlrl import DeductiveClosure, OWLRL_Semantics

BASE_DIR = Path(__file__).resolve().parents[1]
AW = Namespace("https://example.org/aurora#")

graph = Graph()
graph.parse(
    BASE_DIR / "ontology" / "aurora-ontology.ttl"
)

# Add only the relationship, not the types
graph.add((
    AW.MichaelBrown,
    AW.ownsPortfolio,
    AW.PF103
))

customer_type = (
    AW.MichaelBrown,
    RDF.type,
    AW.Customer
)

portfolio_type = (
    AW.PF103,
    RDF.type,
    AW.Portfolio
)

print("--- BEFORE REASONING ---")
print("Customer type present:", customer_type in graph)
print("Portfolio type present:", portfolio_type in graph)

DeductiveClosure(OWLRL_Semantics).expand(graph)

print("\n--- AFTER REASONING ---")
print("Customer type present:", customer_type in graph)
print("Portfolio type present:", portfolio_type in graph)
