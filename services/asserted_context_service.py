from rdflib import Namespace, Literal, RDF


AW = Namespace(
    "https://example.org/aurora#"
)


class AssertedContextService:

    def __init__(self, knowledge_service):

        self.service = knowledge_service

        self.graph = knowledge_service.asserted

    @staticmethod
    def local_name(uri):

        return str(uri).rsplit(
            "#", 1
        )[-1].rsplit("/", 1)[-1]

    def get_customer_context(self, customer_id):

        context = {
            "context_type": "asserted_facts",
            "customer_found": False,
            "customer": None,
            "portfolios": [],
        }

        if customer_id is None:

            context["message"] = (
                "No matching customer context "
                "was supplied by the retrieval layer."
            )

            return context

        customers = set(
            self.graph.subjects(
                AW.customerId,
                Literal(customer_id)
            )
        )

        customers = {
            customer
            for customer in customers
            if (
                   customer,
                   RDF.type,
                   AW.Customer
               ) in self.graph
        }

        if len(customers) > 1:

            raise ValueError(
                f"Duplicate customer ID: {customer_id}"
            )

        if not customers:

            context["message"] = (
                "Customer not found in asserted data."
            )

            return context

        customer = next(iter(customers))

        context["customer_found"] = True

        context["customer"] = {
            "customer_id": customer_id,
            "customer_name": str(
                self.graph.value(
                    customer,
                    AW.customerName
                )
            ),
        }

        portfolios = sorted(
            self.graph.objects(
                customer,
                AW.ownsPortfolio
            )
        )

        for portfolio in portfolios:

            market_value = self.graph.value(
                portfolio,
                AW.marketValue
            )

            portfolio_context = {
                "portfolio_id": str(
                    self.graph.value(
                        portfolio,
                        AW.portfolioId
                    )
                ),
                "market_value": (
                    str(market_value)
                    if market_value is not None
                    else None
                ),
                "held_products": [],
            }

            products = sorted(
                self.graph.objects(
                    portfolio,
                    AW.holdsProduct
                )
            )

            for product in products:

                assets = sorted(
                    self.graph.objects(
                        product,
                        AW.providesExposureTo
                    )
                )

                product_context = {
                    "product_id": str(
                        self.graph.value(
                            product,
                            AW.productId
                        )
                    ),
                    "product_name": str(
                        self.graph.value(
                            product,
                            AW.productName
                        )
                    ),
                    "provides_exposure_to": [
                        self.local_name(asset)
                        for asset in assets
                    ],
                }

                portfolio_context[
                    "held_products"
                ].append(product_context)

            context["portfolios"].append(
                portfolio_context
            )

        return context