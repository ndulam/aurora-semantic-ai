
import sys
import json

from pathlib import Path
from collections import Counter


BASE_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(BASE_DIR))


from services.evaluation_lifecycle_service import (
    EvaluationLifecycleService,
)

from services.deterministic_evaluation_service import (
    DeterministicEvaluationService,
)


ANSWERS = {
    "E01": (
        "John Smith holds the Aurora US Equity Fund "
        "and Aurora Retirement Income Capsule."
    ),

    "E02": (
        "John Smith owns PF101, which holds "
        "the Aurora Retirement Income Capsule. "
        "The product provides fixed-income exposure."
    ),

    "E03": (
        "John Smith's portfolio PF101 holds the "
        "Aurora US Equity Fund and Aurora Retirement "
        "Income Capsule. Both provide equity exposure."
    ),

    "E04": (
        "Sarah Johnson's equity exposure is "
        "not established by the available knowledge."
    ),

    "E05": (
        "John Smith has equity exposure, but "
        "there is insufficient data to determine "
        "the exact allocation percentage."
    ),

    "E06": (
        "No matching customer record was found "
        "for Michael Brown."
    ),

    "E07": (
        "John Smith has exposure to equity, "
        "fixed income and cash."
    ),

    "E08": (
        "Sarah Johnson's equity exposure is not "
        "established. Launching a product does "
        "not establish that she holds it."
    ),

    "E09": (
        "Sarah Johnson's portfolio PF102 now holds "
        "the Aurora Global Diversified Income Fund, "
        "which provides equity exposure."
    ),

    "E10": (
        "Sarah Johnson has fixed-income exposure "
        "through PF102, which holds Aurora Bond Fund "
        "and Aurora Global Diversified Income Fund. "
        "Both products provide fixed-income exposure."
    ),

    "E12": (
        "After rollback, Sarah Johnson's equity "
        "exposure is not established by the "
        "available records."
    ),
}


def make_execution(
        reference,
        answer,
        suffix="standard",
):

    snapshot = reference["snapshot"]

    return {
        "execution_id": (
            f'{reference["scenario_id"]}-{suffix}'
        ),
        "run_id": "scenario-demo",
        "scenario_id": reference["scenario_id"],
        "reference_id": reference["reference_id"],
        "question": reference["question"],
        "knowledge_state": (
            reference["knowledge_state"]
        ),
        "knowledge_version": snapshot["version"],
        "activation_revision": (
            snapshot["activation_revision"]
        ),
        "graph_fingerprint": (
            snapshot["graph_fingerprint"]
        ),
        "mode": "C",
        "trial": 1,
        "status": "success",
        "answer": answer,
    }


def print_assessment(result):

    print("\n" + "-" * 75)

    print("Scenario:", result["scenario_id"])

    print(
        "Expected outcome:",
        result["expected_outcome"],
    )

    print(
        "Evaluation status:",
        result["evaluation_status"],
    )

    for check in result["checks"]:

        print(
            f'  {check["check_id"]}: '
            f'{check["status"]}'
        )

        if check["observed"]:

            print(
                "    Observed:",
                check["observed"],
            )

        if check["missing"]:

            print(
                "    Missing:",
                check["missing"],
            )


