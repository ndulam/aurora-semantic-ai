
from time import perf_counter
from copy import deepcopy


class EvaluationExecutionService:

    ARCHITECTURES = {
        "A": "standalone_llm",
        "B": "context_augmented_llm",
        "C": "semantic_agent",
    }

    METRIC_FIELDS = (
        "api_calls",
        "tool_calls",
        "input_tokens",
        "output_tokens",
        "total_tokens",
        "elapsed_seconds",
    )

    def __init__(self, comparison_service):

        self.comparison_service = comparison_service

    @staticmethod
    def normalize_status(status):

        mapping = {
            "completed": "success",
            "success": "success",
            "error": "error",
            "failed": "error",
            "refused": "refused",
            "incomplete": "incomplete",
            "cancelled": "error",
            "pending": "incomplete",
            "queued": "incomplete",
            "in_progress": "incomplete",
        }

        return mapping.get(status, "error")

    def _execute_architecture(
            self,
            mode,
            question,
            customer_id,
    ):

        if mode == "A":

            return self.comparison_service.run_mode_a(
                question
            )

        if mode == "B":

            return self.comparison_service.run_mode_b(
                question,
                customer_id,
            )

        if mode == "C":

            return self.comparison_service.run_mode_c(
                question
            )

        raise ValueError(
            f"Unsupported architecture mode: {mode}"
        )

    def execute(
            self,
            mode,
            question,
            customer_id=None,
    ):

        if mode not in self.ARCHITECTURES:

            raise ValueError(
                f"Unsupported architecture mode: {mode}"
            )

        if (
                not isinstance(question, str)
                or not question.strip()
        ):

            raise ValueError(
                "Question must be a non-empty string."
            )

        question = question.strip()

        start = perf_counter()

        try:

            raw = self._execute_architecture(
                mode,
                question,
                customer_id,
            )

            if not isinstance(raw, dict):

                raise TypeError(
                    "Execution result must be a dictionary."
                )

            raw_status = raw.get("status")

            status = self.normalize_status(
                raw_status
            )

            answer = raw.get("answer") or ""

            if not isinstance(answer, str):

                raise TypeError(
                    "Answer must be a string."
                )

            if (
                    status == "success"
                    and not answer.strip()
            ):

                status = "incomplete"

            raw_metrics = raw.get("metrics") or {}

            metrics = {
                field: raw_metrics.get(field)
                for field in self.METRIC_FIELDS
            }

            metrics["reported_elapsed_seconds"] = (
                metrics["elapsed_seconds"]
            )

            result = {
                "mode": mode,
                "architecture": self.ARCHITECTURES[mode],
                "question": question,
                "status": status,
                "raw_status": raw_status,
                "answer": answer,
                "model": raw.get("model"),
                "context": deepcopy(
                    raw.get("context")
                ),
                "tool_trace": deepcopy(
                    raw.get("tool_trace") or []
                ),
                "metrics": metrics,
                "error_type": raw.get("error_type"),
            }

        except Exception as error:

            result = {
                "mode": mode,
                "architecture": self.ARCHITECTURES[mode],
                "question": question,
                "status": "error",
                "raw_status": None,
                "answer": "",
                "model": None,
                "context": None,
                "tool_trace": [],
                "metrics": {
                    field: None
                    for field in self.METRIC_FIELDS
                },
                "error_type": type(error).__name__,
            }

            result["metrics"][
                "reported_elapsed_seconds"
            ] = None

        result["metrics"]["elapsed_seconds"] = round(
            perf_counter() - start,
            6,
            )

        return result

    def execute_all(
            self,
            question,
            customer_id=None,
    ):

        return [
            self.execute(
                mode=mode,
                question=question,
                customer_id=customer_id,
            )
            for mode in self.ARCHITECTURES
        ]
