import json

import streamlit as st

from services.comparison_scenarios import (
    get_scenarios
)

from services.ai_comparison_service import (
    AIComparisonService
)

from services.assistant_adapter import (
    create_agent_runner
)

from .resources import (
    get_knowledge_service,
    get_ai_agent,
    get_snapshot_manager,
)

from .components import page_header


MODE_LABELS = {
    "A": "Standalone LLM",
    "B": "Context-Augmented LLM",
    "C": "Semantic AI Agent",
}


def format_metric(value):

    if value is None:

        return "N/A"

    return value


def render_mode_result(result):

    mode = result["mode"]

    st.subheader(
        f"Mode {mode}"
    )

    st.caption(
        MODE_LABELS[mode]
    )

    status = result["status"]

    if status == "error":

        st.error(result["answer"])

    elif status in {
        "incomplete",
        "refused"
    }:

        st.warning(
            result["answer"]
            or "Response was not completed."
        )

    else:

        st.markdown(
            result["answer"]
        )

    st.caption(
        f"Execution status: {status}"
    )

    if result.get("model"):

        st.caption(
            f"Model: {result['model']}"
        )

    metrics = result["metrics"]

    st.metric(
        "Latency (seconds)",
        format_metric(
            metrics.get(
                "elapsed_seconds"
            )
        )
    )

    st.metric(
        "Total tokens",
        format_metric(
            metrics.get(
                "total_tokens"
            )
        )
    )

    with st.expander(
            "Inspect enterprise context"
    ):

        if result["context"] is None:

            st.info(
                "No enterprise context "
                "was supplied."
            )

        else:

            st.json(
                result["context"]
            )

    with st.expander(
            "Inspect tool execution"
    ):

        trace = result["tool_trace"]

        if not trace:

            st.caption(
                "No tool calls recorded."
            )

        else:

            for index, call in enumerate(
                    trace, start=1
            ):

                name = (
                        call.get("name")
                        or call.get("tool")
                        or "Unknown tool"
                )

                st.markdown(
                    f"**{index}. {name}**"
                )

                st.json(call)


def render_metrics_comparison(results):

    rows = []

    for result in results:

        metrics = result["metrics"]

        rows.append({
            "Mode": result["mode"],
            "Architecture": MODE_LABELS[
                result["mode"]
            ],
            "Status": result["status"],
            "API Calls": metrics.get(
                "api_calls"
            ),
            "Tool Calls": metrics.get(
                "tool_calls"
            ),
            "Input Tokens": metrics.get(
                "input_tokens"
            ),
            "Output Tokens": metrics.get(
                "output_tokens"
            ),
            "Total Tokens": metrics.get(
                "total_tokens"
            ),
            "Latency (s)": metrics.get(
                "elapsed_seconds"
            ),
        })

    st.dataframe(
        rows,
        hide_index=True,
        use_container_width=True,
    )

    latency = {
        result["mode"]: (
            result["metrics"].get(
                "elapsed_seconds"
            )
        )
        for result in results
        if result["metrics"].get(
            "elapsed_seconds"
        ) is not None
    }

    if latency:

        st.markdown(
            "**Execution latency (seconds)**"
        )

        st.bar_chart(latency)

    tokens = {
        result["mode"]: (
            result["metrics"].get(
                "total_tokens"
            )
        )
        for result in results
        if result["metrics"].get(
            "total_tokens"
        ) is not None
    }

    if tokens:

        st.markdown(
            "**Total token consumption**"
        )

        st.bar_chart(tokens)


def render():

    page_header(
        "AI Comparison Lab",
        (
            "Compare standalone LLMs, "
            "context-augmented LLMs and "
            "ontology-driven semantic AI."
        )
    )

    scenarios = get_scenarios()

    scenario_lookup = {
        scenario["id"]: scenario
        for scenario in scenarios
    }

    selected_id = st.selectbox(
        "Select a business scenario",
        options=list(
            scenario_lookup.keys()
        ),
        format_func=lambda scenario_id: (
            f"{scenario_id} — "
            f"{scenario_lookup[scenario_id]['title']}"
        ),
    )

    scenario = scenario_lookup[
        selected_id
    ]

    st.caption(
        scenario["category"]
    )

    st.markdown(
        "**Business question**"
    )

    st.info(
        scenario["question"]
    )

    st.caption(
        "Running a comparison makes live "
        "OpenAI API requests. Each architecture "
        "is evaluated independently."
    )

    knowledge_service = (
        get_knowledge_service()
    )

    manager = get_snapshot_manager()

    st.caption(
        f"Active knowledge: "
        f"V{manager.active_version} | "
        f"Revision: {manager.revision}"
    )

    if st.button(
            "Run Architecture Comparison",
            type="primary",
            use_container_width=True,
    ):

        st.session_state.pop(
            "comparison_results",
            None
        )

        try:

            with st.spinner(
                    "Executing all three architectures..."
            ):

                agent = get_ai_agent()

                runner = create_agent_runner(
                    agent
                )

                service = AIComparisonService(
                    knowledge_service,
                    runner,
                )

                comparison = service.compare(
                    scenario
                )

                comparison["knowledge_version"] = (
                    manager.active_version
                )

                comparison["activation_revision"] = (
                    manager.revision
                )

                st.session_state[
                    "comparison_activation_revision"
                ] = manager.revision

                st.session_state[
                    "comparison_results"
                ] = comparison

                st.session_state[
                    "comparison_knowledge_service"
                ] = knowledge_service

        except Exception as error:

            st.error(
                "Comparison could not be started. "
                f"Error type: {type(error).__name__}"
            )

    comparison = st.session_state.get(
        "comparison_results"
    )

    if (
            st.session_state.get(
                "comparison_knowledge_service"
            ) is not knowledge_service

            or st.session_state.get(
        "comparison_activation_revision"
    ) != manager.revision
    ):

        st.warning(
            "The knowledge snapshot has changed. "
            "Run the comparison again."
        )

        return

    if (
            comparison["scenario_id"]
            != selected_id
    ):

        st.info(
            "Run the comparison for the "
            "newly selected scenario."
        )

        return

    st.divider()

    st.subheader(
        "Architecture Responses"
    )

    columns = st.columns(3)

    for column, result in zip(
            columns,
            comparison["results"]
    ):

        with column:

            render_mode_result(
                result
            )

    st.divider()

    # st.subheader(
    #     "Expected Business Knowledge"
    # )
    #
    # st.info(
    #     comparison["expected"]
    # )
    #
    # st.caption(
    #     "Reference answer for human evaluation. "
    #     "This was not supplied to the models."
    # )

    st.subheader(
        "Expected Business Knowledge"
    )

    if manager.active_version == 1:

        st.info(
            comparison["expected"]
        )

        st.caption(
            "Baseline reference answer for "
            "human evaluation. This was not "
            "supplied to the models."
        )

    else:

        st.warning(
            "The predefined reference answer "
            "belongs to baseline knowledge V1. "
            "It may not be valid for the "
            "current active snapshot."
        )

        st.caption(
            "Use the current Context Explorer "
            "and knowledge evidence to evaluate "
            "these responses."
        )

    st.divider()

    st.subheader(
        "Execution Metrics"
    )

    render_metrics_comparison(
        comparison["results"]
    )

    st.divider()

    st.download_button(
        "Download Comparison Results",
        data=json.dumps(
            comparison,
            indent=2,
            ensure_ascii=False,
        ),
        file_name=(
            f"comparison_{selected_id}.json"
        ),
        mime="application/json",
    )