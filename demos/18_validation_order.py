
from pathlib import Path

from rdflib import Graph, Namespace
from owlrl import DeductiveClosure, OWLRL_Semantics
from pyshacl import validate

BASE_DIR = Path(__file__).resolve().parents[1]

AW = Namespace("https://example.org/aurora#")

data = Graph()

data.parse(
    BASE_DIR / "ontology" / "aurora-ontology.ttl"
)

# Add a product reference without its type
data.add((
    AW.PF101,
    AW.holdsProduct,
    AW.UnknownProduct
))

# Isolate the relationship class constraint
shapes = Graph()

shapes.parse(
    data="""
        @prefix aw: <https://example.org/aurora#> .
        @prefix sh: <http://www.w3.org/ns/shacl#> .

        aw:ProductReferenceShape
            a sh:NodeShape ;
            sh:targetNode aw:PF101 ;

            sh:property [
                sh:path aw:holdsProduct ;
                sh:class aw:FinancialProduct ;
                sh:message "Holding must be a FinancialProduct."
            ] .
    """,
    format="turtle"
)


def check(graph, title):

    conforms, _, report_text = validate(
        data_graph=graph,
        shacl_graph=shapes,
        inference="none"
    )

    print(f"\n--- {title} ---")
    print("Conforms:", conforms)
    print(report_text)


check(data, "BEFORE REASONING")

expanded = Graph()

for triple in data:
    expanded.add(triple)

DeductiveClosure(
    OWLRL_Semantics
).expand(expanded)

check(expanded, "AFTER REASONING")
