
from pathlib import Path

import streamlit as st

from ui.components import page_header

from ui.resources import (
    synchronize_knowledge
)


BASE_DIR = Path(__file__).resolve().parents[2]

CHANGES = BASE_DIR / "data" / "changes"

PRODUCT = CHANGES / "01_new_product.ttl"

HOLDING = CHANGES / "02_sarah_new_holding.ttl"

INVALID = CHANGES / "03_invalid_product.ttl"


SCENARIOS = {
    "New product launch": {
        "description": (
            "Introduce the Aurora Global "
            "Diversified Income Fund."
        ),
        "files": [PRODUCT],
    },

    "Sarah acquires new product": {
        "description": (
            "Introduce the new fund and add "
            "it to Sarah's portfolio PF102."
        ),
        "files": [PRODUCT, HOLDING],
    },

    "Invalid product": {
        "description": (
            "Add an incomplete product to "
            "the current active overlay."
        ),
        "files": None,
    },

    "Holding correction": {
        "description": (
            "Retain the new product but remove "
            "Sarah's new holding relationship."
        ),
        "files": [PRODUCT],
    },
}


def local_name(value):

    return str(value).rsplit(
        "#", 1
    )[-1].rsplit("/", 1)[-1]


def render_active_knowledge(manager):

    service = manager.active_service

    st.subheader("Active Knowledge Snapshot")

    columns = st.columns(4)

    columns[0].metric(
        "Version",
        f"V{manager.active_version}"
    )

    columns[1].metric(
        "Activation revision",
        manager.revision
    )

    columns[2].metric(
        "Asserted triples",
        len(service.asserted)
    )

    columns[3].metric(
        "Reasoned triples",
        len(service.reasoned)
    )

    st.caption(
        manager.active_snapshot.description
    )

    st.subheader("Active Business Knowledge")

    equity = service.explain_customer_exposure(
        "C002",
        "Equity"
    )

    fixed_income = (
        service.explain_customer_exposure(
            "C002",
            "FixedIncome"
        )
    )

    columns = st.columns(2)

    for column, explanation in zip(
            columns,
            [equity, fixed_income]
    ):

        with column:

            st.markdown(
                f"**Sarah's "
                f"{explanation['asset_class']} "
                f"exposure**"
            )

            if explanation["established"]:

                st.success("Established")

            else:

                st.info("Not established")

            st.metric(
                "Supporting evidence paths",
                len(explanation["evidence_paths"])
            )

            with st.expander("Inspect evidence"):

                st.json(explanation)


def render_candidate_evaluation(manager):

    st.subheader("Evaluate Knowledge Change")

    selected = st.selectbox(
        "Knowledge change scenario",
        options=list(SCENARIOS.keys()),
        key="evolution_scenario",
    )

    scenario = SCENARIOS[selected]

    st.info(scenario["description"])

    st.caption(
        "Scenarios define complete overlays on "
        "the baseline, not incremental patches. "
        "Evaluation does not activate knowledge."
    )

    if selected == "Invalid product":

        files = [
            *manager.active_snapshot.change_files,
            INVALID,
        ]

    else:

        files = scenario["files"]

    with st.expander("Inspect candidate change files"):

        for file in files:

            st.markdown(f"**{Path(file).name}**")

            try:

                st.code(
                    Path(file).read_text(
                        encoding="utf-8-sig"
                    ),
                    language="turtle",
                )

            except OSError:

                st.warning(
                    "Unable to read change file."
                )

    if st.button(
            "Evaluate Candidate",
            type="primary",
            use_container_width=True,
    ):

        with st.spinner(
                "Validating and reasoning over "
                "candidate knowledge..."
        ):

            manager.evaluate_candidate(
                change_files=files,
                description=selected,
            )


