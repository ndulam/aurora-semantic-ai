
import streamlit as st

from services.enterprise_knowledge_service import EnterpriseKnowledgeService
from ui.resources import (
    get_knowledge_service,
    get_snapshot_manager,
    get_ai_agent,
    refresh_knowledge,
    reset_knowledge,
)
from ui.views import knowledge_evolution
from services.assistant_service import (
    AssistantService,
)

from services.assistant_adapter import (
    create_agent_runner,
)

from ui import ai_comparison
from ui.views import ai_assistant
from ui.views.context_explorer import (
    render_context_explorer,
)
from ui.components import render_placeholder

from ui.views import (
    home,
    ontology_explorer,
    knowledge_graph,
    reasoning_explorer,
    validation_center
)

st.set_page_config(
    page_title="Aurora Wealth | Enterprise Semantic AI",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)


PAGES = {

    "Home": (
        "Aurora Wealth Enterprise Semantic AI Platform"
    ),

    "Ontology Explorer": (
        "Explore enterprise concepts and formal semantics."
    ),

    "Knowledge Graph": (
        "Visualize connected enterprise knowledge."
    ),

    "Reasoning Explorer": (
        "Discover asserted and inferred knowledge."
    ),

    "Validation Center": (
        "Explore SHACL data validation."
    ),

    "Context Explorer": (
        "Inspect task-specific knowledge and evidence."
    ),

    "AI Assistant": (
        "Interact with the enterprise knowledge agent."
    ),

    "AI Comparison Lab": (
        "Compare alternative AI architectures."
    ),

    "Knowledge Evolution Studio": (
        "Evaluate, publish and restore "
        "enterprise knowledge."
    ),

}


# Apply navigation requests before creating
# the sidebar navigation widget.

pending_navigation = st.session_state.pop(
    "pending_navigation",
    None
)

if pending_navigation in PAGES:

    st.session_state["navigation"] = pending_navigation


# Application sidebar

with st.sidebar:

    st.title("Aurora Wealth")

    st.caption("Enterprise Semantic AI")

    st.divider()

    selected_page = st.radio(
        "Navigation",
        options=list(PAGES.keys()),
        key="navigation"
    )

    st.divider()

    st.subheader("Knowledge Infrastructure")

if st.button(
        "Refresh Application Resources",
        use_container_width=True,
):

    refresh_knowledge()

    st.rerun()

st.caption(
    "Refresh dependent resources while "
    "retaining the active knowledge snapshot."
)

with st.expander("Reset Knowledge"):

    st.warning(
        "Resetting discards all session "
        "publication history and reloads "
        "the baseline knowledge files."
    )

    if st.button(
            "Reset to Baseline",
            use_container_width=True,
    ):

        try:

            reset_knowledge()

            st.rerun()

        except Exception as error:

            st.error(
                f"Reset failed: "
                f"{type(error).__name__}"
            )


    st.caption(
        "Reload ontology and instance data, "
        "execute validation and rebuild "
        "reasoned knowledge."
    )


# Initialize validated enterprise knowledge.

try:

    with st.spinner(
            "Initializing enterprise knowledge..."
    ):

        service = get_knowledge_service()

except Exception as error:

    st.error(
        "Unable to initialize the "
        "enterprise knowledge infrastructure."
    )

    st.exception(error)

    st.stop()


# Display the current knowledge status.

with st.sidebar:

    pipeline_result = (
        service.get_validation_status()
    )

    if pipeline_result["status"] == "ACCEPTED":

        st.success("Knowledge: ACCEPTED")

    else:

        st.error("Knowledge: NOT ACCEPTED")

    st.metric(
        "Asserted Triples",
        len(service.asserted)
    )

    st.metric(
        "Reasoned Triples",
        len(service.reasoned)
    )

    st.divider()

    st.caption("Aurora Wealth — Learning Platform")

    st.caption(
        "RDF · OWL · SHACL · OpenAI"
    )

    manager = get_snapshot_manager()

    st.metric(
        "Active Knowledge Version",
        f"V{manager.active_version}"
    )

    st.caption(
        f"Activation revision: {manager.revision}"
    )



# Application routing

if selected_page == "Home":

    home.render(service)

elif selected_page == "Ontology Explorer":

    ontology_explorer.render(service)

elif selected_page == "Knowledge Graph":

    knowledge_graph.render(service)

elif selected_page == "Reasoning Explorer":

    reasoning_explorer.render(service)

elif selected_page == "Validation Center":

    validation_center.render(service)

elif selected_page == "Context Explorer":

    render_context_explorer(service)

elif selected_page == "AI Assistant":

    try:

        agent = get_ai_agent()

        assistant_service = AssistantService(
            agent_runner=create_agent_runner(
                agent
            )
        )

        ai_assistant.render(
            assistant_service
        )

    except Exception as error:

        st.error(
            "Unable to initialize AI Assistant. "
            f"Error type: {type(error).__name__}"
        )

elif selected_page == "AI Comparison Lab":

    ai_comparison.render()

elif selected_page == "Knowledge Evolution Studio":

    knowledge_evolution.render(
        get_snapshot_manager()
    )

else:

    render_placeholder(
        selected_page,
        PAGES[selected_page]
    )
