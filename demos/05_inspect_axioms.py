
from pathlib import Path
from rdflib import Graph, OWL

BASE_DIR = Path(__file__).resolve().parents[1]

graph = Graph()
graph.parse(BASE_DIR / "ontology" / "aurora-ontology.ttl")


def local_name(uri):
    return str(uri).split("#")[-1]


for prop, chain in graph.subject_objects(
        OWL.propertyChainAxiom
):
    relationships = [
        local_name(item)
        for item in graph.items(chain)
    ]

    print("Inferred property:", local_name(prop))
    print("Property chain:", " -> ".join(relationships))
    print()
