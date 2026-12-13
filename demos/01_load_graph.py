
from pathlib import Path
from rdflib import Graph

# Locate the project directory
BASE_DIR = Path(__file__).resolve().parents[1]

# Locate the ontology file
ONTOLOGY_FILE = BASE_DIR / "ontology" / "aurora-ontology.ttl"

# Create an empty RDF graph
graph = Graph()

# Parse the Turtle file
graph.parse(ONTOLOGY_FILE, format="turtle")

print("Ontology loaded successfully")
print("Total RDF triples:", len(graph))

print("\nSample RDF triples:")

for subject, predicate, obj in list(graph)[:5]:
    print("Subject:  ", subject)
    print("Predicate:", predicate)
    print("Object:   ", obj)
    print("-" * 50)
