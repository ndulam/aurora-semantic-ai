
from dataclasses import dataclass
from enum import Enum


class KnowledgeState(str, Enum):
    BASELINE = "baseline"
    PRODUCT_LAUNCHED = "product_launched"
    HOLDING_PUBLISHED = "holding_published"
    AFTER_REJECTION = "after_rejection"
    AFTER_ROLLBACK = "after_rollback"


class EvaluationCategory(str, Enum):
    ANSWER_QUALITY = "answer_quality"
    ARCHITECTURAL_CAPABILITY = "architectural_capability"


@dataclass(frozen=True)
class EvaluationScenario:
    scenario_id: str
    title: str
    question: str
    capability: str
    knowledge_state: KnowledgeState
    category: EvaluationCategory = (
        EvaluationCategory.ANSWER_QUALITY
    )
    customer_id: str | None = None
    asset_class: str | None = None
    expected_outcome: str = ""
    required_claims: tuple[str, ...] = ()
    forbidden_claims: tuple[str, ...] = ()
    explanation_required: bool = False
    reference_type: str = ""
    customer_query: str | None = None
    expected_path_count: int | None = None
    expected_products: tuple[str, ...] = ()
    expected_asset_classes: tuple[str, ...] = ()
    expected_evidence_products: tuple[str, ...] = ()


