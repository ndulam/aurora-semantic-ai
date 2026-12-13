
from pathlib import Path

from rdflib import Graph
from pyshacl import validate

BASE_DIR = Path(__file__).resolve().parents[1]

# Step 1: Load the data graph
data_graph = Graph()

data_graph.parse(
    BASE_DIR / "ontology" / "aurora-ontology.ttl",
    format="turtle"
)

# Step 2: Load the shapes graph
shapes_graph = Graph()

shapes_graph.parse(
    BASE_DIR / "validation" / "basic-shapes.ttl",
    format="turtle"
)

# Step 3: Execute SHACL validation
conforms, report_graph, report_text = validate(
    data_graph=data_graph,
    shacl_graph=shapes_graph,
    inference="none"
)

# Step 4: Display validation results
print("--- SHACL VALIDATION ---")
print("Data graph triples:", len(data_graph))
print("Shapes graph triples:", len(shapes_graph))
print("Conforms:", conforms)

print("\n--- VALIDATION REPORT ---")
print(report_text)
