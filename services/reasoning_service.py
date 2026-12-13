
from pathlib import Path
from time import perf_counter

from rdflib import Graph
from owlrl import DeductiveClosure, OWLRL_Semantics

BASE_DIR = Path(__file__).resolve().parents[1]


class ReasoningService:

    def __init__(self, files=None):

        self.asserted_graph = Graph()
        self.reasoned_graph = None
        self.reasoning_time = None

        if files is None:
            files = [
                BASE_DIR / "ontology" / "aurora-ontology.ttl"
            ]

        for file in files:
            self.asserted_graph.parse(
                file,
                format="turtle"
            )

    def run_reasoning(self):

        # Rebuild the expanded graph from asserted facts
        self.reasoned_graph = Graph()

        for prefix, namespace in \
                self.asserted_graph.namespaces():

            self.reasoned_graph.bind(prefix, namespace)

        for triple in self.asserted_graph:
            self.reasoned_graph.add(triple)

        start = perf_counter()

        DeductiveClosure(
            OWLRL_Semantics
        ).expand(self.reasoned_graph)

        self.reasoning_time = perf_counter() - start

        return self.reasoned_graph

    def get_graph(self, inferred=True):

        if not inferred:
            return self.asserted_graph

        if self.reasoned_graph is None:
            self.run_reasoning()

        return self.reasoned_graph

    def get_inferred_triples(self):

        expanded = self.get_graph(inferred=True)

        return set(expanded) - set(self.asserted_graph)

    def add_data(self, file):

        self.asserted_graph.parse(
            file,
            format="turtle"
        )

        # Invalidate previous reasoning results
        self.reasoned_graph = None
        self.reasoning_time = None

    def get_statistics(self):

        expanded = self.get_graph(inferred=True)

        return {
            "asserted_triples": len(self.asserted_graph),
            "expanded_triples": len(expanded),
            "inferred_triples": len(
                self.get_inferred_triples()
            ),
            "reasoning_seconds": round(
                self.reasoning_time, 4
            )
        }
