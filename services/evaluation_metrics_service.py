

import math

from collections import Counter
from statistics import mean, median


class EvaluationMetricsService:

    ARCHITECTURES = {
        "A": "standalone_llm",
        "B": "context_augmented_llm",
        "C": "semantic_agent",
    }

    MODES = ("A", "B", "C")

    METRIC_FIELDS = (
        "elapsed_seconds",
        "input_tokens",
        "output_tokens",
        "total_tokens",
        "api_calls",
        "tool_calls",
    )

    @staticmethod
    def _valid_number(value):

        return (
                type(value) in (int, float)
                and math.isfinite(value)
                and value >= 0
        )

    @staticmethod
    def _percentile(values, percentile):

        if not values:
            return None

        ordered = sorted(values)

        index = max(
            0,
            math.ceil(
                percentile * len(ordered)
            ) - 1,
            )

        return ordered[index]

    @staticmethod
    def _normalize_input(data):
        """
        Support both evaluation contracts.

        Lab 6.8.3.5:
            summarize(executions)

        Lab 6.8.3.6:
            summarize(dataset)
        """

        if isinstance(data, list):

            return {
                "run_id": None,
                "execution_mode": None,
                "executions": data,
            }

        if isinstance(data, dict):

            executions = data.get("executions")

            if not isinstance(executions, list):

                raise ValueError(
                    "Dataset must contain an executions list."
                )

            return data

        raise TypeError(
            "Expected an evaluation dataset "
            "or a list of execution records."
        )

    def _summarize_metric(
            self,
            executions,
            field,
    ):

        values = []

        for execution in executions:

            metrics = execution.get("metrics") or {}

            value = metrics.get(field)

            if self._valid_number(value):

                values.append(value)

        observed = len(values)
        total = len(executions)
        missing = total - observed

        observed_total = (
            round(sum(values), 6)
            if values else None
        )

        coverage = (
            round(observed / total * 100, 2)
            if total else None
        )

        return {
            # Original Lab 6.8.3.5 fields
            "measured_count": observed,
            "missing_count": missing,
            "observed_total": observed_total,

            # Lab 6.8.3.6 fields
            "observed_count": observed,
            "missing_or_invalid_count": missing,
            "coverage_percentage": coverage,
            "sum": observed_total,

            # Shared statistical fields
            "average": (
                round(mean(values), 6)
                if values else None
            ),
            "median": (
                round(median(values), 6)
                if values else None
            ),
            "minimum": (
                min(values)
                if values else None
            ),
            "maximum": (
                max(values)
                if values else None
            ),
            "p95": self._percentile(
                values, 0.95
            ),
        }

    def _summarize_executions(
            self,
            executions,
    ):

        total = len(executions)

        successful = [
            execution
            for execution in executions
            if execution.get("status") == "success"
        ]

        status_counts = Counter(
            execution.get("status", "unknown")
            for execution in executions
        )

        return {
            "total_executions": total,

            "successful_executions": len(
                successful
            ),

            "unsuccessful_executions": (
                    total - len(successful)
            ),

            "execution_success_rate": (
                round(
                    len(successful) / total * 100,
                    2,
                    )
                if total else None
            ),

            "status_counts": dict(status_counts),

            "all_execution_metrics": {
                field: self._summarize_metric(
                    executions,
                    field,
                )
                for field in self.METRIC_FIELDS
            },

            "successful_execution_metrics": {
                field: self._summarize_metric(
                    successful,
                    field,
                )
                for field in self.METRIC_FIELDS
            },
        }

    @staticmethod
    def _build_scenario_statuses(executions):

        scenario_statuses = {}

        for execution in executions:

            scenario_id = execution.get(
                "scenario_id"
            )

            # Persistence tests may use minimal
            # execution records without scenario IDs.
            if scenario_id is None:
                continue

            if scenario_id not in scenario_statuses:

                scenario_statuses[scenario_id] = []

            scenario_statuses[scenario_id].append({
                "mode": execution["mode"],
                "trial": execution.get("trial", 1),
                "status": execution.get(
                    "status", "unknown"
                ),
            })

        return scenario_statuses

    def summarize(self, dataset):

        dataset = self._normalize_input(dataset)

        executions = dataset["executions"]

        for execution in executions:

            if not isinstance(execution, dict):

                raise ValueError(
                    "Execution records must be dictionaries."
                )

            if (
                    execution.get("mode")
                    not in self.ARCHITECTURES
            ):

                raise ValueError(
                    "Unsupported execution architecture."
                )

        architecture_metrics = {}

        for mode, architecture in (
                self.ARCHITECTURES.items()
        ):

            selected = [
                execution
                for execution in executions
                if execution["mode"] == mode
            ]

            architecture_metrics[mode] = {
                "architecture": architecture,
                **self._summarize_executions(
                    selected
                ),
            }

        return {
            "run_id": dataset.get("run_id"),

            "execution_mode": dataset.get(
                "execution_mode"
            ),

            "total_executions": len(executions),

            "overall": self._summarize_executions(
                executions
            ),

            "architectures": architecture_metrics,

            "scenario_statuses": (
                self._build_scenario_statuses(
                    executions
                )
            ),

            "percentile_method": "nearest_rank",

            # Preserve both public field names.
            "answer_quality_scored": False,
            "answer_quality_evaluated": False,
        }

