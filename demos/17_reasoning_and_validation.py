
from pathlib import Path

from rdflib import Graph
from owlrl import DeductiveClosure, OWLRL_Semantics
from pyshacl import validate

BASE_DIR = Path(__file__).resolve().parents[1]

asserted = Graph()

asserted.parse(
    BASE_DIR / "ontology" / "aurora-ontology.ttl"
)

shapes = Graph()

shapes.parse(
    BASE_DIR / "validation" / "inferred-shapes.ttl"
)


def validate_graph(graph, title):

    conforms, report_graph, report_text = validate(
        data_graph=graph,
        shacl_graph=shapes,
        inference="none"
    )

    print(f"\n--- {title} ---")
    print("Conforms:", conforms)
    print(report_text)


# Validate before reasoning
validate_graph(
    asserted,
    "BEFORE REASONING"
)

# Create a separate graph
reasoned = Graph()

for triple in asserted:
    reasoned.add(triple)

# Execute reasoning
DeductiveClosure(
    OWLRL_Semantics
).expand(reasoned)

# Validate after reasoning
validate_graph(
    reasoned,
    "AFTER REASONING"
)
