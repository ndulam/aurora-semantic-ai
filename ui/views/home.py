
import streamlit as st

from rdflib import RDF, OWL, Namespace, URIRef

from services.openai_tool_definitions import (
    build_tool_definitions
)

from ui.components import (
    page_header,
    section_header,
    render_validation_status
)

AW = Namespace("https://example.org/aurora#")


MODULES = [

    (
        "Ontology Explorer",
        "Explore business concepts, class hierarchies, "
        "relationships and formal semantic axioms."
    ),

    (
        "Knowledge Graph",
        "Explore customers, portfolios, financial "
        "products and their connected relationships."
    ),

    (
        "Reasoning Explorer",
        "Discover knowledge derived from existing "
        "facts using formal semantic rules."
    ),

    (
        "Validation Center",
        "Inspect SHACL requirements and understand "
        "why invalid business data is rejected."
    ),

    (
        "Context Explorer",
        "Extract task-specific knowledge, evidence "
        "paths, supporting axioms and provenance."
    ),

    (
        "AI Assistant",
        "Ask business questions and inspect live "
        "OpenAI tool execution and grounded answers."
    ),

    (
        "AI Comparison Lab",
        "Compare standalone LLMs, context-grounded "
        "LLMs and semantic AI agents."
    )
]


def get_dashboard_metrics(service):

    asserted = service.asserted

    reasoned = service.reasoned

    classes = {
        entity
        for entity in asserted.subjects(
            RDF.type,
            OWL.Class
        )
        if isinstance(entity, URIRef)
           and str(entity).startswith(str(AW))
    }

    individuals = {
        entity
        for entity in asserted.subjects(
            RDF.type,
            OWL.NamedIndividual
        )
        if isinstance(entity, URIRef)
           and str(entity).startswith(str(AW))
    }

    inferred = set(reasoned) - set(asserted)

    return {
        "ontology_classes": len(classes),
        "named_individuals": len(individuals),
        "asserted_triples": len(asserted),
        "reasoned_triples": len(reasoned),
        "inferred_triples": len(inferred),
        "knowledge_tools": len(
            build_tool_definitions(service)
        )
    }


def render(service):

    page_header(
        "Aurora Wealth",
        "Enterprise Semantic AI Platform"
    )

    st.markdown(
        "## From Data to Knowledge to Intelligence"
    )

    st.write(
        "An interactive platform demonstrating how "
        "ontologies, knowledge graphs, semantic reasoning, "
        "validation and context engineering work together "
        "to power explainable enterprise AI."
    )

    metrics = get_dashboard_metrics(service)

    row1 = st.columns(3)

    row1[0].metric(
        "Ontology Classes",
        metrics["ontology_classes"]
    )

    row1[1].metric(
        "Named Individuals",
        metrics["named_individuals"]
    )

    row1[2].metric(
        "Asserted Triples",
        metrics["asserted_triples"]
    )

    row2 = st.columns(3)

    row2[0].metric(
        "Reasoned Triples",
        metrics["reasoned_triples"]
    )

    row2[1].metric(
        "New Inferred Triples",
        metrics["inferred_triples"]
    )

    row2[2].metric(
        "Knowledge Tools",
        metrics["knowledge_tools"]
    )

    render_validation_status(
        service.get_validation_status()
    )

    st.divider()

    section_header(
        "Explore the Platform",
        "Each module demonstrates a distinct "
        "enterprise architectural capability."
    )

    for index in range(0, len(MODULES), 2):

        columns = st.columns(2)

        for offset, column in enumerate(columns):

            module_index = index + offset

            if module_index >= len(MODULES):

                continue

            title, description = MODULES[module_index]

            with column:

                with st.container(border=True):

                    st.subheader(title)

                    st.write(description)

                    if st.button(
                            f"Open {title}",
                            key=f"home_module_{module_index}",
                            use_container_width=True
                    ):

                        st.session_state[
                            "pending_navigation"
                        ] = title

                        st.rerun()

    st.divider()

    section_header("Our Architecture")

    st.graphviz_chart("""
        digraph AuroraArchitecture {

            rankdir=TB;

            graph [
                bgcolor="transparent",
                nodesep=0.35,
                ranksep=0.5
            ];

            node [
                shape=box,
                style="rounded,filled",
                fontname="Arial",
                color="#94A3B8",
                fillcolor="#F1F5F9",
                fontcolor="#0F172A",
                margin=0.18
            ];

            edge [
                color="#64748B",
                fontname="Arial"
            ];

            User [
                label="Business User"
            ];

            UI [
                label="Streamlit Application",
                fillcolor="#DBEAFE"
            ];

            Agent [
                label="OpenAI Agent",
                fillcolor="#DBEAFE"
            ];

            Tools [
                label="Knowledge Tools"
            ];

            Service [
                label="Enterprise Knowledge Service"
            ];

            Pipeline [
                label="Semantic Pipeline",
                fillcolor="#CCFBF1"
            ];

            Reasoning [
                label="OWL-RL Reasoning"
            ];

            Validation [
                label="SHACL Validation"
            ];

            Graph [
                label="RDF Knowledge Graph",
                fillcolor="#CCFBF1"
            ];

            Ontology [
                label="Ontology"
            ];

            Data [
                label="Business Data"
            ];

            User -> UI [dir=both];

            UI -> Agent [dir=both];

            UI -> Service [dir=both];

            Agent -> Tools [dir=both];

            Tools -> Service [dir=both];

            Service -> Pipeline [dir=both];

            Pipeline -> Reasoning;

            Pipeline -> Validation;

            Pipeline -> Graph [dir=both];

            Ontology -> Graph;

            Data -> Graph;

            {rank=same; Reasoning; Validation;}

            {rank=same; Ontology; Data;}
        }
    """)

    st.caption(
        "Aurora Wealth is a fictional enterprise "
        "learning and demonstration platform."
    )
