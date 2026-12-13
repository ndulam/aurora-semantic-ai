
from pathlib import Path

from rdflib import Graph, Namespace, RDF
from pyshacl import validate

BASE_DIR = Path(__file__).resolve().parents[1]

SH = Namespace("http://www.w3.org/ns/shacl#")


def run_validation(data_graph, title):

    shapes_graph = Graph()

    shapes_graph.parse(
        BASE_DIR / "validation" / "aurora-shapes.ttl"
    )

    conforms, report_graph, report_text = validate(
        data_graph=data_graph,
        shacl_graph=shapes_graph,
        inference="none"
    )

    results = list(
        report_graph.subjects(
            RDF.type,
            SH.ValidationResult
        )
    )

    print(f"\n--- {title} ---")
    print("Conforms:", conforms)
    print("Validation results:", len(results))
    print(report_text)


# Experiment A: Original business data
data_graph = Graph()

data_graph.parse(
    BASE_DIR / "ontology" / "aurora-ontology.ttl"
)

run_validation(
    data_graph,
    "ORIGINAL DATA"
)

# Experiment B: Introduce invalid data
data_graph.parse(
    BASE_DIR / "data" / "invalid_portfolio.ttl"
)

run_validation(
    data_graph,
    "DATA WITH INVALID PORTFOLIO"
)
