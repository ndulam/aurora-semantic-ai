
import json

import pandas as pd
import streamlit as st

from services.validation_explorer_service import (
    ValidationExplorerService,
)


def _status_text(conforms):

    return "Conforms" if conforms else "Nonconforming"


def _show_validation_status(result):

    if result["conforms"]:

        st.success(
            "Knowledge conforms to the selected SHACL shapes."
        )

    else:

        st.error(
            f"Validation failed — "
            f"{result['violation_count']} constraint violation(s)."
        )


def _show_violations(result):

    violations = result.get("violations", [])

    if not violations:

        st.caption("No validation violations reported.")
        return

    frame = pd.DataFrame(violations)

    st.dataframe(
        frame,
        hide_index=True,
        use_container_width=True,
    )

    for index, violation in enumerate(violations, start=1):

        constraint = str(
            violation.get("constraint") or "Constraint"
        ).rsplit("#", 1)[-1]

        with st.expander(
                f"Violation {index} — {constraint}"
        ):

            st.write(
                "**Focus node:**",
                violation.get("focus_node"),
            )

            st.write(
                "**Property path:**",
                violation.get("property_path"),
            )

            st.write(
                "**Invalid value:**",
                violation.get("value"),
            )

            st.write(
                "**Constraint:**",
                violation.get("constraint"),
            )

            st.write(
                "**Severity:**",
                violation.get("severity"),
            )

            st.write(
                "**Message:**",
                violation.get("message"),
            )


def _report_downloads(result, key_prefix):

    violations = result.get("violations", [])

    columns = [
        "focus_node",
        "property_path",
        "value",
        "severity",
        "constraint",
        "message",
    ]

    csv_data = pd.DataFrame(
        violations,
        columns=columns,
    ).to_csv(index=False)

    json_data = json.dumps(
        result,
        indent=2,
        ensure_ascii=False,
    )

    col1, col2, col3 = st.columns(3)

    with col1:

        st.download_button(
            "Download JSON",
            data=json_data,
            file_name=f"{key_prefix}.json",
            mime="application/json",
            key=f"{key_prefix}_json",
        )

    with col2:

        st.download_button(
            "Download CSV",
            data=csv_data,
            file_name=f"{key_prefix}.csv",
            mime="text/csv",
            key=f"{key_prefix}_csv",
        )

    with col3:

        st.download_button(
            "Download Turtle",
            data=result.get("report_turtle", ""),
            file_name=f"{key_prefix}.ttl",
            mime="text/turtle",
            key=f"{key_prefix}_ttl",
        )


def _render_overview(explorer):

    overview = explorer.get_overview()

    st.subheader("Knowledge Approval Pipeline")

    st.caption(
        "Inspect how enterprise knowledge is validated, "
        "reasoned and approved for consumption."
    )

    input_result = overview["input_validation"]
    inferred_result = overview["inferred_validation"]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Input Validation",
        _status_text(input_result.get("conforms", False)),
    )

    col2.metric(
        "Inferred Validation",
        _status_text(inferred_result.get("conforms", False)),
    )

    col3.metric(
        "Pipeline Status",
        overview["status"],
    )

    dot = """
    digraph ValidationPipeline {
        rankdir=TB;
        graph [bgcolor="transparent", nodesep=0.4, ranksep=0.4];
        node [
            shape=box,
            style="rounded,filled",
            fontname="Arial",
            fontsize=12,
            color="#64748b",
            margin="0.2,0.12"
        ];
        edge [color="#64748b", fontsize=10];

        asserted [
            label="Asserted Knowledge",
            fillcolor="#dbeafe"
        ];

        input [
            label="Input SHACL Validation",
            fillcolor="#fef3c7"
        ];

        reason [
            label="OWL-RL Reasoning",
            fillcolor="#ede9fe"
        ];

        inferred [
            label="Inferred SHACL Validation",
            fillcolor="#fef3c7"
        ];

        approved [
            label="Approved Knowledge Graph",
            fillcolor="#ccfbf1"
        ];

        rejected [
            label="Rejected Candidate",
            fillcolor="#fee2e2"
        ];

        asserted -> input;
        input -> reason [label="Conforms"];
        reason -> inferred;
        inferred -> approved [label="Conforms"];

        input -> rejected [
            label="Violations",
            color="#dc2626",
            style=dashed
        ];

        inferred -> rejected [
            label="Violations",
            color="#dc2626",
            style=dashed
        ];
    }
    """

    left, right = st.columns([1, 1])

    with left:

        st.graphviz_chart(
            dot,
            use_container_width=False,
        )

    with right:

        st.markdown("#### Stage 1 — Input validation")

        st.write(
            "Checks identifiers, required relationships, "
            "datatypes and business value constraints."
        )

        st.markdown("#### Stage 2 — Semantic reasoning")

        st.write(
            "Derives additional knowledge from the "
            "validated asserted facts."
        )

        st.markdown("#### Stage 3 — Inferred validation")

        st.write(
            "Checks requirements that depend on "
            "logically derived knowledge."
        )

        st.markdown("#### Stage 4 — Knowledge approval")

        st.write(
            "Makes the conforming graph available "
            "to downstream knowledge services."
        )

    st.divider()

    st.info(
        "SHACL conformance means the graph satisfies "
        "the configured constraints. It does not establish "
        "that every fact is true, complete or suitable "
        "for an investment decision."
    )


