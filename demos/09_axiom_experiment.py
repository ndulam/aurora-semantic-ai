
from pathlib import Path
from rdflib import Graph, Namespace, OWL
from owlrl import DeductiveClosure, OWLRL_Semantics

BASE_DIR = Path(__file__).resolve().parents[1]
AW = Namespace("https://example.org/aurora#")


def load_graph():
    graph = Graph()
    graph.parse(
        BASE_DIR / "ontology" / "aurora-ontology.ttl"
    )
    return graph


def run_experiment(graph, title):

    DeductiveClosure(OWLRL_Semantics).expand(graph)

    portfolio_exposures = list(
        graph.subject_objects(AW.portfolioHasExposureTo)
    )

    customer_exposures = list(
        graph.subject_objects(AW.customerHasExposureTo)
    )

    print(f"\n--- {title} ---")
    print("Portfolio exposures:", len(portfolio_exposures))
    print("Customer exposures:", len(customer_exposures))


# Experiment A: Original ontology
graph_a = load_graph()

run_experiment(
    graph_a,
    "Both property-chain axioms enabled"
)

# Experiment B: Remove the customer exposure axiom
graph_b = load_graph()

graph_b.remove((
    AW.customerHasExposureTo,
    OWL.propertyChainAxiom,
    None
))

run_experiment(
    graph_b,
    "Customer exposure axiom removed"
)

# Experiment C: Remove the portfolio exposure axiom
graph_c = load_graph()

graph_c.remove((
    AW.portfolioHasExposureTo,
    OWL.propertyChainAxiom,
    None
))

run_experiment(
    graph_c,
    "Portfolio exposure axiom removed"
)
