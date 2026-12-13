
from pathlib import Path

from rdflib import Graph, Namespace, RDF, Literal
from rdflib import OWL
from rdflib.collection import Collection
from services.semantic_pipeline import SemanticPipeline

BASE_DIR = Path(__file__).resolve().parents[1]

AW = Namespace("https://example.org/aurora#")


class EnterpriseKnowledgeService:

    def __init__(self, files=None):

        if files is None:
            files = [
                BASE_DIR / "ontology" / "aurora-schema.ttl",
                BASE_DIR / "data" / "aurora-instances.ttl"
            ]

        self.files = [Path(file) for file in files]

        self.source_graphs = {}

        for file in self.files:
            source_graph = Graph()
            source_graph.parse(file, format="turtle")
            self.source_graphs[str(file)] = source_graph


        # Execute the validated semantic pipeline
        self.pipeline = SemanticPipeline(files=self.files)
        self.pipeline_result = self.pipeline.run()

        if self.pipeline_result["status"] != "ACCEPTED":
            raise ValueError(
                f"Knowledge rejected: {self.pipeline_result}"
            )

        self.asserted = self.pipeline.reasoner.get_graph(
            inferred=False
        )

        self.reasoned = self.pipeline.get_approved_graph()

    @staticmethod
    def local_name(uri):

        return str(uri).rsplit("#", 1)[-1].rsplit("/", 1)[-1]

    def get_customer_uri(self, customer_id):

        customers = set(
            self.reasoned.subjects(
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
               ) in self.reasoned
        }

        if not customers:
            raise LookupError(
                f"Customer not found: {customer_id}"
            )

        if len(customers) > 1:
            raise ValueError(
                f"Duplicate customer ID: {customer_id}"
            )

        return next(iter(customers))

    def get_knowledge_type(self, subject, predicate, obj):

        triple = (subject, predicate, obj)

        if triple in self.asserted:
            return "asserted"

        if triple in self.reasoned:
            return "inferred"

        return "not_established"

    def get_customer_profile(self, customer_id):

        customer = self.get_customer_uri(customer_id)

        name = self.reasoned.value(
            customer,
            AW.customerName
        )

        portfolios = sorted(
            self.reasoned.objects(
                customer,
                AW.ownsPortfolio
            )
        )

        return {
            "customer_id": customer_id,
            "customer_name": str(name),
            "customer_uri": str(customer),
            "portfolio_count": len(portfolios),
            "portfolios": [
                str(
                    self.reasoned.value(
                        portfolio,
                        AW.portfolioId
                    )
                )
                for portfolio in portfolios
            ]
        }

    def get_customer_holdings(self, customer_id):

        customer = self.get_customer_uri(customer_id)

        portfolios = []

        for portfolio in sorted(
                self.reasoned.objects(
                    customer,
                    AW.ownsPortfolio
                )
        ):

            products = []

            for product in sorted(
                    self.reasoned.objects(
                        portfolio,
                        AW.holdsProduct
                    )
            ):

                products.append({
                    "product_id": str(
                        self.reasoned.value(
                            product,
                            AW.productId
                        )
                    ),
                    "product_name": str(
                        self.reasoned.value(
                            product,
                            AW.productName
                        )
                    ),
                    "product_uri": str(product)
                })

            portfolios.append({
                "portfolio_id": str(
                    self.reasoned.value(
                        portfolio,
                        AW.portfolioId
                    )
                ),
                "market_value": str(
                    self.reasoned.value(
                        portfolio,
                        AW.marketValue
                    )
                ),
                "products": products
            })

        return {
            "customer_id": customer_id,
            "portfolios": portfolios
        }

    def get_customer_exposures(self, customer_id):

        customer = self.get_customer_uri(customer_id)

        exposures = []

        for asset in sorted(
                self.reasoned.objects(
                    customer,
                    AW.customerHasExposureTo
                )
        ):

            exposures.append({
                "asset_class": self.local_name(asset),
                "asset_class_uri": str(asset),
                "knowledge_type": self.get_knowledge_type(
                    customer,
                    AW.customerHasExposureTo,
                    asset
                )
            })

        return {
            "customer_id": customer_id,
            "exposures": exposures
        }

    def get_validation_status(self):

        return self.pipeline_result


    def get_statement_sources(self, subject, predicate, obj):

        triple = (subject, predicate, obj)

        return sorted([
            str(Path(source).relative_to(BASE_DIR))
            if Path(source).is_relative_to(BASE_DIR)
            else str(source)
            for source, graph in self.source_graphs.items()
            if triple in graph
        ])

    def describe_statement(self, subject, predicate, obj):

        return {
            "subject": str(subject),
            "predicate": str(predicate),
            "object": str(obj),
            "knowledge_type": self.get_knowledge_type(
                subject,
                predicate,
                obj
            ),
            "source_files": self.get_statement_sources(
                subject,
                predicate,
                obj
            )
        }


    def has_property_chain(self, target_property, chain):

        for head in self.asserted.objects(
                target_property,
                OWL.propertyChainAxiom
        ):

            properties = list(
                Collection(self.asserted, head)
            )

            if properties == chain:
                return True

        return False

    def explain_customer_exposure(
            self,
            customer_id,
            asset_class
    ):

        customer = self.get_customer_uri(customer_id)

        asset = AW[asset_class]

        if (asset, RDF.type, AW.AssetClass) not in self.reasoned:
            raise LookupError(
                f"Unknown asset class: {asset_class}"
            )

        knowledge_type = self.get_knowledge_type(
            customer,
            AW.customerHasExposureTo,
            asset
        )

        established = knowledge_type != "not_established"

        response = {
            "customer_id": customer_id,
            "customer_name": str(
                self.reasoned.value(
                    customer,
                    AW.customerName
                )
            ),
            "asset_class": asset_class,
            "established": established,
            "knowledge_type": knowledge_type,
            "conclusion": self.describe_statement(
                customer,
                AW.customerHasExposureTo,
                asset
            ),
            "evidence_paths": [],
            "supporting_axioms": []
        }

        if not established:

            response["explanation"] = (
                "This exposure is not established "
                "by the available knowledge."
            )

            return response

        # Verify the expected property-chain axioms
        portfolio_chain = self.has_property_chain(
            AW.portfolioHasExposureTo,
            [
                AW.holdsProduct,
                AW.providesExposureTo
            ]
        )

        customer_chain = self.has_property_chain(
            AW.customerHasExposureTo,
            [
                AW.ownsPortfolio,
                AW.portfolioHasExposureTo
            ]
        )

        if portfolio_chain and customer_chain:

            query = """
            PREFIX aw: <https://example.org/aurora#>

            SELECT DISTINCT ?portfolio ?product
            WHERE {
                ?customer aw:ownsPortfolio ?portfolio .
                ?portfolio aw:holdsProduct ?product .
                ?product aw:providesExposureTo ?asset .
            }
            ORDER BY ?portfolio ?product
            """

            rows = self.asserted.query(
                query,
                initBindings={
                    "customer": customer,
                    "asset": asset
                }
            )

            for row in rows:

                portfolio = row.portfolio
                product = row.product

                response["evidence_paths"].append({
                    "portfolio_id": str(
                        self.reasoned.value(
                            portfolio,
                            AW.portfolioId
                        )
                    ),
                    "product_name": str(
                        self.reasoned.value(
                            product,
                            AW.productName
                        )
                    ),
                    "asset_class": asset_class,
                    "supporting_facts": [
                        self.describe_statement(
                            customer,
                            AW.ownsPortfolio,
                            portfolio
                        ),
                        self.describe_statement(
                            portfolio,
                            AW.holdsProduct,
                            product
                        ),
                        self.describe_statement(
                            product,
                            AW.providesExposureTo,
                            asset
                        )
                    ]
                })

            if response["evidence_paths"]:

                response["supporting_axioms"] = [
                    {
                        "premises": [
                            "holdsProduct",
                            "providesExposureTo"
                        ],
                        "conclusion": "portfolioHasExposureTo"
                    },
                    {
                        "premises": [
                            "ownsPortfolio",
                            "portfolioHasExposureTo"
                        ],
                        "conclusion": "customerHasExposureTo"
                    }
                ]

        if response["evidence_paths"]:

            response["explanation"] = (
                f"{asset_class} exposure is established "
                f"through {len(response['evidence_paths'])} "
                "supporting product path(s)."
            )

        elif knowledge_type == "asserted":

            response["explanation"] = (
                "The exposure is explicitly asserted."
            )

        else:

            response["explanation"] = (
                "The exposure is established by reasoning, "
                "but this service did not reconstruct "
                "a supporting path."
            )

        return response


    def get_customer_context(self, customer_id):

        profile = self.get_customer_profile(customer_id)

        holdings = self.get_customer_holdings(customer_id)

        exposures = self.get_customer_exposures(customer_id)

        explanations = []

        for exposure in exposures["exposures"]:

            explanations.append(
                self.explain_customer_exposure(
                    customer_id,
                    exposure["asset_class"]
                )
            )

        return {
            "context_type": "customer_knowledge",
            "customer": profile,
            "holdings": holdings["portfolios"],
            "exposures": exposures["exposures"],
            "explanations": explanations,
            "validation": {
                "status": self.pipeline_result["status"],
                "input_conforms": self.pipeline_result[
                    "input_validation"
                ]["conforms"],
                "inferred_conforms": self.pipeline_result[
                    "inferred_validation"
                ]["conforms"]
            },
            "limitations": [
                "Exposure is qualitative, not percentage-based.",
                "Missing exposure does not establish absence.",
                "Validation does not establish investment suitability.",
                "Knowledge represents a loaded data snapshot."
            ]
        }


    def get_exposure_context_graph(
            self,
            customer_id,
            asset_class
    ):

        customer = self.get_customer_uri(customer_id)

        asset = AW[asset_class]

        explanation = self.explain_customer_exposure(
            customer_id,
            asset_class
        )

        context_graph = Graph()

        context_graph.bind("aw", AW)

        if not explanation["established"]:
            return context_graph

        # Include the established customer conclusion
        context_graph.add((
            customer,
            AW.customerHasExposureTo,
            asset
        ))

        # Retrieve supporting paths
        query = """
        PREFIX aw: <https://example.org/aurora#>

        SELECT DISTINCT ?portfolio ?product
        WHERE {
            ?customer aw:ownsPortfolio ?portfolio .
            ?portfolio aw:holdsProduct ?product .
            ?product aw:providesExposureTo ?asset .
        }
        """

        if explanation["evidence_paths"]:

            rows = self.asserted.query(
                query,
                initBindings={
                    "customer": customer,
                    "asset": asset
                }
            )

            for row in rows:

                portfolio = row.portfolio
                product = row.product

                context_graph.add((
                    customer,
                    AW.ownsPortfolio,
                    portfolio
                ))

                context_graph.add((
                    portfolio,
                    AW.holdsProduct,
                    product
                ))

                context_graph.add((
                    product,
                    AW.providesExposureTo,
                    asset
                ))

                inferred_portfolio_exposure = (
                    portfolio,
                    AW.portfolioHasExposureTo,
                    asset
                )

                if inferred_portfolio_exposure in self.reasoned:

                    context_graph.add(
                        inferred_portfolio_exposure
                    )

        return context_graph
