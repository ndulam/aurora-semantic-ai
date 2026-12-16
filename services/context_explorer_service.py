
import json
from pathlib import Path

from rdflib import Graph, Namespace, RDF

from services.enterprise_knowledge_service import (
    EnterpriseKnowledgeService,
)


BASE_DIR = Path(__file__).resolve().parents[1]
AW = Namespace("https://example.org/aurora#")


class ContextExplorerService:

    def __init__(self, knowledge_service=None):

        self.service = (
            knowledge_service
            if knowledge_service is not None
            else EnterpriseKnowledgeService()
        )

        self.asserted = self.service.asserted
        self.reasoned = self.service.reasoned

    @staticmethod
    def local_name(value):

        return (
            str(value)
            .rsplit("#", 1)[-1]
            .rsplit("/", 1)[-1]
        )

    def get_customers(self):

        customers = []

        for customer in set(
                self.reasoned.subjects(RDF.type, AW.Customer)
        ):

            customer_id = self.reasoned.value(
                customer, AW.customerId
            )

            customer_name = self.reasoned.value(
                customer, AW.customerName
            )

            if customer_id is not None:

                customers.append({
                    "customer_id": str(customer_id),
                    "customer_name": str(customer_name),
                    "customer_uri": str(customer),
                })

        return sorted(
            customers,
            key=lambda item: item["customer_id"],
        )

    def get_asset_classes(self):

        return sorted({
            self.local_name(asset)
            for asset in self.reasoned.subjects(
                RDF.type, AW.AssetClass
            )
        })

    def get_entity_label(self, entity):

        for predicate in (
                AW.customerName,
                AW.productName,
                AW.portfolioId,
        ):

            value = self.reasoned.value(
                entity, predicate
            )

            if value is not None:
                return str(value)

        return self.local_name(entity)

    def get_entity_category(self, entity):

        categories = [
            (AW.Customer, "Customer"),
            (AW.Portfolio, "Portfolio"),
            (AW.FinancialProduct, "Financial Product"),
            (AW.AssetClass, "Asset Class"),
        ]

        for entity_type, category in categories:

            if (
                    entity, RDF.type, entity_type
            ) in self.reasoned:

                return category

        return "Other"

    def describe_context_graph(self, graph):

        nodes = {}
        edges = []

        triples = sorted(
            graph,
            key=lambda triple: tuple(
                str(value) for value in triple
            ),
        )

        for subject, predicate, obj in triples:

            for entity in (subject, obj):

                nodes[str(entity)] = {
                    "id": str(entity),
                    "label": self.get_entity_label(entity),
                    "category": self.get_entity_category(
                        entity
                    ),
                }

            statement = self.service.describe_statement(
                subject, predicate, obj
            )

            edges.append({
                "source": str(subject),
                "target": str(obj),
                "subject": self.get_entity_label(subject),
                "predicate": self.local_name(predicate),
                "object": self.get_entity_label(obj),
                "knowledge_type": statement[
                    "knowledge_type"
                ],
                "source_files": statement["source_files"],
            })

        return {
            "nodes": list(nodes.values()),
            "edges": edges,
        }

    def calculate_metrics(self, graph):

        full_count = len(self.reasoned)
        context_count = len(graph)

        asserted_count = sum(
            1 for triple in graph
            if triple in self.asserted
        )

        inferred_count = sum(
            1 for triple in graph
            if triple not in self.asserted
            and triple in self.reasoned
        )

        reduction = (
            (1 - context_count / full_count) * 100
            if full_count
            else 0
        )

        return {
            "full_graph_triples": full_count,
            "context_triples": context_count,
            "asserted_triples": asserted_count,
            "inferred_triples": inferred_count,
            "reduction_percentage": round(reduction, 2),
        }

    def get_axiom_sources(self, explanation):

        axioms = []

        for axiom in explanation["supporting_axioms"]:

            axioms.append({
                **axiom,
                "source_files": sorted([
                    str(
                        Path(source).relative_to(BASE_DIR)
                        if Path(source).is_relative_to(
                            BASE_DIR
                        )
                        else Path(source)
                    )
                    for source, graph
                    in self.service.source_graphs.items()
                    if self._contains_axiom(graph, axiom)
                ]),
            })

        return axioms

    @staticmethod
    def _contains_axiom(graph, axiom):

        from rdflib import OWL
        from rdflib.collection import Collection

        target = AW[axiom["conclusion"]]

        premises = [
            AW[premise]
            for premise in axiom["premises"]
        ]

        for head in graph.objects(
                target, OWL.propertyChainAxiom
        ):

            if list(Collection(graph, head)) == premises:
                return True

        return False

    def build_exposure_context(
            self, customer_id, asset_class
    ):

        explanation = (
            self.service.explain_customer_exposure(
                customer_id,
                asset_class,
            )
        )

        graph = self.service.get_exposure_context_graph(
            customer_id,
            asset_class,
        )

        axioms = self.get_axiom_sources(explanation)

        payload = {
            "context_type": "exposure_explanation",

            "task": (
                f"Explain whether "
                f"{explanation['customer_name']} "
                f"has {asset_class} exposure."
            ),

            "customer": {
                "customer_id": customer_id,
                "customer_name": explanation[
                    "customer_name"
                ],
            },

            "asset_class": asset_class,

            "established": explanation["established"],

            "knowledge_type": explanation[
                "knowledge_type"
            ],

            "conclusion": explanation["conclusion"],

            "explanation": explanation["explanation"],

            "evidence_paths": explanation[
                "evidence_paths"
            ],

            "supporting_axioms": axioms,

            "validation_status": (
                self.service.pipeline_result["status"]
            ),

            "limitations": [
                "Exposure is qualitative.",
                "Exposure percentages are not available.",
                "Missing knowledge does not prove absence.",
                "Knowledge represents the loaded snapshot.",
                "Validation does not establish suitability.",
            ],
        }

        return self._assemble_result(
            graph=graph,
            payload=payload,
            explanations=[explanation],
        )

    def build_customer_context(self, customer_id):

        payload = self.service.get_customer_context(
            customer_id
        )

        customer = self.service.get_customer_uri(
            customer_id
        )

        graph = Graph()
        graph.bind("aw", AW)

        for portfolio in self.reasoned.objects(
                customer, AW.ownsPortfolio
        ):

            graph.add((
                customer,
                AW.ownsPortfolio,
                portfolio,
            ))

            for product in self.reasoned.objects(
                    portfolio, AW.holdsProduct
            ):

                graph.add((
                    portfolio,
                    AW.holdsProduct,
                    product,
                ))

                for asset in self.reasoned.objects(
                        product, AW.providesExposureTo
                ):

                    graph.add((
                        product,
                        AW.providesExposureTo,
                        asset,
                    ))

        explanations = payload["explanations"]

        for explanation in explanations:

            exposure_graph = (
                self.service.get_exposure_context_graph(
                    customer_id,
                    explanation["asset_class"],
                )
            )

            for triple in exposure_graph:
                graph.add(triple)

            explanation["supporting_axioms"] = (
                self.get_axiom_sources(explanation)
            )

        return self._assemble_result(
            graph=graph,
            payload=payload,
            explanations=explanations,
        )

    def _assemble_result(
            self, graph, payload, explanations
    ):

        metrics = self.calculate_metrics(graph)

        metrics["evidence_path_count"] = sum(
            len(explanation["evidence_paths"])
            for explanation in explanations
        )

        payload_json = json.dumps(
            payload,
            indent=2,
            ensure_ascii=False,
        )

        turtle = graph.serialize(format="turtle")

        metrics["payload_characters"] = len(
            payload_json
        )

        metrics["payload_bytes"] = len(
            payload_json.encode("utf-8")
        )

        return {
            "metrics": metrics,
            "graph": self.describe_context_graph(graph),
            "payload": payload,
            "payload_json": payload_json,
            "turtle": turtle,
            "explanations": explanations,
        }