def _render_constraints(explorer):

    st.subheader("Business Data Requirements")

    st.caption(
        "Constraints discovered directly from "
        "the configured SHACL shapes."
    )

    stage = st.radio(
        "Validation stage",
        ["input", "inferred"],
        format_func=lambda value: (
            "Input constraints"
            if value == "input"
            else "Inferred knowledge constraints"
        ),
        horizontal=True,
        key="validation_constraint_stage",
    )

    constraints = explorer.get_constraints(stage)

    concepts = sorted({
        row["business_concept"]
        for row in constraints
    })

    col1, col2 = st.columns(2)

    col1.metric(
        "Business Concepts",
        len(concepts),
    )

    col2.metric(
        "Property Constraints",
        len(constraints),
    )

    selected = st.selectbox(
        "Business concept",
        ["All concepts"] + concepts,
        key="validation_constraint_concept",
        )

    if selected != "All concepts":

        constraints = [
            row for row in constraints
            if row["business_concept"] == selected
        ]

    st.dataframe(
        pd.DataFrame(constraints),
        hide_index=True,
        use_container_width=True,
    )

    st.divider()

    for row in constraints:

        with st.expander(
                f"{row['business_concept']} — "
                f"{row['property']}"
        ):

            st.write(
                "**Shape:**",
                row["shape"],
            )

            st.write(
                "**Requirements:**",
                row["constraints"],
            )

            if row["message"]:

                st.write(
                    "**Business message:**",
                    row["message"],
                )

    with st.expander("View SHACL source"):

        st.code(
            explorer.get_shapes_source(stage),
            language="turtle",
        )


