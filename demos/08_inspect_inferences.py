
from pathlib import Path
from rdflib import Graph, Namespace
from owlrl import DeductiveClosure, OWLRL_Semantics

BASE_DIR = Path(__file__).resolve().parents[1]
AW = Namespace("https://example.org/aurora#")

asserted = Graph()
asserted.parse(
    BASE_DIR / "ontology" / "aurora-ontology.ttl"
)

reasoned = Graph()

for triple in asserted:
    reasoned.add(triple)

DeductiveClosure(OWLRL_Semantics).expand(reasoned)

# Identify triples added by reasoning
inferred_triples = set(reasoned) - set(asserted)

business_properties = {
    AW.portfolioHasExposureTo,
    AW.customerHasExposureTo
}


def local_name(uri):
    return str(uri).split("#")[-1]


print("Total asserted triples:", len(asserted))
print("Total expanded triples:", len(reasoned))
print("Total newly added triples:", len(inferred_triples))

print("\n--- INFERRED BUSINESS RELATIONSHIPS ---")

business_inferences = [
    (s, p, o)
    for s, p, o in inferred_triples
    if p in business_properties
]

for s, p, o in sorted(business_inferences):
    print(
        local_name(s),
        "--", local_name(p), "-->",
        local_name(o)
    )

print("\nBusiness exposure inferences:",
      len(business_inferences))
