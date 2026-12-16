
import streamlit as st


def page_header(title, description):

    st.title(title)

    st.caption(description)

    st.divider()


def section_header(title, description=None):

    st.subheader(title)

    if description:

        st.caption(description)


def render_validation_status(pipeline_result):

    status = pipeline_result.get(
        "status",
        "UNKNOWN"
    )

    if status == "ACCEPTED":

        st.success(
            "Semantic knowledge validation: ACCEPTED"
        )

    elif status == "REJECTED":

        st.error(
            "Semantic knowledge validation: REJECTED"
        )

    else:

        st.warning(
            f"Semantic knowledge validation: {status}"
        )


def render_knowledge_type(knowledge_type):

    if knowledge_type == "asserted":

        st.info("Asserted knowledge")

    elif knowledge_type == "inferred":

        st.success("Inferred knowledge")

    elif knowledge_type == "not_established":

        st.warning(
            "Not established by available knowledge"
        )

    else:

        st.caption(str(knowledge_type))


def render_placeholder(title, description):

    page_header(title, description)

    st.info(
        "This module will be implemented "
        "in an upcoming Lab 6.6 exercise."
    )
