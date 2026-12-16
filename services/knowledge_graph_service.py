
from rdflib import Namespace, RDF, OWL, URIRef, Literal


AW = Namespace("https://example.org/aurora#")


class KnowledgeGraphService:

    CATEGORY_CLASSES = {
        "Customer": AW.Customer,
        "Portfolio": AW.Portfolio,
        "Financial Product": AW.FinancialProduct,
        "Asset Class": AW.AssetClass
    }

    BUSINESS_PROPERTIES = (
        AW.ownsPortfolio,
        AW.holdsProduct,
        AW.providesExposureTo,
        AW.portfolioHasExposureTo,
        AW.customerHasExposureTo
    )

    LABEL_PROPERTIES = (
        AW.customerName,
        AW.productName,
        AW.portfolioId
    )

    def __init__(self, knowledge_service):

        self.service = knowledge_service

        self.asserted = knowledge_service.asserted

        self.reasoned = knowledge_service.reasoned

    @staticmethod
    def local_name(uri):

        return str(uri).rsplit(
            "#", 1
        )[-1].rsplit(
            "/", 1
        )[-1]

    def get_category(self, entity):

        # Use the reasoned graph for classification.
        # A BondMutualFund is also a FinancialProduct.

        for category, class_uri in (
                self.CATEGORY_CLASSES.items()
        ):

            if (
                    entity,
                    RDF.type,
                    class_uri
            ) in self.reasoned:

                return category

        return "Other"

    def get_label(self, entity):

        for predicate in self.LABEL_PROPERTIES:

            values = sorted(
                str(value)
                for value in self.asserted.objects(
                    entity,
                    predicate
                )
            )

            if values:

                return values[0]

        return self.local_name(entity)

    def get_domain_types(self, entity, graph):

        return sorted(
            {
                self.local_name(class_uri)
                for class_uri in graph.objects(
                entity,
                RDF.type
            )
                if isinstance(class_uri, URIRef)
                   and str(class_uri).startswith(str(AW))
            }
        )

    def get_entities(self):

        entities = {
            entity
            for entity in self.asserted.subjects(
                RDF.type,
                OWL.NamedIndividual
            )
            if isinstance(entity, URIRef)
               and str(entity).startswith(str(AW))
        }

        return sorted(entities, key=str)

    def get_customers(self):

        customers = []

        for entity in self.get_entities():

            if self.get_category(entity) != "Customer":

                continue

            customer_id = self.asserted.value(
                entity,
                AW.customerId
            )

            if customer_id is None:

                continue

            customers.append({
                "customer_id": str(customer_id),
                "customer_name": self.get_label(entity),
                "uri": str(entity)
            })

        return sorted(
            customers,
            key=lambda item: (
                item["customer_name"],
                item["customer_id"]
            )
        )

    def get_customer_entities(self, customer_id):

        customer = self.service.get_customer_uri(
            customer_id
        )

        entities = {customer}

        portfolios = set(
            self.reasoned.objects(
                customer,
                AW.ownsPortfolio
            )
        )

        entities.update(portfolios)

        for portfolio in portfolios:

            products = set(
                self.reasoned.objects(
                    portfolio,
                    AW.holdsProduct
                )
            )

            entities.update(products)

            entities.update(
                self.reasoned.objects(
                    portfolio,
                    AW.portfolioHasExposureTo
                )
            )

            for product in products:

                entities.update(
                    self.reasoned.objects(
                        product,
                        AW.providesExposureTo
                    )
                )

        entities.update(
            self.reasoned.objects(
                customer,
                AW.customerHasExposureTo
            )
        )

        return entities

    def get_nodes(self, customer_id=None):

        entities = set(self.get_entities())

        if customer_id is not None:

            entities.intersection_update(
                self.get_customer_entities(
                    customer_id
                )
            )

        nodes = []

        for entity in sorted(entities, key=str):

            nodes.append({
                "id": str(entity),
                "label": self.get_label(entity),
                "category": self.get_category(entity),
                "asserted_types": self.get_domain_types(
                    entity,
                    self.asserted
                )
            })

        return nodes

    def get_edges(
            self,
            nodes,
            include_inferred=False
    ):

        entity_uris = {
            URIRef(node["id"])
            for node in nodes
        }

        graph = (
            self.reasoned
            if include_inferred
            else self.asserted
        )

        edges = []

        for predicate in self.BUSINESS_PROPERTIES:

            for subject, obj in graph.subject_objects(
                    predicate
            ):

                if (
                        subject not in entity_uris
                        or obj not in entity_uris
                ):

                    continue

                statement = self.service.describe_statement(
                    subject,
                    predicate,
                    obj
                )

                edges.append({
                    "source": str(subject),
                    "target": str(obj),
                    "source_label": self.get_label(subject),
                    "target_label": self.get_label(obj),
                    "relationship": self.local_name(
                        predicate
                    ),
                    "predicate_uri": str(predicate),
                    "knowledge_type": statement[
                        "knowledge_type"
                    ],
                    "source_files": statement[
                        "source_files"
                    ]
                })

        return sorted(
            edges,
            key=lambda edge: (
                edge["source"],
                edge["relationship"],
                edge["target"]
            )
        )

    def get_graph_data(
            self,
            customer_id=None,
            include_inferred=False
    ):

        nodes = self.get_nodes(customer_id)

        edges = self.get_edges(
            nodes,
            include_inferred
        )

        category_counts = {}

        for node in nodes:

            category = node["category"]

            category_counts[category] = (
                    category_counts.get(category, 0) + 1
            )

        asserted_count = sum(
            edge["knowledge_type"] == "asserted"
            for edge in edges
        )

        inferred_count = sum(
            edge["knowledge_type"] == "inferred"
            for edge in edges
        )

        return {
            "customer_filter": customer_id,
            "include_inferred": include_inferred,
            "nodes": nodes,
            "edges": edges,
            "statistics": {
                "nodes": len(nodes),
                "edges": len(edges),
                "asserted_edges": asserted_count,
                "inferred_edges": inferred_count,
                "categories": category_counts
            }
        }

    def get_entity_details(
            self,
            entity_uri,
            include_inferred=False
    ):

        entity = URIRef(entity_uri)

        if entity not in self.get_entities():

            raise LookupError(
                f"Unknown business entity: {entity_uri}"
            )

        attributes = []

        for predicate, value in (
                self.asserted.predicate_objects(entity)
        ):

            if not isinstance(value, Literal):

                continue

            attributes.append({
                "attribute": self.local_name(predicate),
                "value": str(value),
                "datatype": (
                    str(value.datatype)
                    if value.datatype
                    else None
                ),
                "source_files": (
                    self.service.get_statement_sources(
                        entity,
                        predicate,
                        value
                    )
                )
            })

        all_nodes = self.get_nodes()

        edges = self.get_edges(
            all_nodes,
            include_inferred
        )

        asserted_types = self.get_domain_types(
            entity,
            self.asserted
        )

        reasoned_types = self.get_domain_types(
            entity,
            self.reasoned
        )

        return {
            "uri": str(entity),
            "label": self.get_label(entity),
            "category": self.get_category(entity),
            "asserted_types": asserted_types,
            "inferred_types": sorted(
                set(reasoned_types)
                - set(asserted_types)
            ) if include_inferred else [],
            "attributes": sorted(
                attributes,
                key=lambda item: (
                    item["attribute"],
                    item["value"]
                )
            ),
            "outgoing_relationships": [
                edge
                for edge in edges
                if edge["source"] == str(entity)
            ],
            "incoming_relationships": [
                edge
                for edge in edges
                if edge["target"] == str(entity)
            ]
        }
