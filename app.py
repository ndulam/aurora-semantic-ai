
import streamlit as st

from services.enterprise_knowledge_service import EnterpriseKnowledgeService
from ui.resources import (
    get_knowledge_service,
    refresh_knowledge
)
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
    )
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
            "Refresh Knowledge",
            use_container_width=True
    ):

        refresh_knowledge()

        st.rerun()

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

from services.openai_agent import OpenAIAgent

service = EnterpriseKnowledgeService()

agent = OpenAIAgent(service)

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

    assistant_service = AssistantService(
        agent_runner=create_agent_runner(
            agent
        )
    )

    ai_assistant.render(
        assistant_service
    )
elif selected_page == "AI Comparison Lab":

    ai_comparison.render()
    
else:

    render_placeholder(
        selected_page,
        PAGES[selected_page]
    )
