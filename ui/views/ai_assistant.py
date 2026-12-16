import streamlit as st


SAMPLE_QUESTIONS = [
    "What financial products does John Smith hold?",
    "Why does John Smith have fixed-income exposure?",
    "Why does John Smith have equity exposure?",
    "Does Sarah Johnson have equity exposure?",
    "What asset classes does Sarah Johnson "
    "have exposure to?",
    "What percentage of John's portfolio "
    "is invested in equity?",
    "What products does Michael Brown hold?",
]

def display_metric_value(value):

    if value is None:
        return "N/A"

    return value


def render_metrics(metrics):

    cols = st.columns(4)

    latency = metrics.get("latency_seconds")

    cols[0].metric(
        "Execution Time",
        f"{latency:.2f}s"
        if latency is not None
        else "N/A",
    )

    cols[1].metric(
        "Tool Calls",
        display_metric_value(
            metrics.get("tool_calls")
        ),
    )

    cols[2].metric(
        "Input Tokens",
        display_metric_value(
            metrics.get("input_tokens")
        ),
    )

    cols[3].metric(
        "Output Tokens",
        display_metric_value(
            metrics.get("output_tokens")
        ),
    )

    total = metrics.get("total_tokens")

    st.caption(
        f"Total tokens: "
        f"{display_metric_value(total)}"
    )


# def render_tool_trace(trace):
#
#         if not trace:
#
#             st.caption(
#                 "No tool execution was recorded."
#             )
#
#             return
#
#         for index, call in enumerate(trace, start=1):
#
#             name = call.get(
#                 "name",
#                 "Unknown tool",
#             )
#
#             with st.expander(
#                     f"Tool Call {index} — {name}"
#             ):
#
#                 st.markdown("**Tool arguments**")
#
#                 st.json(
#                     call.get("arguments", {})
#                 )
#
#                 st.markdown("**Tool result**")
#
#                 st.json(
#                     call.get("result", {})
#                 )


def find_explanations(value):

    explanations = []

    if isinstance(value, dict):

        if (
                "established" in value
                and "asset_class" in value
                and "evidence_paths" in value
        ):
            explanations.append(value)

            return explanations

        for child in value.values():

            explanations.extend(
                find_explanations(child)
            )

    elif isinstance(value, list):

        for child in value:

            explanations.extend(
                find_explanations(child)
            )

    return explanations


def local_name(value):

    return (
        str(value)
        .rsplit("#", 1)[-1]
        .rsplit("/", 1)[-1]
    )

def render_evidence(trace):

    explanations = []

    for call in trace:

        explanations.extend(
            find_explanations(
                call.get("result", {})
            )
        )

    if not explanations:

        st.info(
            "No detailed exposure explanation "
            "was returned by the executed tools. "
            "Inspect the tool results for other "
            "retrieved knowledge."
        )

        return

    for explanation in explanations:

        asset = explanation.get(
            "asset_class",
            "Unknown",
        )

        customer = explanation.get(
            "customer_name",
            explanation.get("customer_id", ""),
        )

        st.markdown(
            f"#### {customer} — {asset}"
        )

        established = explanation.get(
            "established",
            False,
        )

        knowledge_type = explanation.get(
            "knowledge_type",
            "unknown",
        )

        if established:

            st.success(
                f"Conclusion established — "
                f"{knowledge_type}"
            )

        else:

            st.warning(
                "Exposure is not established "
                "by the available knowledge."
            )

            st.caption(
                "This does not establish "
                "that the exposure is absent."
            )

        paths = explanation.get(
            "evidence_paths", []
        )

        st.metric(
            "Supporting Evidence Paths",
            len(paths),
        )

        for index, path in enumerate(
                paths, start=1
        ):

            product = path.get(
                "product_name",
                "Unknown product",
            )

            with st.expander(
                    f"Evidence Path {index} — "
                    f"{product}"
            ):

                st.write(
                    "Portfolio:",
                    path.get("portfolio_id"),
                )

                for fact in path.get(
                        "supporting_facts", []
                ):

                    subject = local_name(
                        fact.get("subject", "")
                    )

                    predicate = local_name(
                        fact.get("predicate", "")
                    )

                    obj = local_name(
                        fact.get("object", "")
                    )

                    st.info(
                        f"{subject} — "
                        f"{predicate} — {obj}"
                    )

                    st.caption(
                        "Knowledge type: "
                        + fact.get(
                            "knowledge_type",
                            "unknown",
                        )
                    )

                    for source in fact.get(
                            "source_files", []
                    ):

                        st.caption(
                            f"Source: {source}"
                        )

        axioms = explanation.get(
            "supporting_axioms", []
        )

        if axioms:

            st.markdown(
                "**Supporting semantic axioms**"
            )

            for axiom in axioms:

                premises = " o ".join(
                    axiom.get("premises", [])
                )

                conclusion = axiom.get(
                    "conclusion", ""
                )

                st.code(
                    f"{premises} -> {conclusion}",
                    language="text",
                )

        st.divider()