def _render_data_quality_lab(explorer):

    st.subheader("Data Quality Experiment")

    st.caption(
        "Introduce data quality problems and observe "
        "how the semantic pipeline responds."
    )

    st.info(
        "All experiments use isolated copies. "
        "The approved knowledge graph and original "
        "source files are not modified."
    )

    scenarios = explorer.get_scenarios()

    selected = st.selectbox(
        "Select an experiment",
        list(scenarios),
        format_func=lambda key: scenarios[key],
        key="validation_experiment_scenario",
    )

    if st.button(
            "Run Validation Experiment",
            type="primary",
            key="run_validation_experiment",
    ):

        with st.spinner("Validating candidate knowledge..."):

            st.session_state[
                "validation_experiment_result"
            ] = explorer.run_experiment(selected)

    result = st.session_state.get(
        "validation_experiment_result"
    )

    if result is None:

        st.caption("Select a scenario and run the experiment.")
        return

    if result["scenario"] != selected:

        st.caption(
            "The selected scenario has changed. "
            "Run the experiment to see its results."
        )
        return

    st.divider()

    st.markdown(
        f"#### Experiment: {result['scenario_name']}"
    )

    for change in result["changes"]:
        st.write(change)

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Candidate Triples",
        result["candidate_triples"],
    )

    col2.metric(
        "Added Triples",
        result["added_triples"],
    )

    col3.metric(
        "Removed Triples",
        result["removed_triples"],
    )

    col4.metric(
        "Pipeline Status",
        result["status"],
    )

    if result["status"] == "ACCEPTED":

        st.success(
            "Candidate knowledge satisfies "
            "both validation stages."
        )

    else:

        st.error(
            f"Candidate rejected at "
            f"{result['stage']}."
        )

    st.markdown("#### Pipeline Execution")

    stages = [
        {
            "Stage": "Input validation",
            "Result": _status_text(
                result["input_validation"]["conforms"]
            ),
        },
        {
            "Stage": "Semantic reasoning",
            "Result": (
                "Executed"
                if result["reasoning_executed"]
                else "Skipped"
            ),
        },
        {
            "Stage": "Inferred validation",
            "Result": (
                _status_text(
                    result["inferred_validation"]["conforms"]
                )
                if result["inferred_validation"] is not None
                else "Skipped"
            ),
        },
    ]

    st.dataframe(
        pd.DataFrame(stages),
        hide_index=True,
        use_container_width=True,
    )

    report = result["input_validation"]

    if result["inferred_validation"] is not None:

        if not result["inferred_validation"]["conforms"]:

            report = result["inferred_validation"]

    st.markdown("#### Validation Findings")

    _show_validation_status(report)

    _show_violations(report)

    _report_downloads(
        report,
        "validation_experiment",
    )

    st.download_button(
        "Download Complete Experiment",
        data=json.dumps(result, indent=2),
        file_name="validation_experiment_complete.json",
        mime="application/json",
        key="validation_complete_experiment",
    )


def _render_reasoning_comparison(explorer):

    st.subheader("Reasoning vs Validation")

    st.caption(
        "Understand why validation order matters "
        "in an enterprise semantic pipeline."
    )

    st.markdown(
        "#### Experiment A — Validate derived knowledge"
    )

    st.write(
        "Our inferred knowledge shape requires every "
        "portfolio to have at least one established "
        "asset class exposure."
    )

    if st.button(
            "Compare Before and After Reasoning",
            key="validation_compare_exposure",
    ):

        st.session_state[
            "validation_exposure_comparison"
        ] = explorer.compare_exposure_validation()

    result = st.session_state.get(
        "validation_exposure_comparison"
    )

    if result is not None:

        before = result["before_reasoning"]
        after = result["after_reasoning"]

        col1, col2 = st.columns(2)

        with col1:

            st.markdown("##### Before reasoning")

            st.metric(
                "Asserted Triples",
                result["asserted_triples"],
            )

            _show_validation_status(before)

            _show_violations(before)

        with col2:

            st.markdown("##### After reasoning")

            st.metric(
                "Reasoned Triples",
                result["reasoned_triples"],
            )

            _show_validation_status(after)

            _show_violations(after)

        st.info(
            "The inferred exposure requirements are "
            "evaluated after the reasoner establishes "
            "the relevant relationships."
        )

    st.divider()

    st.markdown(
        "#### Experiment B — Unknown product reference"
    )

    st.write(
        "Introduce a product reference without an "
        "explicit product definition and observe "
        "the effect of OWL range inference."
    )

    if st.button(
            "Run Unknown Product Experiment",
            key="validation_compare_product",
    ):

        st.session_state[
            "validation_product_comparison"
        ] = explorer.compare_unknown_product()

    product = st.session_state.get(
        "validation_product_comparison"
    )

    if product is not None:

        before = product["before_reasoning"]
        after = product["after_reasoning"]

        col1, col2 = st.columns(2)

        with col1:

            st.markdown("##### Before reasoning")

            st.metric(
                "FinancialProduct Type",
                (
                    "Established"
                    if product["type_before_reasoning"]
                    else "Not established"
                ),
            )

            _show_validation_status(before)

            _show_violations(before)

        with col2:

            st.markdown("##### After reasoning")

            st.metric(
                "FinancialProduct Type",
                (
                    "Established"
                    if product["type_after_reasoning"]
                    else "Not established"
                ),
            )

            _show_validation_status(after)

            _show_violations(after)

        st.warning(
            "An inferred FinancialProduct classification "
            "does not prove that the product exists in "
            "an authoritative product master. The full "
            "input shapes still check required product "
            "attributes and relationships."
        )

        st.caption(
            "This experiment deliberately runs reasoning "
            "on a nonconforming candidate for educational "
            "purposes. The normal pipeline rejects it "
            "before reasoning."
        )


