
from pathlib import Path

from rdflib import Graph, Namespace
from rdflib.compare import isomorphic
from owlrl import DeductiveClosure, OWLRL_Semantics

BASE_DIR = Path(__file__).resolve().parents[1]

AW = Namespace("https://example.org/aurora#")

original = Graph()

original.parse(
    BASE_DIR / "ontology" / "aurora-ontology.ttl"
)

modular = Graph()

modular.parse(
    BASE_DIR / "ontology" / "aurora-schema.ttl"
)

modular.parse(
    BASE_DIR / "data" / "aurora-instances.ttl"
)

print("--- BEFORE REASONING ---")
print("Original triples:", len(original))
print("Modular triples:", len(modular))
print("Equivalent:", isomorphic(original, modular))

DeductiveClosure(OWLRL_Semantics).expand(original)
DeductiveClosure(OWLRL_Semantics).expand(modular)

print("\n--- AFTER REASONING ---")
print("Original expanded triples:", len(original))
print("Modular expanded triples:", len(modular))
print("Equivalent:", isomorphic(original, modular))

print("\n--- CUSTOMER EXPOSURES ---")

for customer, asset in sorted(
        modular.subject_objects(AW.customerHasExposureTo)
):
    print(
        modular.namespace_manager.normalizeUri(customer),
        "->",
        modular.namespace_manager.normalizeUri(asset)
    )

assert isomorphic(original, modular)