def initialize_state():

    if "aurora_assistant_messages" not in (
            st.session_state
    ):

        st.session_state[
            "aurora_assistant_messages"
        ] = []

    if "aurora_assistant_pending" not in (
            st.session_state
    ):

        st.session_state[
            "aurora_assistant_pending"
        ] = None


def clear_conversation():

    st.session_state[
        "aurora_assistant_messages"
    ] = []

    st.session_state[
        "aurora_assistant_pending"
    ] = None


def get_model_history():

    history = []
    pending_user = None

    for message in st.session_state[
        "aurora_assistant_messages"
    ]:

        role = message.get("role")

        if role == "user":

            pending_user = {
                "role": "user",
                "content": message["content"],
            }

        elif role == "assistant":

            status = message.get(
                "execution", {}
            ).get("status")

            if (
                    pending_user is not None
                    and status in {
                "success",
                "completed"
            }
            ):

                history.extend([
                    pending_user,
                    {
                        "role": "assistant",
                        "content": message["content"],
                    }
                ])

            pending_user = None

    # Retain the last six successful turns.
    return history[-12:]

# def render_tool_trace(trace):
#
#     if not trace:
#
#         st.caption(
#             "No tool execution was recorded."
#         )
#
#         return
#
#     for index, call in enumerate(trace, start=1):
#
#         name = call.get("tool")
#
#         with st.expander(
#                 f"Tool Call {index} — {name}"
#         ):
#
#             st.markdown("**Tool arguments**")
#
#             st.json(
#                 call.get("arguments", {})
#             )
#
#             st.markdown("**Tool result**")
#
#             st.json(
#                 call.get("result", {})
#             )

def render_tool_trace(trace):

    if not trace:
        st.caption(
            "No tool execution was recorded."
        )
        return

    for index, call in enumerate(trace, start=1):

        name = (
                call.get("tool")
                or call.get("name")
                or "Unknown tool"
        )

        with st.expander(
                f"Tool Call {index} — {name}"
        ):

            st.markdown("**Tool arguments**")

            st.json(
                call.get("arguments", {})
            )

            st.markdown("**Tool result**")

            st.json(
                call.get("result", {})
            )

def render_assistant_message(message):

    result = message.get(
        "execution", {}
    )

    status = result.get("status")

    if status == "error":

        st.error(message["content"])

    elif status == "incomplete":

        st.warning(message["content"])

    elif status == "refused":

        st.warning(message["content"])

        st.caption(
            "The model declined this request."
        )
    else:

        st.markdown(message["content"])

    answer_tab, trace_tab, evidence_tab = (
        st.tabs([
            "Execution Metrics",
            "Tool Execution",
            "Evidence & Provenance",
        ])
    )

    with answer_tab:

        render_metrics(
            result.get("metrics", {})
        )

    with trace_tab:

        render_tool_trace(
            result.get("tool_trace", [])
        )

    with evidence_tab:

        render_evidence(
            result.get("tool_trace", [])
        )

def render(assistant_service):

    initialize_state()

    st.title("Enterprise AI Assistant")

    st.caption(
        "Ask business questions using validated "
        "enterprise knowledge, semantic reasoning "
        "and native OpenAI tool execution."
    )

    st.divider()

    col1, col2 = st.columns([4, 1])

    with col1:

        st.markdown(
            "### Aurora Wealth Knowledge Assistant"
        )

    with col2:

        st.button(
            "New Conversation",
            on_click=clear_conversation,
            use_container_width=True,
        )

    st.info(
        "This assistant uses fictional Aurora "
        "Wealth data. Exposure information is "
        "qualitative and does not establish "
        "investment suitability."
    )

    with st.expander("Suggested Business Questions"):

        for index, question in enumerate(
                SAMPLE_QUESTIONS
        ):

            if st.button(
                    question,
                    key=f"aurora_sample_{index}",
                    use_container_width=True,
            ):

                st.session_state[
                    "aurora_assistant_pending"
                ] = question

    messages = st.session_state[
        "aurora_assistant_messages"
    ]

    for message in messages:

        with st.chat_message(message["role"]):

            if message["role"] == "assistant":

                render_assistant_message(
                    message
                )

            else:

                st.markdown(
                    message["content"]
                )

    typed_question = st.chat_input(
        "Ask an enterprise business question..."
    )

    pending_question = st.session_state.pop(
        "aurora_assistant_pending",
        None,
    )

    question = (
            typed_question or pending_question
    )

    if not question:

        return

    history = get_model_history()

    messages.append({
        "role": "user",
        "content": question,
    })

    with st.chat_message("user"):

        st.markdown(question)

    with st.chat_message("assistant"):

        with st.spinner(
                "Interpreting the question and "
                "retrieving enterprise knowledge..."
        ):

            result = assistant_service.ask(
                question,
                history=history,
            )

        message = {
            "role": "assistant",
            "content": result["answer"],
            "execution": result,
        }

        messages.append(message)

        render_assistant_message(message)