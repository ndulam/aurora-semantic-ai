
from pathlib import Path

from rdflib import Graph, RDF, OWL
from rdflib.compare import isomorphic

BASE_DIR = Path(__file__).resolve().parents[1]

original = Graph()

original.parse(
    BASE_DIR / "ontology" / "aurora-ontology.ttl",
    format="turtle"
)

schema = Graph()
instances = Graph()

# Preserve namespace bindings
for prefix, namespace in original.namespaces():
    schema.bind(prefix, namespace)
    instances.bind(prefix, namespace)

# Identify explicitly declared business individuals
individuals = set(
    original.subjects(
        RDF.type,
        OWL.NamedIndividual
    )
)

# Separate instance facts from schema statements
for subject, predicate, obj in original:

    if subject in individuals:
        instances.add((subject, predicate, obj))
    else:
        schema.add((subject, predicate, obj))

# Save the separate files
schema.serialize(
    destination=BASE_DIR / "ontology" / "aurora-schema.ttl",
    format="turtle"
)

instances.serialize(
    destination=BASE_DIR / "data" / "aurora-instances.ttl",
    format="turtle"
)

# Reload and verify that no knowledge was lost
reconstructed = Graph()

reconstructed.parse(
    BASE_DIR / "ontology" / "aurora-schema.ttl"
)

reconstructed.parse(
    BASE_DIR / "data" / "aurora-instances.ttl"
)

print("--- ONTOLOGY SEPARATION ---")
print("Original triples:", len(original))
print("Named individuals:", len(individuals))
print("Schema triples:", len(schema))
print("Instance triples:", len(instances))
print("Reconstructed triples:", len(reconstructed))

equivalent = isomorphic(original, reconstructed)

print("Graphs are isomorphic:", equivalent)

assert equivalent, "Knowledge was lost during separation."