#
# import math
#
# from collections import Counter
# from statistics import mean, median
#
#
# class EvaluationMetricsService:
#
#     MODES = ("A", "B", "C")
#
#     METRIC_FIELDS = (
#         "elapsed_seconds",
#         "input_tokens",
#         "output_tokens",
#         "total_tokens",
#         "api_calls",
#         "tool_calls",
#     )
#
#     @staticmethod
#     def _valid_measurement(value):
#
#         return (
#                 type(value) in (int, float)
#                 and math.isfinite(value)
#                 and value >= 0
#         )
#
#     @staticmethod
#     def _percentile(values, percentile):
#
#         if not values:
#             return None
#
#         ordered = sorted(values)
#
#         index = max(
#             0,
#             math.ceil(
#                 percentile * len(ordered)
#             ) - 1,
#             )
#
#         return ordered[index]
#
#     def _summarize_metric(
#             self,
#             records,
#             field,
#     ):
#
#         values = []
#
#         for record in records:
#
#             value = record.get(
#                 "metrics", {}
#             ).get(field)
#
#             if self._valid_measurement(value):
#
#                 values.append(value)
#
#         measured = len(values)
#
#         return {
#             "measured_count": measured,
#             "missing_count": (
#                     len(records) - measured
#             ),
#             "observed_total": (
#                 round(sum(values), 6)
#                 if values else None
#             ),
#             "average": (
#                 round(mean(values), 6)
#                 if values else None
#             ),
#             "median": (
#                 round(median(values), 6)
#                 if values else None
#             ),
#             "minimum": (
#                 min(values)
#                 if values else None
#             ),
#             "maximum": (
#                 max(values)
#                 if values else None
#             ),
#             "p95": self._percentile(
#                 values, 0.95
#             ),
#         }
#
#     def _summarize_architecture(
#             self,
#             records,
#     ):
#
#         statuses = Counter(
#             record["status"]
#             for record in records
#         )
#
#         successful = [
#             record
#             for record in records
#             if record["status"] == "success"
#         ]
#
#         total = len(records)
#
#         return {
#             "total_executions": total,
#             "successful_executions": len(
#                 successful
#             ),
#             "unsuccessful_executions": (
#                     total - len(successful)
#             ),
#             "execution_success_rate": (
#                 round(
#                     len(successful)
#                     / total * 100,
#                     2,
#                     )
#                 if total else None
#             ),
#             "status_counts": dict(statuses),
#             "all_execution_metrics": {
#                 field: self._summarize_metric(
#                     records,
#                     field,
#                 )
#                 for field in self.METRIC_FIELDS
#             },
#             "successful_execution_metrics": {
#                 field: self._summarize_metric(
#                     successful,
#                     field,
#                 )
#                 for field in self.METRIC_FIELDS
#             },
#         }
#
#     def summarize(self, executions):
#
#         architectures = {}
#
#         for mode in self.MODES:
#
#             records = [
#                 record
#                 for record in executions
#                 if record["mode"] == mode
#             ]
#
#             architectures[mode] = (
#                 self._summarize_architecture(
#                     records
#                 )
#             )
#
#         scenario_statuses = {}
#
#         for record in executions:
#
#             scenario_id = record[
#                 "scenario_id"
#             ]
#
#             if scenario_id not in scenario_statuses:
#
#                 scenario_statuses[
#                     scenario_id
#                 ] = []
#
#             scenario_statuses[
#                 scenario_id
#             ].append({
#                 "mode": record["mode"],
#                 "trial": record.get("trial", 1),
#                 "status": record["status"],
#             })
#
#         return {
#             "total_executions": len(
#                 executions
#             ),
#             "overall": (
#                 self._summarize_architecture(
#                     executions
#                 )
#             ),
#             "architectures": architectures,
#             "scenario_statuses": (
#                 scenario_statuses
#             ),
#             "answer_quality_scored": False,
#         }
