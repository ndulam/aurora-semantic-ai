
import unittest

from unittest.mock import Mock

import httpx

from openai import (
    AuthenticationError,
    NotFoundError,
    RateLimitError,
)

from services.evaluation_preflight_service import (
    EvaluationPreflightService,
)


class TestEvaluationPreflightService(
    unittest.TestCase
):

    def setUp(self):

        self.client = Mock()

        self.model = "test-model"

        self.client.models.retrieve.return_value = (
            Mock(id=self.model)
        )

        self.service = (
            EvaluationPreflightService(
                self.client,
                self.model,
            )
        )

    def make_error(
            self,
            error_class,
            status_code,
    ):

        request = httpx.Request(
            "GET",
            "https://api.openai.com/v1/models/test",
        )

        response = httpx.Response(
            status_code,
            request=request,
        )

        return error_class(
            "Simulated API error",
            response=response,
            body={
                "code": "test_error"
            },
        )

    def test_successful_preflight(self):

        result = self.service.validate()

        self.assertEqual(
            result["status"], "PASSED"
        )

        self.assertTrue(
            result["authentication_verified"]
        )

        self.assertTrue(
            result["model_visible"]
        )

    def test_configured_model_requested(self):

        self.service.validate()

        self.client.models.retrieve.assert_called_once_with(
            self.model
        )

    def test_no_generation_requests(self):

        result = self.service.validate()

        self.client.responses.create.assert_not_called()

        self.assertEqual(
            result["generation_requests"], 0
        )

    def test_metadata_request_count(self):

        result = self.service.validate()

        self.assertEqual(
            result[
                "metadata_requests_attempted"
            ],
            1,
        )

    def test_authentication_failure(self):

        self.client.models.retrieve.side_effect = (
            self.make_error(
                AuthenticationError,
                401,
            )
        )

        result = self.service.validate()

        self.assertEqual(
            result["status"], "FAILED"
        )

        self.assertEqual(
            result["error_type"],
            "AuthenticationError",
        )

        self.assertEqual(
            result["http_status"], 401
        )

    def test_model_not_found(self):

        self.client.models.retrieve.side_effect = (
            self.make_error(
                NotFoundError,
                404,
            )
        )

        result = self.service.validate()

        self.assertEqual(
            result["status"], "FAILED"
        )

        self.assertEqual(
            result["error_type"],
            "NotFoundError",
        )

    def test_rate_limit_failure(self):

        self.client.models.retrieve.side_effect = (
            self.make_error(
                RateLimitError,
                429,
            )
        )

        result = self.service.validate()

        self.assertEqual(
            result["status"], "FAILED"
        )

        self.assertEqual(
            result["http_status"], 429
        )

    def test_invalid_model_configuration(self):

        service = EvaluationPreflightService(
            self.client,
            " ",
        )

        result = service.validate()

        self.assertEqual(
            result["error_type"],
            "InvalidModelConfiguration",
        )

        self.client.models.retrieve.assert_not_called()

    def test_model_identity_mismatch(self):

        self.client.models.retrieve.return_value = (
            Mock(id="different-model")
        )

        result = self.service.validate()

        self.assertEqual(
            result["status"], "FAILED"
        )

        self.assertEqual(
            result["error_type"],
            "ModelIdentityMismatch",
        )

    def test_error_details_are_sanitized(self):

        self.client.models.retrieve.side_effect = (
            self.make_error(
                AuthenticationError,
                401,
            )
        )

        result = self.service.validate()

        self.assertNotIn(
            "Simulated API error",
            str(result),
        )


if __name__ == "__main__":

    unittest.main()
