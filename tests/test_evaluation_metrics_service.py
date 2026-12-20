
import unittest
import json

from services.evaluation_metrics_service import (
    EvaluationMetricsService,
)


class TestEvaluationMetricsService(
    unittest.TestCase
):

    def setUp(self):

        self.service = (
            EvaluationMetricsService()
        )

    def record(
            self,
            mode="A",
            scenario_id="E01",
            status="success",
            latency=2.0,
            tokens=100,
            api_calls=1,
            tool_calls=0,
    ):

        return {
            "mode": mode,
            "scenario_id": scenario_id,
            "trial": 1,
            "status": status,
            "metrics": {
                "elapsed_seconds": latency,
                "total_tokens": tokens,
                "api_calls": api_calls,
                "tool_calls": tool_calls,
            },
        }

    def summarize(self, records):

        return self.service.summarize(
            records
        )

    def test_total_execution_count(self):

        result = self.summarize([
            self.record(mode="A"),
            self.record(mode="B"),
            self.record(mode="C"),
        ])

        self.assertEqual(
            result["total_executions"], 3
        )

    def test_architecture_grouping(self):

        result = self.summarize([
            self.record(mode="A"),
            self.record(mode="A"),
            self.record(mode="B"),
        ])

        self.assertEqual(
            result["architectures"]["A"][
                "total_executions"
            ],
            2,
        )

        self.assertEqual(
            result["architectures"]["C"][
                "total_executions"
            ],
            0,
        )

    def test_success_rate(self):

        result = self.summarize([
            self.record(),
            self.record(status="error"),
        ])

        self.assertEqual(
            result["overall"][
                "execution_success_rate"
            ],
            50.0,
        )

    def test_status_counts(self):

        result = self.summarize([
            self.record(),
            self.record(status="refused"),
            self.record(status="incomplete"),
        ])

        self.assertEqual(
            result["overall"]["status_counts"],
            {
                "success": 1,
                "refused": 1,
                "incomplete": 1,
            },
        )

    def test_total_tokens(self):

        result = self.summarize([
            self.record(tokens=400),
            self.record(tokens=600),
        ])

        metric = result["overall"][
            "all_execution_metrics"
        ]["total_tokens"]

        self.assertEqual(
            metric["observed_total"], 1000
        )

    def test_missing_values_excluded(self):

        result = self.summarize([
            self.record(tokens=400),
            self.record(tokens=600),
            self.record(tokens=None),
        ])

        metric = result["overall"][
            "all_execution_metrics"
        ]["total_tokens"]

        self.assertEqual(
            metric["average"], 500
        )

        self.assertEqual(
            metric["measured_count"], 2
        )

        self.assertEqual(
            metric["missing_count"], 1
        )

    def test_measured_zero_preserved(self):

        result = self.summarize([
            self.record(tokens=0),
            self.record(tokens=100),
        ])

        metric = result["overall"][
            "all_execution_metrics"
        ]["total_tokens"]

        self.assertEqual(
            metric["average"], 50
        )

        self.assertEqual(
            metric["measured_count"], 2
        )

    def test_all_measurements_missing(self):

        result = self.summarize([
            self.record(tokens=None),
        ])

        metric = result["overall"][
            "all_execution_metrics"
        ]["total_tokens"]

        self.assertIsNone(
            metric["observed_total"]
        )

        self.assertIsNone(
            metric["average"]
        )

    def test_average_latency(self):

        result = self.summarize([
            self.record(latency=1.0),
            self.record(latency=3.0),
        ])

        metric = result["overall"][
            "all_execution_metrics"
        ]["elapsed_seconds"]

        self.assertEqual(
            metric["average"], 2.0
        )

    def test_median_latency(self):

        result = self.summarize([
            self.record(latency=1.0),
            self.record(latency=2.0),
            self.record(latency=10.0),
        ])

        metric = result["overall"][
            "all_execution_metrics"
        ]["elapsed_seconds"]

        self.assertEqual(
            metric["median"], 2.0
        )

    def test_p95_latency(self):

        records = [
            self.record(latency=float(i))
            for i in range(1, 21)
        ]

        result = self.summarize(records)

        metric = result["overall"][
            "all_execution_metrics"
        ]["elapsed_seconds"]

        self.assertEqual(
            metric["p95"], 19.0
        )

    def test_successful_latency_excludes_errors(self):

        result = self.summarize([
            self.record(latency=4.0),
            self.record(
                status="error",
                latency=0.1,
            ),
        ])

        metric = result["overall"][
            "successful_execution_metrics"
        ]["elapsed_seconds"]

        self.assertEqual(
            metric["average"], 4.0
        )

    def test_negative_measurements_excluded(self):

        result = self.summarize([
            self.record(tokens=-100),
        ])

        metric = result["overall"][
            "all_execution_metrics"
        ]["total_tokens"]

        self.assertEqual(
            metric["measured_count"], 0
        )

    def test_nonfinite_measurements_excluded(self):

        result = self.summarize([
            self.record(
                latency=float("nan")
            ),
            self.record(
                latency=float("inf")
            ),
        ])

        metric = result["overall"][
            "all_execution_metrics"
        ]["elapsed_seconds"]

        self.assertEqual(
            metric["measured_count"], 0
        )

    def test_boolean_measurements_excluded(self):

        result = self.summarize([
            self.record(tokens=True),
        ])

        metric = result["overall"][
            "all_execution_metrics"
        ]["total_tokens"]

        self.assertEqual(
            metric["measured_count"], 0
        )

    def test_empty_dataset(self):

        result = self.summarize([])

        self.assertEqual(
            result["total_executions"], 0
        )

        self.assertIsNone(
            result["overall"][
                "execution_success_rate"
            ]
        )

    def test_scenario_grouping(self):

        result = self.summarize([
            self.record(
                mode="A",
                scenario_id="E01",
            ),
            self.record(
                mode="B",
                scenario_id="E01",
            ),
        ])

        self.assertEqual(
            len(
                result["scenario_statuses"][
                    "E01"
                ]
            ),
            2,
        )

    def test_answer_quality_not_scored(self):

        result = self.summarize([
            self.record()
        ])

        self.assertFalse(
            result["answer_quality_scored"]
        )

    def test_json_serialization(self):

        result = self.summarize([
            self.record()
        ])

        encoded = json.dumps(
            result,
            allow_nan=False,
        )

        self.assertEqual(
            json.loads(encoded),
            result,
        )


if __name__ == "__main__":

    unittest.main()
