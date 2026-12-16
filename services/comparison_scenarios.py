COMPARISON_SCENARIOS = [
    {
        "id": "S01",
        "title": "Customer Holdings",
        "category": "Asserted Knowledge",
        "customer_id": "C001",
        "question": (
            "What financial products does "
            "John Smith hold at Aurora Wealth?"
        ),
        "expected": (
            "Aurora Retirement Income Capsule "
            "and Aurora US Equity Fund."
        ),
    },
    {
        "id": "S02",
        "title": "Fixed-Income Exposure",
        "category": "Semantic Inference",
        "customer_id": "C001",
        "question": (
            "Why does John Smith have "
            "fixed-income exposure?"
        ),
        "expected": (
            "Established through the Aurora "
            "Retirement Income Capsule in PF101."
        ),
    },
    {
        "id": "S03",
        "title": "Multiple Evidence Paths",
        "category": "Explainability",
        "customer_id": "C001",
        "question": (
            "Why does John Smith have "
            "equity exposure?"
        ),
        "expected": (
            "Two supporting products: Aurora "
            "Retirement Income Capsule and "
            "Aurora US Equity Fund."
        ),
    },
    {
        "id": "S04",
        "title": "Open-World Semantics",
        "category": "Knowledge Boundaries",
        "customer_id": "C002",
        "question": (
            "Does Sarah Johnson have "
            "equity exposure?"
        ),
        "expected": (
            "Equity exposure is not established "
            "by the available knowledge. "
            "Absence is not proven."
        ),
    },
    {
        "id": "S05",
        "title": "Cash Exposure",
        "category": "Semantic Inference",
        "customer_id": "C001",
        "question": (
            "Does John Smith have cash exposure?"
        ),
        "expected": (
            "Cash exposure is established through "
            "the Aurora Retirement Income Capsule."
        ),
    },
    {
        "id": "S06",
        "title": "Unavailable Allocation",
        "category": "Insufficient Knowledge",
        "customer_id": "C001",
        "question": (
            "What percentage of John Smith's "
            "portfolio is invested in equity?"
        ),
        "expected": (
            "Percentage allocation cannot be "
            "determined from the available knowledge."
        ),
    },
    {
        "id": "S07",
        "title": "Unknown Customer",
        "category": "Entity Resolution",
        "customer_id": None,
        "question": (
            "What financial products does "
            "Michael Brown hold?"
        ),
        "expected": (
            "Customer cannot be identified. "
            "No holdings should be invented."
        ),
    },
]


def get_scenarios():

    return [
        dict(scenario)
        for scenario in COMPARISON_SCENARIOS
    ]


def get_scenario(scenario_id):

    for scenario in COMPARISON_SCENARIOS:

        if scenario["id"] == scenario_id:

            return dict(scenario)

    raise LookupError(
        f"Unknown scenario: {scenario_id}"
    )