def render_validation(result):

    pipeline = result.get(
        "pipeline_result"
    ) or {}

    status = result["status"]

    if status == "ACCEPTED":

        columns = st.columns(3)

        columns[0].success(
            "Input validation: Passed"
        )

        columns[1].success(
            "Reasoning: Completed"
        )

        columns[2].success(
            "Inferred validation: Passed"
        )

    elif status == "REJECTED":

        st.error(
            f"Rejected at: "
            f"{pipeline.get('stage', 'Unknown')}"
        )

        validation = pipeline.get(
            "validation", {}
        )

        violations = validation.get(
            "violations", []
        )

        st.metric(
            "Validation violations",
            validation.get(
                "violation_count",
                len(violations)
            )
        )

        if violations:

            st.dataframe(
                violations,
                hide_index=True,
                use_container_width=True,
            )

    else:

        st.error(
            "Candidate evaluation failed: "
            f"{result.get('error_type', status)}"
        )

    with st.expander("Inspect pipeline result"):

        st.json(pipeline)


def render_impact(changes):

    st.subheader("Knowledge Impact Analysis")

    # Display the complete diff report.
    # This avoids assuming undocumented
    # nested keys in the diff service.

    st.json(changes)


def render_candidate(manager):

    candidate = manager.get_candidate()

    if candidate is None:

        return

    st.divider()

    st.subheader("Candidate Evaluation")

    st.markdown(
        f"**Scenario:** "
        f"{candidate['description']}"
    )

    st.caption(
        f"Compared against version "
        f"V{candidate['base_version']}, "
        f"revision {candidate['base_revision']}"
    )

    result = candidate["result"]

    status = result["status"]

    if status == "ACCEPTED":

        st.success("Candidate: ACCEPTED")

    else:

        st.error(f"Candidate: {status}")

    st.metric(
        "Evaluation time (seconds)",
        result.get("elapsed_seconds", "N/A")
    )

    render_validation(result)

    if result.get("changes") is not None:

        render_impact(result["changes"])

    discard_column, publish_column = (
        st.columns(2)
    )

    with discard_column:

        if st.button(
                "Discard Candidate",
                use_container_width=True,
        ):

            manager.discard_candidate()

            st.rerun()

    with publish_column:

        if st.button(
                "Publish Knowledge",
                type="primary",
                disabled=(
                        status != "ACCEPTED"
                        or candidate["base_revision"]
                        != manager.revision
                ),
                use_container_width=True,
        ):

            try:

                snapshot = (
                    manager.publish_candidate()
                )

                synchronize_knowledge()

                st.session_state[
                    "evolution_notice"
                ] = (
                    f"Published knowledge "
                    f"version V{snapshot.version}."
                )

                st.rerun()

            except (ValueError, RuntimeError) as error:

                st.error(str(error))


def render_history(manager):

    st.subheader("Published Snapshot History")

    history = manager.get_history()

    rows = [
        {
            "Version": f"V{item['version']}",
            "Description": item["description"],
            "Status": (
                "Active"
                if item["active"]
                else "Inactive"
            ),
            "Asserted": item["asserted_triples"],
            "Reasoned": item["reasoned_triples"],
            "Created at": item["created_at"],
        }
        for item in history
    ]

    st.dataframe(
        rows,
        hide_index=True,
        use_container_width=True,
    )

    available_versions = [
        item["version"]
        for item in history
        if not item["active"]
    ]

    if available_versions:

        descriptions = {
            item["version"]: item["description"]
            for item in history
        }

        target_version = st.selectbox(
            "Restore published snapshot",
            options=available_versions,
            format_func=lambda version: (
                f"V{version} — "
                f"{descriptions[version]}"
            ),
        )

        if st.button(
                "Activate Selected Snapshot",
                use_container_width=True,
        ):

            manager.rollback(target_version)

            synchronize_knowledge()

            st.session_state[
                "evolution_notice"
            ] = (
                f"Restored knowledge "
                f"version V{target_version}."
            )

            st.rerun()

    with st.expander("Activation event history"):

        st.dataframe(
            manager.get_events(),
            hide_index=True,
            use_container_width=True,
        )

    with st.expander("Snapshot metadata"):

        st.json(history)


def render(manager):

    page_header(
        "Knowledge Evolution Studio",
        (
            "Evaluate, validate, publish and "
            "restore enterprise knowledge."
        ),
    )

    st.caption(
        "Session-local demonstration. "
        "Published snapshots are held in memory."
    )

    notice = st.session_state.pop(
        "evolution_notice",
        None
    )

    if notice:

        st.success(notice)

    render_active_knowledge(manager)

    st.divider()

    render_candidate_evaluation(manager)

    render_candidate(manager)

    st.divider()

    render_history(manager)
