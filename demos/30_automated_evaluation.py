
import sys
import json

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(BASE_DIR))


from services.automated_evaluation_service import (
    AutomatedEvaluationService,
)

from services.asserted_context_service import (
    AssertedContextService,
)


class MockComparisonService:

    def __init__(self, knowledge_service):

        self.knowledge_service = knowledge_service

        self.context_service = AssertedContextService(
            knowledge_service
        )

    @staticmethod
    def result(
            mode,
            question,
            context=None,
    ):

        return {
            "mode": mode,
            "question": question,
            "status": "success",
            "answer": (
                f"Simulated response for Mode {mode}. "
                "Not an evaluated business answer."
            ),
            "model": "mock-model",
            "context": context,
            "tool_trace": [],
            "metrics": {
                "api_calls": 0,
                "tool_calls": 0,
                "input_tokens": None,
                "output_tokens": None,
                "total_tokens": None,
                "elapsed_seconds": None,
            },
        }

    def run_mode_a(self, question):

        return self.result(
            "A", question
        )

    def run_mode_b(
            self,
            question,
            customer_id,
    ):

        context = (
            self.context_service
            .get_customer_context(customer_id)
        )

        return self.result(
            "B",
            question,
            context,
        )

    def run_mode_c(self, question):

        return self.result(
            "C", question
        )


def main():

    print("=" * 75)
    print("AURORA WEALTH")
    print("AUTOMATED EVALUATION ENGINE")
    print("OFFLINE ORCHESTRATION DEMONSTRATION")
    print("=" * 75)

    evaluator = AutomatedEvaluationService(
        comparison_factory=MockComparisonService,
        trials=1,
        execution_mode="offline_mock",
    )

    dataset = evaluator.run()

    print("\nEXPERIMENT 1: KNOWLEDGE LIFECYCLE")

    for event in dataset[
        "ground_truth"
    ]["lifecycle_events"]:

        print(
            f'{event["action"]:18} '
            f'{event["knowledge_state"]:20} '
            f'V{event["version"]} '
            f'R{event["activation_revision"]}'
        )

    print("\nEXPERIMENT 2: EXECUTION COVERAGE")

    for mode, summary in dataset[
        "architecture_summary"
    ].items():

        print(
            f'Mode {mode}: '
            f'{summary["total_executions"]} executions'
        )

    print("\nEXPERIMENT 3: SNAPSHOT-AWARE EXECUTION")

    for record in dataset["executions"]:

        if record["scenario_id"] not in {
            "E04", "E08", "E09", "E12"
        }:

            continue

        print(
            f'{record["scenario_id"]} | '
            f'Mode {record["mode"]} | '
            f'{record["knowledge_state"]:20} | '
            f'V{record["knowledge_version"]} '
            f'R{record["activation_revision"]} | '
            f'{record["status"]}'
        )

    print("\nEXPERIMENT 4: ASSERTED CONTEXT EVOLUTION")

    for record in dataset["executions"]:

        if (
                record["mode"] != "B"
                or record["scenario_id"] not in {
            "E04", "E08", "E09", "E12"
        }
        ):

            continue

        products = [
            product["product_name"]
            for portfolio in record[
                "context"
            ]["portfolios"]
            for product in portfolio["held_products"]
        ]

        print(
            f'{record["scenario_id"]}: '
            f'{products}'
        )

    print("\nEXPERIMENT 5: GOVERNANCE ISOLATION")

    governance = next(
        record
        for record in dataset[
            "ground_truth"
        ]["records"]
        if record["scenario_id"] == "E11"
    )

    print(
        "Governance outcome:",
        governance["observed_outcome"],
    )

    print(
        "E11 AI executions:",
        sum(
            record["scenario_id"] == "E11"
            for record in dataset["executions"]
        ),
    )

    output_dir = BASE_DIR / "output"

    output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_file = (
            output_dir
            / "automated_evaluation_mock.json"
    )

    output_file.write_text(
        json.dumps(
            dataset,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print("\n" + "=" * 75)
    print("FINAL SUMMARY")
    print("=" * 75)

    print(
        "Ground truth references:",
        dataset["ground_truth"]["total_references"],
    )

    print(
        "Verified references:",
        dataset["ground_truth"]["verified_references"],
    )

    print(
        "Total AI executions:",
        dataset["total_executions"],
    )

    print(
        "Successful mock executions:",
        sum(
            record["status"] == "success"
            for record in dataset["executions"]
        ),
    )

    print(
        "OpenAI API requests:",
        sum(
            record["metrics"]["api_calls"]
            for record in dataset["executions"]
        ),
    )

    print("Answer quality scoring: NOT PERFORMED")
    print("Dataset:", output_file)


if __name__ == "__main__":

    main()
