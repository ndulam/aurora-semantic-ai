
import streamlit as st

from services.knowledge_snapshot_manager import (
    KnowledgeSnapshotManager
)


MANAGER_KEY = "knowledge_snapshot_manager"
REVISION_KEY = "knowledge_activation_revision"


DEPENDENT_KEYS = (
    "ai_agent",
    "agent_knowledge_service",
    "agent_activation_revision",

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

    # AI Comparison
    "comparison_results",
    "comparison_knowledge_service",
    "comparison_activation_revision",

    # Other dependent resources
    "chat_history",
    "last_agent_result",
    "context_result",
)


def invalidate_dependent_resources():

    for key in DEPENDENT_KEYS:

        st.session_state.pop(key, None)


def get_snapshot_manager():

    if MANAGER_KEY not in st.session_state:

        st.session_state[MANAGER_KEY] = (
            KnowledgeSnapshotManager()
        )

    return st.session_state[MANAGER_KEY]


def synchronize_knowledge():

    manager = get_snapshot_manager()

    previous_revision = st.session_state.get(
        REVISION_KEY
    )

    if previous_revision != manager.revision:

        invalidate_dependent_resources()

        st.session_state[REVISION_KEY] = (
            manager.revision
        )

    return manager


def get_knowledge_service():

    manager = synchronize_knowledge()

    return manager.active_service


def get_ai_agent():

    from services.openai_agent import OpenAIAgent

    manager = synchronize_knowledge()

    knowledge_service = manager.active_service

    if (
            "ai_agent" not in st.session_state

            or st.session_state.get(
        "agent_knowledge_service"
    ) is not knowledge_service

            or st.session_state.get(
        "agent_activation_revision"
    ) != manager.revision
    ):

        st.session_state["ai_agent"] = (
            OpenAIAgent(knowledge_service)
        )

        st.session_state[
            "agent_knowledge_service"
        ] = knowledge_service

        st.session_state[
            "agent_activation_revision"
        ] = manager.revision

    return st.session_state["ai_agent"]


def refresh_knowledge():

    """
    Refresh application resources without
    discarding published knowledge.
    """

    manager = get_snapshot_manager()

    invalidate_dependent_resources()

    st.session_state[REVISION_KEY] = (
        manager.revision
    )


def reset_knowledge():

    """
    Reload baseline files and discard the
    current session's publication history.
    """

    # Construct successfully before replacing
    # the existing manager.

    manager = KnowledgeSnapshotManager()

    invalidate_dependent_resources()

    st.session_state[MANAGER_KEY] = manager

    st.session_state[REVISION_KEY] = (
        manager.revision
    )

    return manager
