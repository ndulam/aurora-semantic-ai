from collections.abc import Mapping
from time import perf_counter


class AssistantService:

    def __init__(self, agent_runner):
        if not callable(agent_runner):
            raise TypeError("agent_runner must be callable.")

        self.agent_runner = agent_runner

    @staticmethod
    def _error_result(message, elapsed=0):

        return {
            "status": "error",
            "answer": message,
            "tool_trace": [],
            "metrics": {
                "latency_seconds": round(elapsed, 4),
                "input_tokens": None,
                "output_tokens": None,
                "total_tokens": None,
                "tool_calls": None,
            },
        }

    def ask(self, question, history=None):

        if not isinstance(question, str):
            return self._error_result(
                "Question must be a string."
            )

        question = question.strip()

        if not question:
            return self._error_result(
                "Please enter a business question."
            )

        start = perf_counter()

        try:

            raw = self.agent_runner(
                question,
                history or [],
                )

            if not isinstance(raw, Mapping):
                raise TypeError(
                    "Agent response must be a mapping."
                )

            trace = raw.get("tool_trace", [])

            if not isinstance(trace, list):
                raise TypeError(
                    "Tool trace must be a list."
                )

            metrics = raw.get("metrics") or {}

            if not isinstance(metrics, Mapping):
                raise TypeError(
                    "Metrics must be a mapping."
                )

            status = raw.get("status")

            if status not in {
                "success",
                "error",
                "incomplete",
                "completed",
                "refused"
            }:
                raise ValueError(
                    "Unsupported agent response status."
                )

            answer = raw.get("answer", "")

            if not isinstance(answer, str):
                raise TypeError(
                    "Agent answer must be a string."
                )

            if not answer.strip():

                if status in {"success", "completed"}:
                    status = "incomplete"

                answer = (
                    "The agent did not produce "
                    "a complete answer."
                )

            elapsed = perf_counter() - start

            return {
                "status": status,
                "answer": answer,
                "tool_trace": trace,
                "metrics": {
                    "latency_seconds": round(
                        elapsed, 4
                    ),
                    "input_tokens": metrics.get(
                        "input_tokens"
                    ),
                    "output_tokens": metrics.get(
                        "output_tokens"
                    ),
                    "total_tokens": metrics.get(
                        "total_tokens"
                    ),
                    "tool_calls": len(trace),
                },
            }

        except Exception:

            # Do not expose API credentials,
            # raw exceptions or internal details
            # through the user interface.

            return self._error_result(
                "The AI assistant could not complete "
                "the request. Check the agent "
                "configuration and try again.",
                perf_counter() - start,
                )