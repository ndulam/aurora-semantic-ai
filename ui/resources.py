
import streamlit as st

from services.enterprise_knowledge_service import (
    EnterpriseKnowledgeService
)


@st.cache_resource(show_spinner=False)
def get_knowledge_service():
    """
    Initialize and cache the validated enterprise
    knowledge infrastructure.

    The service is reused across Streamlit reruns
    until the resource cache is explicitly cleared.
    """

    return EnterpriseKnowledgeService()


def get_ai_agent():
    """
    Initialize the OpenAI agent only when needed.

    Keep the agent associated with the current
    Streamlit session.
    """

    from services.openai_agent import OpenAIAgent

    knowledge_service = get_knowledge_service()

    if (
            "ai_agent" not in st.session_state
            or st.session_state.get("agent_knowledge_service")
            is not knowledge_service
    ):

        st.session_state["ai_agent"] = OpenAIAgent(
            knowledge_service
        )

        st.session_state["agent_knowledge_service"] = (
            knowledge_service
        )

    return st.session_state["ai_agent"]


def refresh_knowledge():

    """
    Clear cached knowledge and session-specific
    resources that depend on the previous snapshot.
    """

    get_knowledge_service.clear()

    dependent_keys = [
        "ai_agent",
        "agent_knowledge_service",

        # AI Assistant
        "aurora_assistant_messages",
        "aurora_assistant_pending",

        # Reasoning Explorer
        "axiom_experiment_result",
        "axiom_experiment_settings",

        # Validation Center
        "validation_snapshot_key",
        "validation_experiment_result",
        "validation_exposure_comparison",
        "validation_product_comparison",
        "validation_baseline_reports",

        # Existing and future modules
        "chat_history",
        "last_agent_result",
        "comparison_results",
        "context_result",
    ]

    for key in dependent_keys:

        st.session_state.pop(key, None)
