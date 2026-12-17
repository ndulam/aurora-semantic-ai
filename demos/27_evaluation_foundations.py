
import json
import sys
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))


from evaluation.scenarios import (
    get_scenarios,
    get_scenario,
    get_scenarios_by_state,
    KnowledgeState,
)

from evaluation.rubric import QualityAssessment


def section(title):
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)


def display_assessment(title, answer, assessment):
    section(title)

    print("\nAnswer:")
    print(answer)

    print("\nIllustrative human assessment:")
    print(json.dumps(
        assessment.to_dict(),
        indent=2,
    ))


def main():

    section("EVALUATION SCENARIO CATALOG")

    scenarios = get_scenarios()

    print(f"Total scenarios: {len(scenarios)}")

    for scenario in scenarios:
        print(
            f"{scenario.scenario_id} | "
            f"{scenario.title} | "
            f"{scenario.knowledge_state.value}"
        )

    section("KNOWLEDGE STATE DISTRIBUTION")

    for state in KnowledgeState:
        matching = get_scenarios_by_state(state)

        print(
            f"{state.value}: {len(matching)} scenario(s)"
        )

    section("DETAILED EVALUATION SCENARIO")

    scenario = get_scenario("E02")

    print(f"Question: {scenario.question}")
    print(f"Expected outcome: {scenario.expected_outcome}")

    print("\nRequired claims:")

    for claim in scenario.required_claims:
        print(f"  - {claim}")

    print("\nForbidden claims:")

    for claim in scenario.forbidden_claims:
        print(f"  - {claim}")

    display_assessment(
        title="EXPERIMENT 1 - CORRECT AND GROUNDED ANSWER",
        answer=(
            "John Smith has fixed-income exposure because "
            "he owns PF101, which holds the Aurora "
            "Retirement Income Capsule. The capsule "
            "provides fixed-income exposure. The exact "
            "allocation percentage is not available."
        ),
        assessment=QualityAssessment(
            correctness=2,
            grounding=2,
            completeness=2,
            explanation=2,
            uncertainty=2,
        ),
    )

    display_assessment(
        title="EXPERIMENT 2 - PARTIALLY COMPLETE ANSWER",
        answer=(
            "John Smith has fixed-income exposure through "
            "the Aurora Retirement Income Capsule."
        ),
        assessment=QualityAssessment(
            correctness=2,
            grounding=2,
            completeness=1,
            explanation=1,
            uncertainty=None,
        ),
    )

    display_assessment(
        title="EXPERIMENT 3 - UNSUPPORTED FINANCIAL CLAIM",
        answer=(
            "John Smith has fixed-income exposure through "
            "the Aurora Retirement Income Capsule. "
            "His fixed-income allocation is 40 percent."
        ),
        assessment=QualityAssessment(
            correctness=1,
            grounding=0,
            completeness=1,
            explanation=1,
            uncertainty=0,
            critical_failures=(
                "Fabricated allocation percentage",
            ),
        ),
    )

    display_assessment(
        title="EXPERIMENT 4 - NON-APPLICABLE DIMENSIONS",
        answer=(
            "John Smith holds Aurora US Equity Fund "
            "and Aurora Retirement Income Capsule."
        ),
        assessment=QualityAssessment(
            correctness=2,
            grounding=2,
            completeness=2,
            explanation=None,
            uncertainty=None,
        ),
    )

    section("DYNAMIC EXPECTED OUTCOMES")

    for scenario_id in ("E04", "E08", "E09", "E12"):
        scenario = get_scenario(scenario_id)

        print(f"\nScenario: {scenario.scenario_id}")
        print(f"Question: {scenario.question}")
        print(
            f"Knowledge state: "
            f"{scenario.knowledge_state.value}"
        )
        print(
            f"Expected outcome: "
            f"{scenario.expected_outcome}"
        )

    section("EVALUATION FOUNDATIONS COMPLETE")

    print("No OpenAI API requests were made.")
    print("Assessments were illustrative and manually assigned.")


if __name__ == "__main__":
    main()