def _render_reports(explorer):

    st.subheader("Validation Reports")

    st.caption(
        "Inspect and export machine-readable "
        "SHACL validation reports."
    )

    if st.button(
            "Generate Baseline Reports",
            key="generate_validation_reports",
    ):

        st.session_state[
            "validation_baseline_reports"
        ] = explorer.get_baseline_reports()

    reports = st.session_state.get(
        "validation_baseline_reports"
    )

    if reports is None:

        st.caption(
            "Generate reports for the current "
            "approved knowledge snapshot."
        )

        return

    stage = st.radio(
        "Report type",
        ["input", "inferred"],
        format_func=lambda value: (
            "Input validation report"
            if value == "input"
            else "Inferred validation report"
        ),
        horizontal=True,
        key="validation_report_stage",
    )

    report = reports[stage]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Conformance",
        _status_text(report["conforms"]),
    )

    col2.metric(
        "Violations",
        report["violation_count"],
    )

    col3.metric(
        "Validation Time",
        f"{report['validation_seconds']:.4f}s",
    )

    _show_validation_status(report)

    _show_violations(report)

    _report_downloads(
        report,
        f"baseline_validation_{stage}",
    )

    with st.expander("Structured JSON Report"):

        st.json({
            key: value
            for key, value in report.items()
            if key != "report_turtle"
        })

    with st.expander("RDF Validation Report"):

        st.code(
            report["report_turtle"],
            language="turtle",
        )


def render(knowledge_service):

    explorer = ValidationExplorerService(
        knowledge_service
    )

    # Prevent experimental results from surviving
    # a replacement or modification of the knowledge snapshot.
    snapshot_key = (
        id(knowledge_service),
        frozenset(knowledge_service.asserted),
        frozenset(knowledge_service.reasoned),
    )

    if st.session_state.get(
            "validation_snapshot_key"
    ) != snapshot_key:

        for key in [
            "validation_experiment_result",
            "validation_exposure_comparison",
            "validation_product_comparison",
            "validation_baseline_reports",
        ]:

            st.session_state.pop(key, None)

        st.session_state[
            "validation_snapshot_key"
        ] = snapshot_key

    st.title("Knowledge Validation Center")

    st.caption(
        "Validate enterprise knowledge against "
        "formal business data requirements."
    )

    st.divider()

    overview = explorer.get_overview()

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Knowledge Status",
        overview["status"],
    )

    col2.metric(
        "Asserted Triples",
        overview["asserted_triples"],
    )

    col3.metric(
        "Input Violations",
        overview["input_validation"].get(
            "violation_count", 0
        ),
    )

    col4.metric(
        "Inferred Violations",
        overview["inferred_validation"].get(
            "violation_count", 0
        ),
    )

    st.divider()

    tabs = st.tabs([
        "Validation Overview",
        "Business Constraints",
        "Data Quality Lab",
        "Reasoning vs Validation",
        "Validation Reports",
    ])

    with tabs[0]:
        _render_overview(explorer)

    with tabs[1]:
        _render_constraints(explorer)

    with tabs[2]:
        _render_data_quality_lab(explorer)

    with tabs[3]:
        _render_reasoning_comparison(explorer)

    with tabs[4]:
        _render_reports(explorer)
