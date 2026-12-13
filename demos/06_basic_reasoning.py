
from pathlib import Path
from time import perf_counter

from rdflib import Graph, Namespace, RDF
from owlrl import DeductiveClosure, OWLRL_Semantics

BASE_DIR = Path(__file__).resolve().parents[1]

AW = Namespace("https://example.org/aurora#")

# Step 1: Load the original graph
asserted_graph = Graph()
asserted_graph.parse(
    BASE_DIR / "ontology" / "aurora-ontology.ttl",
    format="turtle"
)

# Step 2: Create a separate graph for reasoning
reasoned_graph = Graph()

for prefix, namespace in asserted_graph.namespaces():
    reasoned_graph.bind(prefix, namespace)

for triple in asserted_graph:
    reasoned_graph.add(triple)

# Step 3: Inspect the graph before reasoning
print("--- BEFORE REASONING ---")
print("Total triples:", len(reasoned_graph))

print(
    "Is the US Equity Fund a FinancialProduct?",
    (AW.AuroraUSEquityFund, RDF.type,
     AW.FinancialProduct) in reasoned_graph
)

# Step 4: Execute OWL-RL reasoning
start = perf_counter()

DeductiveClosure(OWLRL_Semantics).expand(reasoned_graph)

elapsed = perf_counter() - start

# Step 5: Inspect the expanded graph
print("\n--- AFTER REASONING ---")
print("Total triples:", len(reasoned_graph))

print(
    "New triples:",
    len(reasoned_graph) - len(asserted_graph)
)

print("Reasoning time:", round(elapsed, 4), "seconds")

print(
    "Is the US Equity Fund a FinancialProduct?",
    (AW.AuroraUSEquityFund, RDF.type,
     AW.FinancialProduct) in reasoned_graph
)

print(
    "Is the US Equity Fund a MutualFund?",
    (AW.AuroraUSEquityFund, RDF.type,
     AW.MutualFund) in reasoned_graph
)

print("\nOriginal graph remains:", len(asserted_graph))


from collections import Counter

# Identify only the newly inferred triples
inferred_triples = set(reasoned_graph) - set(asserted_graph)

# Group inferred triples by predicate
predicate_counts = Counter(
    predicate
    for subject, predicate, obj in inferred_triples
)

print("\n--- INFERRED TRIPLES BY PREDICATE ---")

for predicate, count in predicate_counts.most_common():
    print(
        reasoned_graph.namespace_manager.normalizeUri(predicate),
        ":", count
    )

print("\nTotal:", sum(predicate_counts.values()))



business_predicates = {
    AW.portfolioHasExposureTo,
    AW.customerHasExposureTo
}

business_inferences = {
    (s, p, o)
    for s, p, o in inferred_triples
    if p in business_predicates
}

print("\n--- BUSINESS EXPOSURE INFERENCES ---")

for s, p, o in sorted(business_inferences):
    print(
        reasoned_graph.namespace_manager.normalizeUri(s),
        reasoned_graph.namespace_manager.normalizeUri(p),
        reasoned_graph.namespace_manager.normalizeUri(o)
    )

print("\nTotal business exposure inferences:",
      len(business_inferences))



from rdflib import OWL, RDFS

predicates_to_inspect = [
    OWL.sameAs,
    RDF.type,
    RDFS.subClassOf,
    OWL.topObjectProperty,
    OWL.equivalentClass
]

for predicate in predicates_to_inspect:

    print(
        "\n---",
        reasoned_graph.namespace_manager.normalizeUri(predicate),
        "---"
    )

    matches = sorted(
        (s, p, o)
        for s, p, o in inferred_triples
        if p == predicate
    )

    # Display five examples from each category
    for triple in matches[:5]:
        print(" ".join(
            reasoned_graph.namespace_manager.normalizeUri(term)
            for term in triple
        ))

# Verify whether equality triples are reflexive
same_as_triples = [
    (s, p, o)
    for s, p, o in inferred_triples
    if p == OWL.sameAs
]

reflexive = sum(
    1 for s, p, o in same_as_triples
    if s == o
)

print("\n--- EQUALITY ANALYSIS ---")
print("Total sameAs triples:", len(same_as_triples))
print("Reflexive equality:", reflexive)
print("Non-reflexive equality:",
      len(same_as_triples) - reflexive)
