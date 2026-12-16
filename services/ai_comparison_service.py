import json

from pathlib import Path
from time import perf_counter

from openai import OpenAI

from config import (
    OPENAI_API_KEY,
    OPENAI_MODEL,
    validate_openai_config,
)

from services.asserted_context_service import (
    AssertedContextService
)


BASE_DIR = Path(__file__).resolve().parents[1]


class AIComparisonService:

    def __init__(
            self,
            knowledge_service,
            agent_runner,
            client=None,
            model=None,
    ):

        self.knowledge_service = knowledge_service

        self.agent_runner = agent_runner

        self.context_service = (
            AssertedContextService(
                knowledge_service
            )
        )

        if client is None:

            validate_openai_config()

            client = OpenAI(
                api_key=OPENAI_API_KEY,
                timeout=60.0,
                max_retries=2,
            )

        self.client = client

        self.model = model or OPENAI_MODEL

        self.prompt = (
                BASE_DIR
                / "prompts"
                / "comparison_prompt.txt"
        ).read_text(encoding="utf-8")

    @staticmethod
    def empty_metrics():

        return {
            "api_calls": None,
            "tool_calls": None,
            "input_tokens": None,
            "output_tokens": None,
            "total_tokens": None,
            "elapsed_seconds": None,
        }

    def create_result(
            self,
            mode,
            question,
            context=None,
    ):

        return {
            "mode": mode,
            "question": question,
            "model": None,
            "status": "pending",
            "answer": "",
            "context": context,
            "tool_trace": [],
            "metrics": self.empty_metrics(),
        }

    def run_direct_llm(
            self,
            mode,
            question,
            context=None,
    ):

        result = self.create_result(
            mode,
            question,
            context
        )

        start = perf_counter()

        if context is None:

            model_input = question

        else:

            context_json = json.dumps(
                context,
                indent=2,
                ensure_ascii=False
            )

            model_input = (
                "Enterprise context:\n"
                f"{context_json}\n\n"
                "Business question:\n"
                f"{question}"
            )

        try:

            response = self.client.responses.create(
                model=self.model,
                instructions=self.prompt,
                input=model_input,
                max_output_tokens=1500,
                store=False,
            )

            result["status"] = response.status

            result["model"] = response.model

            result["answer"] = (
                    response.output_text or ""
            )

            # Detect explicit model refusals.
            for item in response.output:

                if item.type != "message":
                    continue

                for content in item.content:

                    if content.type == "refusal":

                        result["status"] = "refused"

                        result["answer"] = (
                            content.refusal
                        )

            if (
                    result["status"] == "completed"
                    and not result["answer"].strip()
            ):

                result["status"] = "incomplete"

            usage = response.usage

            result["metrics"] = {
                "api_calls": 1,
                "tool_calls": 0,
                "input_tokens": (
                    usage.input_tokens
                    if usage is not None
                    else None
                ),
                "output_tokens": (
                    usage.output_tokens
                    if usage is not None
                    else None
                ),
                "total_tokens": (
                    usage.total_tokens
                    if usage is not None
                    else None
                ),
                "elapsed_seconds": round(
                    perf_counter() - start,
                    3
                ),
            }

        except Exception as error:

            result["status"] = "error"

            result["answer"] = (
                "The model request could not "
                "be completed."
            )

            result["error_type"] = (
                type(error).__name__
            )

            result["metrics"][
                "elapsed_seconds"
            ] = round(
                perf_counter() - start,
                3
            )

        return result

    def run_mode_a(self, question):

        return self.run_direct_llm(
            mode="A",
            question=question,
        )

    def run_mode_b(
            self,
            question,
            customer_id,
    ):

        start = perf_counter()

        try:

            context = (
                self.context_service
                .get_customer_context(customer_id)
            )

            result = self.run_direct_llm(
                mode="B",
                question=question,
                context=context,
            )

        except Exception as error:

            result = self.create_result(
                "B",
                question
            )

            result["status"] = "error"

            result["answer"] = (
                "Asserted context retrieval failed."
            )

            result["error_type"] = (
                type(error).__name__
            )

        result["metrics"][
            "elapsed_seconds"
        ] = round(
            perf_counter() - start,
            3
        )

        return result

    def run_mode_c(self, question):

        result = self.create_result(
            "C",
            question
        )

        start = perf_counter()

        try:

            agent_result = self.agent_runner(
                question,
                history=[]
            )

            result["status"] = (
                agent_result["status"]
            )

            result["answer"] = (
                agent_result["answer"]
            )

            result["model"] = (
                agent_result.get("model")
            )

            result["tool_trace"] = (
                agent_result.get(
                    "tool_trace", []
                )
            )

            result["context"] = [
                {
                    "tool": (
                            call.get("name")
                            or call.get("tool")
                    ),
                    "arguments": call.get(
                        "arguments", {}
                    ),
                    "result": call.get(
                        "result", {}
                    ),
                }
                for call in result["tool_trace"]
            ]

            result["metrics"].update(
                agent_result.get(
                    "metrics", {}
                )
            )

        except Exception as error:

            result["status"] = "error"

            result["answer"] = (
                "Semantic agent execution failed."
            )

            result["error_type"] = (
                type(error).__name__
            )

        result["metrics"][
            "elapsed_seconds"
        ] = round(
            perf_counter() - start,
            3
        )

        return result

    def compare(self, scenario):

        question = scenario["question"].strip()

        if not question:

            raise ValueError(
                "Question must not be empty."
            )

        customer_id = scenario.get(
            "customer_id"
        )

        results = [
            self.run_mode_a(question),

            self.run_mode_b(
                question,
                customer_id
            ),

            self.run_mode_c(question),
        ]

        return {
            "scenario_id": scenario["id"],
            "scenario_title": scenario["title"],
            "question": question,
            "expected": scenario["expected"],
            "results": results,
        }