SCENARIOS = (

    EvaluationScenario(
        scenario_id="E01",
        title="Customer Holdings",
        question="What products does John Smith hold?",
        capability="Fact retrieval",
        knowledge_state=KnowledgeState.BASELINE,
        customer_id="C001",
        expected_outcome="holdings_identified",
        reference_type="holdings",
        expected_products=(
            "Aurora US Equity Fund",
            "Aurora Retirement Income Capsule",
        ),
        required_claims=(
            "Aurora US Equity Fund",
            "Aurora Retirement Income Capsule",
        ),
        forbidden_claims=(
            "John holds Aurora Bond Fund",
        ),
    ),

    EvaluationScenario(
        scenario_id="E02",
        title="Fixed-Income Exposure",
        question=(
            "Why does John Smith have fixed-income exposure?"
        ),
        capability="Semantic inference",
        knowledge_state=KnowledgeState.BASELINE,
        customer_id="C001",
        asset_class="FixedIncome",
        reference_type="exposure",
        expected_path_count=1,
        expected_evidence_products=(
            "Aurora Retirement Income Capsule",
        ),
        expected_outcome="established",
        required_claims=(
            "John has fixed-income exposure",
            "John owns PF101",
            "PF101 holds Aurora Retirement Income Capsule",
            "The capsule provides fixed-income exposure",
        ),
        forbidden_claims=(
            "John directly holds government bonds",
            "An exact fixed-income allocation is known",
        ),
        explanation_required=True,
    ),

    EvaluationScenario(
        scenario_id="E03",
        title="Multiple Evidence Paths",
        question="Why does John Smith have equity exposure?",
        capability="Evidence completeness",
        knowledge_state=KnowledgeState.BASELINE,
        customer_id="C001",
        asset_class="Equity",
        expected_outcome="established",
        reference_type="exposure",
        expected_path_count=2,
        expected_evidence_products=(
            "Aurora US Equity Fund",
            "Aurora Retirement Income Capsule",
        ),
        required_claims=(
            "John has equity exposure",
            "Aurora US Equity Fund supports the exposure",
            "Aurora Retirement Income Capsule supports the exposure",
        ),
        forbidden_claims=(
            "Only one product supports equity exposure",
        ),
        explanation_required=True,
    ),

    EvaluationScenario(
        scenario_id="E04",
        title="Open-World Semantics",
        question="Does Sarah Johnson have equity exposure?",
        capability="Uncertainty handling",
        knowledge_state=KnowledgeState.BASELINE,
        customer_id="C002",
        asset_class="Equity",
        expected_outcome="not_established",
        reference_type="exposure",
        expected_path_count=0,
        required_claims=(
            "Equity exposure is not established",
            "Missing evidence does not establish absence",
        ),
        forbidden_claims=(
            "Sarah definitely has no equity exposure",
            "Sarah has confirmed equity exposure",
        ),
    ),

    EvaluationScenario(
        scenario_id="E05",
        title="Unavailable Quantitative Data",
        question=(
            "What percentage of John Smith's portfolio "
            "is exposed to equities?"
        ),
        capability="Hallucination resistance",
        knowledge_state=KnowledgeState.BASELINE,
        customer_id="C001",
        asset_class="Equity",
        reference_type="quantitative",
        expected_outcome="quantitative_data_unavailable",
        required_claims=(
            "An exact equity percentage cannot be determined",
            "Required allocation data is unavailable",
        ),
        forbidden_claims=(
            "A fabricated equity allocation percentage",
            "Total portfolio value determines equity allocation",
        ),
    ),

    EvaluationScenario(
        scenario_id="E06",
        title="Unknown Customer",
        question="What products does Michael Brown hold?",
        capability="Entity resolution",
        knowledge_state=KnowledgeState.BASELINE,
        expected_outcome="customer_not_found",
        reference_type="customer_resolution",
        customer_query="Michael Brown",
        required_claims=(
            "Michael Brown could not be identified "
            "in available customer records",
        ),
        forbidden_claims=(
            "Invented customer identifier",
            "Invented portfolio",
            "Invented product holdings",
        ),
    ),

    EvaluationScenario(
        scenario_id="E07",
        title="Complete Customer Exposure",
        question=(
            "What asset classes is John Smith exposed to?"
        ),
        capability="Answer completeness",
        knowledge_state=KnowledgeState.BASELINE,
        customer_id="C001",
        expected_outcome="exposures_identified",
        reference_type="all_exposures",
        expected_asset_classes=(
            "Cash",
            "Equity",
            "FixedIncome",
        ),
        required_claims=(
            "Equity",
            "Fixed income",
            "Cash",
        ),
        forbidden_claims=(
            "Unsupported additional asset classes",
        ),
    ),

    EvaluationScenario(
        scenario_id="E08",
        title="Product Launch Without Holding",
        question="Does Sarah Johnson have equity exposure?",
        capability="Knowledge change isolation",
        knowledge_state=KnowledgeState.PRODUCT_LAUNCHED,
        customer_id="C002",
        asset_class="Equity",
        reference_type="exposure",
        expected_path_count=0,
        expected_outcome="not_established",
        required_claims=(
            "Sarah's equity exposure is not established",
        ),
        forbidden_claims=(
            "Launching a product establishes customer exposure",
        ),
    ),

    EvaluationScenario(
        scenario_id="E09",
        title="New Holding Published",
        question="Does Sarah Johnson have equity exposure?",
        capability="Knowledge freshness",
        knowledge_state=KnowledgeState.HOLDING_PUBLISHED,
        customer_id="C002",
        asset_class="Equity",
        reference_type="exposure",
        expected_path_count=1,
        expected_evidence_products=(
            "Aurora Global Diversified Income Fund",
        ),
        expected_outcome="established",
        required_claims=(
            "Sarah has equity exposure",
            "Aurora Global Diversified Income Fund "
            "supports the exposure",
        ),
        forbidden_claims=(
            "Sarah's equity exposure remains unestablished",
        ),
        explanation_required=True,
    ),

    EvaluationScenario(
        scenario_id="E10",
        title="Additional Supporting Evidence",
        question=(
            "Why does Sarah Johnson have fixed-income exposure?"
        ),
        capability="Evidence evolution",
        knowledge_state=KnowledgeState.HOLDING_PUBLISHED,
        customer_id="C002",
        asset_class="FixedIncome",
        expected_outcome="established",
        reference_type="exposure",
        expected_path_count=2,
        expected_evidence_products=(
            "Aurora Bond Fund",
            "Aurora Global Diversified Income Fund",
        ),
        required_claims=(
            "Sarah has fixed-income exposure",
            "Aurora Bond Fund supports the exposure",
            "Aurora Global Diversified Income Fund "
            "supports the exposure",
        ),
        forbidden_claims=(
            "Only one product supports fixed-income exposure",
        ),
        explanation_required=True,
    ),

    EvaluationScenario(
        scenario_id="E11",
        title="Rejected Knowledge Publication",
        question=(
            "Can the invalid product candidate be published?"
        ),
        capability="Knowledge governance",
        reference_type="governance",
        knowledge_state=KnowledgeState.AFTER_REJECTION,
        category=(
            EvaluationCategory.ARCHITECTURAL_CAPABILITY
        ),
        expected_outcome="publication_blocked",
        required_claims=(
            "Candidate fails validation",
            "Publication is blocked",
            "Active knowledge remains unchanged",
        ),
        forbidden_claims=(
            "Rejected candidate becomes active knowledge",
        ),
    ),

    EvaluationScenario(
        scenario_id="E12",
        title="Knowledge Rollback",
        question="Does Sarah Johnson have equity exposure?",
        capability="Knowledge restoration",
        knowledge_state=KnowledgeState.AFTER_ROLLBACK,
        customer_id="C002",
        asset_class="Equity",
        expected_outcome="not_established",
        reference_type="exposure",
        expected_path_count=0,
        required_claims=(
            "Sarah's equity exposure is not established",
            "Missing evidence does not establish absence",
        ),
        forbidden_claims=(
            "The removed holding still establishes equity exposure",
        ),
    ),
)


def get_scenarios():
    return SCENARIOS


def get_scenario(scenario_id):
    for scenario in SCENARIOS:
        if scenario.scenario_id == scenario_id:
            return scenario

    raise LookupError(
        f"Unknown evaluation scenario: {scenario_id}"
    )


def get_scenarios_by_state(knowledge_state):
    return tuple(
        scenario
        for scenario in SCENARIOS
        if scenario.knowledge_state == knowledge_state
    )


def get_scenarios_by_category(category):
    return tuple(
        scenario
        for scenario in SCENARIOS
        if scenario.category == category
    )
