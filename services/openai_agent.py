
import json

from pathlib import Path
from time import perf_counter

from openai import OpenAI, OpenAIError

from config import (
    OPENAI_API_KEY,
    OPENAI_MODEL,
    validate_openai_config
)

from services.knowledge_tools import KnowledgeTools

from services.openai_tool_definitions import (
    build_tool_definitions
)

BASE_DIR = Path(__file__).resolve().parents[1]


class OpenAIAgent:

    def __init__(
            self,
            knowledge_service,
            client=None,
            model=None,
            max_rounds=8,
            max_tool_calls=10,
            deadline_seconds=120
    ):

        if client is None:

            validate_openai_config()

            client = OpenAI(
                api_key=OPENAI_API_KEY,
                timeout=60.0,
                max_retries=0
            )

        self.client = client

        self.model = model or OPENAI_MODEL

        self.dispatcher = KnowledgeTools(
            knowledge_service
        )

        self.tools = build_tool_definitions(
            knowledge_service
        )

        self.max_rounds = max_rounds

        self.max_tool_calls = max_tool_calls

        self.deadline_seconds = deadline_seconds

        self.instructions = (
                BASE_DIR / "prompts" / "aurora_agent.txt"
        ).read_text(encoding="utf-8")

    @staticmethod
    def _normalize_history(history):

        if history is None:
            return []

        if not isinstance(history, list):
            raise ValueError(
                "Conversation history must be a list."
            )

        messages = []

        for message in history:

            if not isinstance(message, dict):
                continue

            role = message.get("role")
            content = message.get("content")

            if role not in ("user", "assistant"):
                continue

            if not isinstance(content, str):
                continue

            if not content.strip():
                continue

            messages.append({
                "role": role,
                "content": content.strip()
            })

        return messages

    def ask(self, question, history=None):

        if not isinstance(question, str) or not question.strip():
            raise ValueError("Question must be a non-empty string.")

        start = perf_counter()

        deadline = start + self.deadline_seconds
        messages = self._normalize_history(history)
        messages.append(
            {
                "role": "user",
                "content": question.strip()
            }
        )

        trace = []

        input_tokens = 0
        output_tokens = 0
        api_calls = 0
        tool_calls = 0

        def finish(status, answer):

            return {
                "status": status,
                "question": question,
                "answer": answer,
                "model": self.model,
                "tool_trace": trace,
                "statistics": {
                    "api_calls": api_calls,
                    "tool_calls": tool_calls,
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens,
                    "total_tokens": (
                            input_tokens + output_tokens
                    ),
                    "elapsed_seconds": round(
                        perf_counter() - start, 3
                    )
                }
            }

        for round_number in range(
                1, self.max_rounds + 1
        ):

            remaining = deadline - perf_counter()

            if remaining <= 0:

                return finish(
                    "incomplete",
                    "The agent reached its execution deadline."
                )

            try:

                api_calls += 1

                response = self.client.responses.create(
                    model=self.model,
                    instructions=self.instructions,
                    input=messages,
                    tools=self.tools,
                    tool_choice="auto",
                    parallel_tool_calls=False,
                    max_output_tokens=2500,
                    store=False,
                    timeout=min(60.0, remaining)
                )

            except OpenAIError as error:

                return finish(
                    "error",
                    "OpenAI API request failed: "
                    + type(error).__name__
                )

            if response.usage:

                input_tokens += (
                    response.usage.input_tokens
                )

                output_tokens += (
                    response.usage.output_tokens
                )

            if response.status != "completed":

                return finish(
                    "incomplete",
                    f"Model response status: {response.status}"
                )

            # Preserve the model's output items for the
            # next request, including function calls.

            messages.extend(response.output)

            calls = [
                item
                for item in response.output
                if item.type == "function_call"
            ]

            # Check for a model refusal.

            for item in response.output:

                if item.type == "message":

                    for content in item.content:

                        if content.type == "refusal":

                            return finish(
                                "refused",
                                content.refusal
                            )

            # No function calls means the model has
            # finished requesting external capabilities.

            if not calls:

                if not response.output_text.strip():

                    return finish(
                        "incomplete",
                        "The model returned no final answer."
                    )

                return finish(
                    "completed",
                    response.output_text
                )

            # Avoid executing tools if no model round
            # remains to consume their results.

            if round_number == self.max_rounds:

                return finish(
                    "incomplete",
                    "The agent reached its model-round limit."
                )

            for call in calls:

                if tool_calls >= self.max_tool_calls:

                    return finish(
                        "incomplete",
                        "The agent reached its tool-call limit."
                    )

                if perf_counter() >= deadline:

                    return finish(
                        "incomplete",
                        "The agent reached its execution deadline."
                    )

                tool_calls += 1

                tool_start = perf_counter()

                arguments = None

                try:

                    arguments = json.loads(
                        call.arguments
                    )

                    result = self.dispatcher.execute(
                        call.name,
                        arguments
                    )

                except json.JSONDecodeError:

                    result = {
                        "status": "error",
                        "message": "Invalid JSON arguments."
                    }

                tool_elapsed = (
                        perf_counter() - tool_start
                )

                trace.append({
                    "round": round_number,
                    "call_id": call.call_id,
                    "tool": call.name,
                    "arguments": arguments,
                    "result": result,
                    "execution_seconds": round(
                        tool_elapsed, 4
                    )
                })

                # Correlate the tool result with the
                # model's original function request.

                messages.append({
                    "type": "function_call_output",
                    "call_id": call.call_id,
                    "output": json.dumps(
                        result,
                        ensure_ascii=False
                    )
                })

        return finish(
            "incomplete",
            "The agent reached its execution limit."
        )
