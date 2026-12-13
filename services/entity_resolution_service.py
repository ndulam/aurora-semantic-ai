
from rdflib import Namespace, RDF

AW = Namespace("https://example.org/aurora#")


class EntityResolutionService:

    def __init__(self, knowledge_service):
        self.graph = knowledge_service.reasoned

    @staticmethod
    def normalize(value):
        return " ".join(value.casefold().split())

    def resolve_customer(self, query):

        if not isinstance(query, str) or not query.strip():
            raise ValueError("Customer query must be a non-empty string.")

        normalized_query = self.normalize(query)

        exact_matches = []
        partial_matches = []

        customers = set(
            self.graph.subjects(RDF.type, AW.Customer)
        )

        for customer in customers:

            customer_id = self.graph.value(
                customer, AW.customerId
            )

            customer_name = self.graph.value(
                customer, AW.customerName
            )

            if customer_id is None or customer_name is None:
                continue

            record = {
                "customer_id": str(customer_id),
                "customer_name": str(customer_name),
                "customer_uri": str(customer)
            }

            normalized_id = self.normalize(str(customer_id))
            normalized_name = self.normalize(str(customer_name))

            if normalized_query in (
                    normalized_id,
                    normalized_name
            ):
                exact_matches.append(record)

            elif normalized_query in normalized_name.split():
                partial_matches.append(record)

        matches = exact_matches or partial_matches

        matches.sort(
            key=lambda item: (
                item["customer_name"],
                item["customer_id"]
            )
        )

        if len(matches) == 1:
            return {
                "resolution_status": "resolved",
                "query": query,
                "customer": matches[0]
            }

        if len(matches) > 1:
            return {
                "resolution_status": "ambiguous",
                "query": query,
                "candidates": matches,
                "message": "Multiple customers match. Clarification required."
            }

        return {
            "resolution_status": "not_found",
            "query": query,
            "message": "No matching customer was found."
        }
