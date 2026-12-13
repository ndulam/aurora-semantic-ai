
from pathlib import Path

from rdflib import Graph
from pyshacl import validate

BASE_DIR = Path(__file__).resolve().parents[1]

data_graph = Graph()

data_graph.parse(
    BASE_DIR / "ontology" / "aurora-ontology.ttl"
)

data_graph.parse(
    BASE_DIR / "data" / "invalid_portfolio.ttl"
)

shapes_graph = Graph()

shapes_graph.parse(
    BASE_DIR / "validation" / "aurora-shapes.ttl"
)

conforms, report_graph, report_text = validate(
    data_graph=data_graph,
    shacl_graph=shapes_graph,
    inference="none"
)

QUERY = """
PREFIX sh: <http://www.w3.org/ns/shacl#>

SELECT ?focus ?path ?value ?constraint ?message
WHERE {
    ?result a sh:ValidationResult ;
        sh:focusNode ?focus ;
        sh:sourceConstraintComponent ?constraint .

    OPTIONAL {
        ?result sh:resultPath ?path .
    }

    OPTIONAL {
        ?result sh:value ?value .
    }

    OPTIONAL {
        ?result sh:resultMessage ?message .
    }
}
ORDER BY ?focus ?constraint
"""

print("Conforms:", conforms)

for row in report_graph.query(QUERY):

    print("\nFocus node:", row.focus)
    print("Property path:", row.path)
    print("Invalid value:", row.value)
    print("Constraint:", row.constraint)
    print("Message:", row.message)

# Save the RDF report
report_graph.serialize(
    destination=BASE_DIR / "validation" / "validation-report.ttl",
    format="turtle"
)

print("\nValidation report saved.")
