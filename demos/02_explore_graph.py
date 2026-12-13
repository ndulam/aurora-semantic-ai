
from pathlib import Path
from rdflib import Graph, Namespace, RDF, RDFS, OWL

BASE_DIR = Path(__file__).resolve().parents[1]

graph = Graph()
graph.parse(BASE_DIR / "ontology" / "aurora-ontology.ttl")

AW = Namespace("https://example.org/aurora#")
graph.bind("aw", AW)


def local_name(uri):
    return str(uri).split("#")[-1]


print("\n--- BUSINESS CLASSES ---")

for cls in sorted(graph.subjects(RDF.type, OWL.Class)):
    print(local_name(cls))


print("\n--- OBJECT PROPERTIES ---")

for prop in sorted(graph.subjects(RDF.type, OWL.ObjectProperty)):
    domain = graph.value(prop, RDFS.domain)
    range_ = graph.value(prop, RDFS.range)

    print(
        f"{local_name(prop)}: "
        f"{local_name(domain)} -> {local_name(range_)}"
    )


print("\n--- DATA PROPERTIES ---")

for prop in sorted(graph.subjects(RDF.type, OWL.DatatypeProperty)):
    print(local_name(prop))


print("\n--- CUSTOMERS ---")

for customer in graph.subjects(RDF.type, AW.Customer):
    name = graph.value(customer, AW.customerName)
    customer_id = graph.value(customer, AW.customerId)

    print(customer_id, name)
