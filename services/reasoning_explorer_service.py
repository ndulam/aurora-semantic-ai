
from collections import Counter
from time import perf_counter

from rdflib import Graph, Namespace, RDF, RDFS, OWL
from rdflib import URIRef

from owlrl import DeductiveClosure, OWLRL_Semantics

from services.knowledge_graph_service import (
    KnowledgeGraphService
)


AW = Namespace("https://example.org/aurora#")


class ReasoningExplorerService:

    EXPOSURE_PROPERTIES = (
        AW.portfolioHasExposureTo,
        AW.customerHasExposureTo
    )

    def __init__(self, knowledge_service):

        self.service = knowledge_service
        self.asserted = knowledge_service.asserted
        self.reasoned = knowledge_service.reasoned

        self.graph_service = KnowledgeGraphService(
            knowledge_service
        )

    @staticmethod
    def local_name(value):

        return str(value).rsplit(
            "#", 1
        )[-1].rsplit(
            "/", 1
        )[-1]

    def get_inferred_triples(self):

        return set(self.reasoned) - set(self.asserted)

    def get_statistics(self):

        inferred = self.get_inferred_triples()

        business_exposures = sum(
            predicate in self.EXPOSURE_PROPERTIES
            for _, predicate, _ in inferred
        )

        asserted_count = len(self.asserted)
        reasoned_count = len(self.reasoned)

        return {
            "asserted_triples": asserted_count,
            "reasoned_triples": reasoned_count,
            "inferred_triples": len(inferred),
            "business_exposure_inferences": (
                business_exposures
            ),
            "other_inferences": (
                    len(inferred) - business_exposures
            ),
            "expansion_factor": round(
                reasoned_count / asserted_count,
                2
            ) if asserted_count else 0,
            "reasoning_seconds": (
                self.service.pipeline_result
                .get("reasoning", {})
                .get("reasoning_seconds")
            )
        }

    def get_predicate_distribution(self):

        counts = Counter(
            predicate
            for _, predicate, _
            in self.get_inferred_triples()
        )

        return [
            {
                "predicate": self.local_name(predicate),
                "predicate_uri": str(predicate),
                "count": count
            }
            for predicate, count in sorted(
                counts.items(),
                key=lambda item: (
                    -item[1],
                    str(item[0])
                )
            )
        ]

    def get_customers(self):

        return self.graph_service.get_customers()

    def get_asset_classes(self):

        assets = {
            asset
            for asset in self.reasoned.subjects(
                RDF.type,
                AW.AssetClass
            )
            if isinstance(asset, URIRef)
               and str(asset).startswith(str(AW))
        }

        return sorted(
            self.local_name(asset)
            for asset in assets
        )

    def get_business_exposure_inferences(self):

        rows = []

        for subject, predicate, obj in (
                self.get_inferred_triples()
        ):

            if predicate not in self.EXPOSURE_PROPERTIES:

                continue

            rows.append({
                "subject": self.graph_service.get_label(
                    subject
                ),
                "predicate": self.local_name(predicate),
                "object": self.local_name(obj),
                "knowledge_type": "inferred"
            })

        return sorted(
            rows,
            key=lambda row: (
                row["subject"],
                row["predicate"],
                row["object"]
            )
        )

    def get_exposure_derivation(
            self,
            customer_id,
            asset_class
    ):

        explanation = (
            self.service.explain_customer_exposure(
                customer_id,
                asset_class
            )
        )

        customer = self.service.get_customer_uri(
            customer_id
        )

        asset = AW[asset_class]

        derivations = []

        for path in explanation["evidence_paths"]:

            facts = path["supporting_facts"]

            portfolio = URIRef(
                facts[0]["object"]
            )

            product = URIRef(
                facts[1]["object"]
            )

            portfolio_statement = (
                self.service.describe_statement(
                    portfolio,
                    AW.portfolioHasExposureTo,
                    asset
                )
            )

            customer_statement = (
                self.service.describe_statement(
                    customer,
                    AW.customerHasExposureTo,
                    asset
                )
            )

            derivations.append({
                "portfolio_id": path["portfolio_id"],
                "product_name": path["product_name"],
                "asset_class": asset_class,
                "steps": [
                    {
                        "step": 1,
                        "title": "Establish asserted facts",
                        "facts": facts
                    },
                    {
                        "step": 2,
                        "title": (
                            "Apply portfolio exposure axiom"
                        ),
                        "axiom": (
                            "holdsProduct o "
                            "providesExposureTo -> "
                            "portfolioHasExposureTo"
                        ),
                        "conclusion": portfolio_statement
                    },
                    {
                        "step": 3,
                        "title": (
                            "Apply customer exposure axiom"
                        ),
                        "axiom": (
                            "ownsPortfolio o "
                            "portfolioHasExposureTo -> "
                            "customerHasExposureTo"
                        ),
                        "conclusion": customer_statement
                    }
                ]
            })

        return {
            "explanation": explanation,
            "derivations": derivations,
            "derivation_count": len(derivations),
            "explanation_type": (
                "reconstructed_logical_derivation"
            )
        }

    def get_class_inheritance(self, entity_uri):

        details = (
            self.graph_service.get_entity_details(
                entity_uri,
                include_inferred=True
            )
        )

        entity = URIRef(entity_uri)

        asserted_classes = {
            class_uri
            for class_uri in self.asserted.objects(
                entity,
                RDF.type
            )
            if isinstance(class_uri, URIRef)
               and str(class_uri).startswith(str(AW))
        }

        paths = set()

        def visit(current, path):

            parents = sorted(
                set(
                    self.asserted.objects(
                        current,
                        RDFS.subClassOf
                    )
                ),
                key=str
            )

            for parent in parents:

                if not isinstance(parent, URIRef):

                    continue

                if not str(parent).startswith(str(AW)):

                    continue

                if parent in path:

                    continue

                new_path = path + [parent]

                if (
                        entity,
                        RDF.type,
                        parent
                ) in self.reasoned:

                    paths.add(
                        tuple(
                            self.local_name(item)
                            for item in new_path
                        )
                    )

                visit(parent, new_path)

        for class_uri in asserted_classes:

            visit(
                class_uri,
                [class_uri]
            )

        return {
            "entity": details["label"],
            "uri": entity_uri,
            "asserted_types": details["asserted_types"],
            "inferred_types": details["inferred_types"],
            "inheritance_paths": [
                list(path)
                for path in sorted(paths)
            ]
        }

    def get_inference_catalog(
            self,
            predicate_uri=None
    ):

        rows = []

        for subject, predicate, obj in (
                self.get_inferred_triples()
        ):

            if (
                    predicate_uri is not None
                    and str(predicate) != predicate_uri
            ):

                continue

            rows.append({
                "subject": str(subject),
                "predicate": str(predicate),
                "object": str(obj),
                "knowledge_type": "inferred"
            })

        return sorted(
            rows,
            key=lambda row: (
                row["predicate"],
                row["subject"],
                row["object"]
            )
        )

    def run_axiom_experiment(
            self,
            enable_portfolio_axiom=True,
            enable_customer_axiom=True
    ):

        # Always start from asserted knowledge.
        # Never remove axioms from the live graph.

        experiment_graph = Graph()

        for prefix, namespace in (
                self.asserted.namespaces()
        ):

            experiment_graph.bind(
                prefix,
                namespace
            )

        for triple in self.asserted:

            experiment_graph.add(triple)

        removed_axioms = []

        settings = [
            (
                enable_portfolio_axiom,
                AW.portfolioHasExposureTo
            ),
            (
                enable_customer_axiom,
                AW.customerHasExposureTo
            )
        ]

        for enabled, predicate in settings:

            if enabled:

                continue

            axioms = list(
                experiment_graph.triples((
                    predicate,
                    OWL.propertyChainAxiom,
                    None
                ))
            )

            for triple in axioms:

                experiment_graph.remove(triple)

            if axioms:

                removed_axioms.append(
                    self.local_name(predicate)
                )

        before = set(experiment_graph)

        start = perf_counter()

        DeductiveClosure(
            OWLRL_Semantics
        ).expand(experiment_graph)

        elapsed = perf_counter() - start

        inferred = set(experiment_graph) - before

        portfolio_exposures = sum(
            1
            for _ in experiment_graph.triples((
                None,
                AW.portfolioHasExposureTo,
                None
            ))
        )

        customer_exposures = sum(
            1
            for _ in experiment_graph.triples((
                None,
                AW.customerHasExposureTo,
                None
            ))
        )

        exposures = []

        for subject, predicate, obj in experiment_graph:

            if predicate not in self.EXPOSURE_PROPERTIES:

                continue

            exposures.append({
                "subject": self.graph_service.get_label(
                    subject
                ),
                "relationship": self.local_name(
                    predicate
                ),
                "asset_class": self.local_name(obj),
                "knowledge_type": (
                    "asserted"
                    if (subject, predicate, obj) in before
                    else "inferred"
                )
            })

        return {
            "portfolio_axiom_enabled": (
                enable_portfolio_axiom
            ),
            "customer_axiom_enabled": (
                enable_customer_axiom
            ),
            "removed_axioms": removed_axioms,
            "asserted_triples": len(before),
            "reasoned_triples": len(experiment_graph),
            "inferred_triples": len(inferred),
            "portfolio_exposures": portfolio_exposures,
            "customer_exposures": customer_exposures,
            "reasoning_seconds": round(elapsed, 4),
            "exposures": sorted(
                exposures,
                key=lambda row: (
                    row["subject"],
                    row["relationship"],
                    row["asset_class"]
                )
            ),
            "isolated_experiment": True
        }
