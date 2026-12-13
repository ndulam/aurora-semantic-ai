
from services.entity_resolution_service import (
    EntityResolutionService
)


class KnowledgeTools:

    def __init__(self, knowledge_service):

        self.service = knowledge_service

        self.resolver = EntityResolutionService(
            knowledge_service
        )

        self.tools = {
            "resolve_customer":
                self.resolver.resolve_customer,

            "get_customer_profile":
                self.service.get_customer_profile,

            "get_customer_holdings":
                self.service.get_customer_holdings,

            "get_customer_exposures":
                self.service.get_customer_exposures,

            "explain_customer_exposure":
                self.service.explain_customer_exposure,

            "get_customer_context":
                self.service.get_customer_context
        }

        self.required_arguments = {
            "resolve_customer": {"query"},
            "get_customer_profile": {"customer_id"},
            "get_customer_holdings": {"customer_id"},
            "get_customer_exposures": {"customer_id"},
            "explain_customer_exposure": {
                "customer_id",
                "asset_class"
            },
            "get_customer_context": {"customer_id"}
        }

    def execute(self, tool_name, arguments):

        if tool_name not in self.tools:
            return {
                "status": "error",
                "message": f"Unknown tool: {tool_name}"
            }

        if not isinstance(arguments, dict):
            return {
                "status": "error",
                "tool": tool_name,
                "message": "Arguments must be a JSON object."
            }

        expected = self.required_arguments[tool_name]

        if set(arguments.keys()) != expected:
            return {
                "status": "error",
                "tool": tool_name,
                "message": (
                        "Invalid arguments. Expected: "
                        + ", ".join(sorted(expected))
                )
            }

        for value in arguments.values():

            if not isinstance(value, str) or not value.strip():
                return {
                    "status": "error",
                    "tool": tool_name,
                    "message": (
                        "Arguments must be non-empty strings."
                    )
                }

        try:

            result = self.tools[tool_name](**arguments)

            return {
                "status": "success",
                "tool": tool_name,
                "result": result
            }

        except (LookupError, ValueError, TypeError) as error:

            return {
                "status": "error",
                "tool": tool_name,
                "message": str(error)
            }
