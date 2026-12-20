
from datetime import datetime, timezone

from openai import OpenAIError


class EvaluationPreflightService:

    def __init__(self, client, model):

        self.client = client
        self.model = model

    def validate(self):

        result = {
            "status": "FAILED",
            "checked_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "configured_model": self.model,
            "authentication_verified": False,
            "model_visible": False,
            "metadata_requests_attempted": 0,
            "generation_requests": 0,
            "error_type": None,
            "http_status": None,
            "error_code": None,
        }

        if (
                not isinstance(self.model, str)
                or not self.model.strip()
        ):

            result["error_type"] = (
                "InvalidModelConfiguration"
            )

            return result

        try:

            result[
                "metadata_requests_attempted"
            ] += 1

            model = self.client.models.retrieve(
                self.model
            )

            result[
                "authentication_verified"
            ] = True

            result["model_visible"] = (
                    model.id == self.model
            )

            result["reported_model"] = model.id

            if not result["model_visible"]:

                result["error_type"] = (
                    "ModelIdentityMismatch"
                )

                return result

            result["status"] = "PASSED"

        except OpenAIError as error:

            result["error_type"] = (
                type(error).__name__
            )

            result["http_status"] = getattr(
                error,
                "status_code",
                None,
            )

            result["error_code"] = getattr(
                error,
                "code",
                None,
            )

        return result
