
import json
import tempfile
import unittest

from pathlib import Path

from services.evaluation_metrics_service import (
    EvaluationMetricsService,
)

from services.evaluation_results_repository import (
    EvaluationResultsRepository,
)


def make_execution(
        mode="A",
        status="success",
        tokens=100,
        elapsed=2.0,
):

    return {
        "mode": mode,
        "status": status,
        "metrics": {
            "total_tokens": tokens,
            "elapsed_seconds": elapsed,
            "api_calls": 1,
            "tool_calls": 0,
        },
    }


def make_dataset(executions=None):

    return {
        "run_id": "test-run-001",
        "execution_mode": "offline_mock",
        "executions": (
            executions
            if executions is not None
            else [
                make_execution("A"),
                make_execution("B"),
                make_execution("C"),
            ]
        ),
    }


class TestEvaluationMetricsService(unittest.TestCase):

    def setUp(self):

        self.service = EvaluationMetricsService()

    def summarize(self, executions):

        return self.service.summarize(
            make_dataset(executions)
        )

    def test_total_execution_count(self):

        result = self.service.summarize(
            make_dataset()
        )

        self.assertEqual(
            result["total_executions"], 3
        )

    def test_architecture_separation(self):

        result = self.service.summarize(
            make_dataset()
        )

        for mode in ("A", "B", "C"):

            self.assertEqual(
                result["architectures"][mode][
                    "total_executions"
                ],
                1,
            )

    def test_execution_success_rate(self):

        result = self.summarize([
            make_execution(),
            make_execution(status="error"),
        ])

        self.assertEqual(
            result["overall"][
                "execution_success_rate"
            ],
            50.0,
        )

    def test_status_counts(self):

        result = self.summarize([
            make_execution(),
            make_execution(status="refused"),
            make_execution(status="incomplete"),
        ])

        self.assertEqual(
            result["overall"]["status_counts"],
            {
                "success": 1,
                "refused": 1,
                "incomplete": 1,
            },
        )

    def test_missing_tokens_not_zero(self):

        result = self.summarize([
            make_execution(tokens=100),
            make_execution(tokens=None),
        ])

        metric = result["overall"][
            "all_execution_metrics"
        ]["total_tokens"]

        self.assertEqual(metric["average"], 100)
        self.assertEqual(metric["observed_count"], 1)
        self.assertEqual(
            metric["missing_or_invalid_count"], 1
        )

    def test_metric_coverage(self):

        result = self.summarize([
            make_execution(tokens=100),
            make_execution(tokens=200),
            make_execution(tokens=None),
        ])

        metric = result["overall"][
            "all_execution_metrics"
        ]["total_tokens"]

        self.assertEqual(
            metric["coverage_percentage"],
            66.67,
        )

    def test_all_missing_metrics(self):

        result = self.summarize([
            make_execution(tokens=None),
        ])

        metric = result["overall"][
            "all_execution_metrics"
        ]["total_tokens"]

        self.assertIsNone(metric["average"])
        self.assertIsNone(metric["sum"])
        self.assertIsNone(metric["p95"])

    def test_zero_is_valid_measurement(self):

        result = self.summarize([
            make_execution(tokens=0),
        ])

        metric = result["overall"][
            "all_execution_metrics"
        ]["total_tokens"]

        self.assertEqual(metric["average"], 0)
        self.assertEqual(metric["observed_count"], 1)

    def test_invalid_metrics_excluded(self):

        result = self.summarize([
            make_execution(tokens=-1),
            make_execution(tokens=True),
            make_execution(tokens="100"),
            make_execution(tokens=float("nan")),
            make_execution(tokens=float("inf")),
            make_execution(tokens=200),
        ])

        metric = result["overall"][
            "all_execution_metrics"
        ]["total_tokens"]

        self.assertEqual(metric["observed_count"], 1)
        self.assertEqual(metric["average"], 200)

    def test_average_latency(self):

        result = self.summarize([
            make_execution(elapsed=2),
            make_execution(elapsed=4),
        ])

        metric = result["overall"][
            "all_execution_metrics"
        ]["elapsed_seconds"]

        self.assertEqual(metric["average"], 3)

    def test_median_latency(self):

        result = self.summarize([
            make_execution(elapsed=1),
            make_execution(elapsed=2),
            make_execution(elapsed=9),
        ])

        metric = result["overall"][
            "all_execution_metrics"
        ]["elapsed_seconds"]

        self.assertEqual(metric["median"], 2)

    def test_p95_latency(self):

        result = self.summarize([
            make_execution(elapsed=value)
            for value in range(1, 21)
        ])

        metric = result["overall"][
            "all_execution_metrics"
        ]["elapsed_seconds"]

        self.assertEqual(metric["p95"], 19)

    def test_successful_latency_isolated(self):

        result = self.summarize([
            make_execution(elapsed=5),
            make_execution(
                status="error",
                elapsed=1,
            ),
        ])

        overall = result["overall"]

        self.assertEqual(
            overall["all_execution_metrics"][
                "elapsed_seconds"
            ]["average"],
            3,
        )

        self.assertEqual(
            overall["successful_execution_metrics"][
                "elapsed_seconds"
            ]["average"],
            5,
        )

    def test_api_requests_aggregated(self):

        result = self.service.summarize(
            make_dataset()
        )

        self.assertEqual(
            result["overall"][
                "all_execution_metrics"
            ]["api_calls"]["sum"],
            3,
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

    def test_invalid_architecture(self):

        with self.assertRaises(ValueError):

            self.summarize([
                make_execution(mode="D"),
            ])

    def test_answer_quality_not_evaluated(self):

        result = self.service.summarize(
            make_dataset()
        )

        self.assertFalse(
            result["answer_quality_evaluated"]
        )


class TestEvaluationResultsRepository(unittest.TestCase):

    def setUp(self):

        self.temporary_dir = (
            tempfile.TemporaryDirectory()
        )

        self.addCleanup(
            self.temporary_dir.cleanup
        )

        self.repository = (
            EvaluationResultsRepository(
                self.temporary_dir.name
            )
        )

        self.dataset = make_dataset()

        self.metrics = (
            EvaluationMetricsService()
            .summarize(self.dataset)
        )

    def save(self):

        return self.repository.save(
            self.dataset,
            self.metrics,
        )

    def test_save_creates_file(self):

        path = self.save()

        self.assertTrue(path.exists())

    def test_dataset_round_trip(self):

        self.save()

        restored = self.repository.load(
            self.dataset["run_id"]
        )

        self.assertEqual(
            restored["dataset"],
            self.dataset,
        )

    def test_metrics_round_trip(self):

        self.save()

        restored = self.repository.load(
            self.dataset["run_id"]
        )

        self.assertEqual(
            restored["metrics"],
            self.metrics,
        )

    def test_duplicate_run_rejected(self):

        self.save()

        with self.assertRaises(FileExistsError):

            self.save()

    def test_checksum_verification(self):

        path = self.save()

        record = json.loads(
            path.read_text(encoding="utf-8")
        )

        record["payload"]["dataset"][
            "executions"
        ][0]["metrics"]["total_tokens"] = 9999

        path.write_text(
            json.dumps(record),
            encoding="utf-8",
        )

        with self.assertRaises(ValueError):

            self.repository.load(
                self.dataset["run_id"]
            )

    def test_list_runs(self):

        self.save()

        runs = self.repository.list_runs()

        self.assertEqual(len(runs), 1)

        self.assertEqual(
            runs[0]["run_id"],
            self.dataset["run_id"],
        )

    def test_multiple_runs_preserved(self):

        self.save()

        self.dataset["run_id"] = "test-run-002"

        self.metrics = (
            EvaluationMetricsService()
            .summarize(self.dataset)
        )

        self.save()

        self.assertEqual(
            len(self.repository.list_runs()),
            2,
        )

    def test_unknown_run(self):

        with self.assertRaises(FileNotFoundError):

            self.repository.load(
                "unknown-run"
            )

    def test_invalid_run_id(self):

        with self.assertRaises(ValueError):

            self.repository.load(
                "../invalid"
            )

    def test_mismatched_metrics_identity(self):

        self.metrics["run_id"] = "different-run"

        with self.assertRaises(ValueError):

            self.save()

    def test_no_temporary_files_remaining(self):

        self.save()

        remaining = list(
            Path(self.temporary_dir.name)
            .glob("*.tmp")
        )

        self.assertEqual(remaining, [])

    def test_non_serializable_dataset_rejected(self):

        self.dataset["invalid"] = object()

        with self.assertRaises(TypeError):

            self.save()

        self.assertEqual(
            self.repository.list_runs(),
            [],
        )


if __name__ == "__main__":
    unittest.main()
