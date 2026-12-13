
from pathlib import Path
from rdflib import Graph, Namespace

BASE_DIR = Path(__file__).resolve().parents[1]

graph = Graph()
graph.parse(BASE_DIR / "ontology" / "aurora-ontology.ttl")

AW = Namespace("https://example.org/aurora#")

customer = AW.JohnSmith

print("Customer:", graph.value(customer, AW.customerName))

for portfolio in graph.objects(customer, AW.ownsPortfolio):

    print("\nPortfolio:", graph.value(portfolio, AW.portfolioId))

    for product in graph.objects(portfolio, AW.holdsProduct):

        print("  Product:", graph.value(product, AW.productName))

        for asset in graph.objects(product, AW.providesExposureTo):

            print("    Exposure:", str(asset).split("#")[-1])
