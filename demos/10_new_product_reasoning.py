
from pathlib import Path
from rdflib import Graph, Namespace
from owlrl import DeductiveClosure, OWLRL_Semantics

BASE_DIR = Path(__file__).resolve().parents[1]
AW = Namespace("https://example.org/aurora#")

# Load the existing ontology and facts
baseline = Graph()
baseline.parse(
    BASE_DIR / "ontology" / "aurora-ontology.ttl"
)

# Recreate the state before P999 was introduced
product = AW.AuroraRetirementIncomeCapsule

baseline.remove((product, None, None))
baseline.remove((None, None, product))


def reason_and_query(source_graph, title):

    # Always reason over a fresh copy
    expanded = Graph()

    for triple in source_graph:
        expanded.add(triple)

    DeductiveClosure(OWLRL_Semantics).expand(expanded)

    query = """
    PREFIX aw: <https://example.org/aurora#>

    SELECT DISTINCT ?name ?asset
    WHERE {
        ?customer aw:customerName ?name .
        ?customer aw:customerHasExposureTo ?asset .
    }
    ORDER BY ?name ?asset
    """

    print(f"\n--- {title} ---")

    for row in expanded.query(query):
        asset = str(row.asset).split("#")[-1]
        print(row.name, "-->", asset)


# Before introducing the product
reason_and_query(
    baseline,
    "BEFORE NEW PRODUCT"
)

# Introduce new business facts
baseline.parse(
    BASE_DIR / "data" / "01_new_product.ttl",
    format="turtle"
)

# After introducing the product
reason_and_query(
    baseline,
    "AFTER NEW PRODUCT"
)
