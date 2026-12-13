
def function_tool(name, description, properties):

    return {
        "type": "function",
        "name": name,
        "description": description,
        "parameters": {
            "type": "object",
            "properties": properties,
            "required": list(properties.keys()),
            "additionalProperties": False
        },
        "strict": True
    }


CUSTOMER_ID = {
    "type": "string",
    "description": (
        "Enterprise customer ID returned by "
        "resolve_customer, or explicitly supplied "
        "by the user. Never invent a customer ID."
    )
}


def build_tool_definitions(knowledge_service):

    from rdflib import Namespace, RDF

    AW = Namespace("https://example.org/aurora#")

    asset_classes = sorted({
        knowledge_service.local_name(asset)
        for asset in knowledge_service.reasoned.subjects(
            RDF.type,
            AW.AssetClass
        )
        if str(asset).startswith(str(AW))
    })

    return [

        function_tool(
            "resolve_customer",
            (
                "Resolve a customer name or identifier "
                "to an enterprise customer ID. Use this "
                "before querying a customer by name."
            ),
            {
                "query": {
                    "type": "string",
                    "description": "Customer name or ID."
                }
            }
        ),

        function_tool(
            "get_customer_profile",
            (
                "Retrieve customer identity and owned "
                "portfolio identifiers."
            ),
            {
                "customer_id": CUSTOMER_ID
            }
        ),

        function_tool(
            "get_customer_holdings",
            (
                "Retrieve portfolios, market values "
                "and held financial products."
            ),
            {
                "customer_id": CUSTOMER_ID
            }
        ),

        function_tool(
            "get_customer_exposures",
            (
                "Retrieve all established asset class "
                "exposures for a customer."
            ),
            {
                "customer_id": CUSTOMER_ID
            }
        ),

        function_tool(
            "explain_customer_exposure",
            (
                "Determine whether a specific asset "
                "class exposure is established and "
                "retrieve its supporting evidence, "
                "provenance and semantic axioms. "
                "Use for why or whether questions "
                "about a particular asset class."
            ),
            {
                "customer_id": CUSTOMER_ID,
                "asset_class": {
                    "type": "string",
                    "description": "Asset class to investigate.",
                    "enum": asset_classes
                }
            }
        ),

        function_tool(
            "get_customer_context",
            (
                "Retrieve a comprehensive customer "
                "overview including profile, holdings, "
                "exposures, explanations and validation "
                "status. Use for complete overviews."
            ),
            {
                "customer_id": CUSTOMER_ID
            }
        )
    ]