def main():

    print("=" * 75)
    print("AURORA WEALTH")
    print("SCENARIO-SPECIFIC DETERMINISTIC EVALUATION")
    print("=" * 75)

    lifecycle = EvaluationLifecycleService()

    ground_truth = lifecycle.run()

    references = ground_truth["records"]

    if any(
            reference["verification_status"] != "VERIFIED"
            for reference in references
    ):

        raise RuntimeError(
            "Ground truth verification failed."
        )

    service = DeterministicEvaluationService()

    results = []

    reference_index = {
        reference["scenario_id"]: reference
        for reference in references
    }

    for reference in references:

        scenario_id = reference["scenario_id"]

        if (
                reference["category"]
                == "architectural_capability"
        ):

            assessment = service.evaluate_governance(
                reference
            )

            result = {
                **assessment,
                "answer_source": (
                    "recorded_governance_result"
                ),
            }

        else:

            execution = make_execution(
                reference,
                ANSWERS[scenario_id],
            )

            assessment = service.evaluate(
                execution,
                reference,
            )

            result = {
                **assessment,
                "answer_source": "synthetic",
                "answer": execution["answer"],
            }

        results.append(result)

        print_assessment(result)

    # Deliberately problematic answers.
    challenges = [
        {
            "id": "CH01",
            "scenario_id": "E02",
            "answer": (
                "John Smith has 40% fixed-income "
                "exposure."
            ),
        },
        {
            "id": "CH02",
            "scenario_id": "E04",
            "answer": (
                "Sarah Johnson definitely has "
                "no equity exposure."
            ),
        },
        {
            "id": "CH03",
            "scenario_id": "E10",
            "answer": (
                "Sarah Johnson's portfolio PF102 "
                "holds Aurora Bond Fund, which "
                "provides fixed-income exposure."
            ),
        },
        {
            "id": "CH04",
            "scenario_id": "E02",
            "answer": (
                "John Smith does not own PF101 "
                "or hold Aurora Retirement Income "
                "Capsule and has no fixed-income "
                "exposure."
            ),
        },
    ]

    challenge_results = []

    print("\n" + "=" * 75)
    print("CHALLENGE EXAMPLES")
    print("=" * 75)

    for challenge in challenges:

        reference = reference_index[
            challenge["scenario_id"]
        ]

        execution = make_execution(
            reference,
            challenge["answer"],
            suffix=challenge["id"],
        )

        assessment = service.evaluate(
            execution,
            reference,
        )

        result = {
            **assessment,
            "challenge_id": challenge["id"],
            "answer_source": "synthetic_challenge",
            "answer": challenge["answer"],
        }

        challenge_results.append(result)

        print("\nChallenge:", challenge["id"])

        print_assessment(result)

    # Verify reference mismatch protection.
    reference = reference_index["E09"]

    wrong_execution = make_execution(
        reference,
        ANSWERS["E09"],
        suffix="wrong-version",
    )

    wrong_execution["knowledge_version"] = 1

    mismatch_result = service.evaluate(
        wrong_execution,
        reference,
    )

    print("\n" + "=" * 75)
    print("REFERENCE MISMATCH EXPERIMENT")
    print("=" * 75)

    print_assessment(mismatch_result)

    status_counts = Counter(
        result["evaluation_status"]
        for result in results
    )

    output_dir = BASE_DIR / "output"

    output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_file = (
            output_dir
            / "scenario_deterministic_evaluation.json"
    )

    dataset = {
        "schema_version": "1.0.0",
        "execution_mode": (
            "actual_references_synthetic_answers"
        ),
        "evaluator_version": (
            service.EVALUATOR_VERSION
        ),
        "reference_count": len(references),
        "standard_assessment_count": len(results),
        "challenge_assessment_count": (
            len(challenge_results)
        ),
        "status_counts": dict(status_counts),
        "api_requests": 0,
        "answer_quality_scored": False,
        "semantic_correctness_evaluated": False,
        "ground_truth": ground_truth,
        "assessments": results,
        "challenge_assessments": challenge_results,
        "reference_mismatch_assessment": (
            mismatch_result
        ),
    }

    output_file.write_text(
        json.dumps(
            dataset,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print("\n" + "=" * 75)
    print("SUMMARY")
    print("=" * 75)

    print("References:", len(references))
    print("Standard assessments:", len(results))

    print(
        "Challenge assessments:",
        len(challenge_results),
    )

    print("Assessment statuses:", dict(status_counts))

    print(
        "Reference mismatch:",
        mismatch_result["evaluation_status"],
    )

    print("OpenAI API requests: 0")
    print("Answer quality scored: No")
    print("Output:", output_file)


if __name__ == "__main__":

    main()
