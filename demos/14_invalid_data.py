
from pathlib import Path

from rdflib import Graph
from pyshacl import validate

BASE_DIR = Path(__file__).resolve().parents[1]

data_graph = Graph()

# Load our existing valid data
data_graph.parse(
    BASE_DIR / "ontology" / "aurora-ontology.ttl"
)

# Add invalid business data
data_graph.parse(
    BASE_DIR / "data" / "invalid_portfolio.ttl"
)

shapes_graph = Graph()

shapes_graph.parse(
    BASE_DIR / "validation" / "basic-shapes.ttl"
)

conforms, report_graph, report_text = validate(
    data_graph=data_graph,
    shacl_graph=shapes_graph,
    inference="none"
)

print("Conforms:", conforms)
print(report_text)
