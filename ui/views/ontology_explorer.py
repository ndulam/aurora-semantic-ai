
import json

import pandas as pd
import streamlit as st

from services.ontology_service import OntologyService

from ui.components import (
    page_header,
    section_header
)


def dot_quote(value):

    return json.dumps(str(value))


def build_hierarchy_diagram(ontology):

    lines = [
        "digraph ClassHierarchy {",
        "rankdir=BT;",
        'graph [bgcolor="transparent"];',
        'node [shape=box, style="rounded,filled", '
        'fillcolor="#DBEAFE", color="#64748B", '
        'fontname="Arial", fontcolor="#0F172A"];',
        'edge [color="#64748B", '
        'arrowhead="empty", fontname="Arial"];'
    ]

    for item in ontology.get_classes():

        lines.append(
            f'{dot_quote(item["uri"])} '
            f'[label={dot_quote(item["class"])}];'
        )

    for item in ontology.get_class_hierarchy():

        child = dot_quote(
            item["child_uri"]
        )

        parent = dot_quote(
            item["parent_uri"]
        )

        lines.append(
            f'{child} -> {parent} '
            '[label="is a"];'
        )

    lines.append("}")

    return "\n".join(lines)


def build_domain_diagram(ontology):

    lines = [
        "digraph DomainModel {",
        "rankdir=TB;",
        'graph [bgcolor="transparent", '
        'nodesep=0.5, ranksep=0.8];',
        'node [shape=box, style="rounded,filled", '
        'fillcolor="#DBEAFE", color="#64748B", '
        'fontname="Arial", fontcolor="#0F172A"];',
        'edge [color="#64748B", '
        'fontname="Arial", fontsize=10];'
    ]

    chain_properties = {
        chain["conclusion"]
        for chain in ontology.get_property_chains()
    }

    for item in ontology.get_object_properties():

        # This visualization handles properties
        # with one named domain and one named range.

        if (
                len(item["domain"]) != 1
                or len(item["range"]) != 1
        ):

            continue

        domain = dot_quote(
            item["domain"][0]
        )

        target = dot_quote(
            item["range"][0]
        )

        label = dot_quote(
            item["property"]
        )

        if item["property"] in chain_properties:

            style = (
                'style=dashed, '
                'color="#0D9488", '
                'fontcolor="#0D9488", '
                'constraint=false'
            )

        else:

            style = 'style=solid'

        lines.append(
            f'{domain} -> {target} '
            f'[label={label}, {style}];'
        )

    lines.append("}")

    return "\n".join(lines)


def render_property_table(properties):

    rows = []

    for item in properties:

        rows.append({
            "Property": item["property"],
            "Domain": ", ".join(item["domain"]),
            "Range": ", ".join(item["range"]),
            "Definition": (
                    item["definition"]
                    or "Not documented"
            )
        })

    st.dataframe(
        pd.DataFrame(
            rows,
            columns=[
                "Property",
                "Domain",
                "Range",
                "Definition"
            ]
        ),
        hide_index=True,
        use_container_width=True
    )


def render_overview(ontology):

    section_header(
        "Business Domain Model",
        "Relationships formally defined "
        "between business concepts."
    )

    st.graphviz_chart(
        build_domain_diagram(ontology)
    )

    st.caption(
        "Solid edges represent ordinary property "
        "definitions. Dashed edges identify "
        "properties with property-chain axioms."
    )

    st.info(
        "Domain and range define the semantic "
        "interpretation of a property. They are "
        "not equivalent to database validation "
        "constraints."
    )

    st.divider()

    section_header("Ontology Metadata")

    metadata = ontology.get_metadata()

    st.write(
        "**Namespace:**",
        metadata["namespace"]
    )

    for item in metadata["ontologies"]:

        st.write(
            "**Ontology IRI:**",
            item["ontology_iri"]
        )

        st.write(
            "**Version IRI:**",
            ", ".join(item["version_iri"])
            or "Not specified"
        )

        if item["version_info"]:

            st.write(
                "**Version information:**",
                ", ".join(item["version_info"])
            )

        for comment in item["comments"]:

            st.write(comment)


def render_classes(ontology):

    section_header(
        "Business Glossary",
        "Class definitions extracted from "
        "the asserted ontology."
    )

    rows = []

    for item in ontology.get_classes():

        rows.append({
            "Business Concept": item["class"],
            "Definition": (
                    item["definition"]
                    or "Not documented"
            ),
            "Superclass": (
                    ", ".join(item["superclasses"])
                    or "None explicitly declared"
            )
        })

    st.dataframe(
        pd.DataFrame(rows),
        hide_index=True,
        use_container_width=True
    )

    st.divider()

    section_header(
        "Class Hierarchy",
        "Explicit subclass relationships."
    )

    st.graphviz_chart(
        build_hierarchy_diagram(ontology)
    )

    st.caption(
        "Arrows point from a subclass "
        "to its superclass."
    )

    st.divider()

    section_header("Inspect a Business Concept")

    classes = ontology.get_classes()

    if not classes:

        st.info("No domain classes found.")

        return

    selected = st.selectbox(
        "Select a class",
        options=[
            item["class"]
            for item in classes
        ],
        key="ontology_class_selector"
    )

    details = next(
        item
        for item in classes
        if item["class"] == selected
    )

    st.write(
        "**Definition:**",
        details["definition"]
        or "Not documented"
    )

    st.write(
        "**Superclass:**",
        ", ".join(details["superclasses"])
        or "None explicitly declared"
    )

    st.code(
        details["uri"],
        language="text"
    )

    outgoing = [
        item
        for item in ontology.get_object_properties()
        if selected in item["domain"]
    ]

    incoming = [
        item
        for item in ontology.get_object_properties()
        if selected in item["range"]
    ]

    attributes = [
        item
        for item in ontology.get_data_properties()
        if selected in item["domain"]
    ]

    st.markdown("#### Declared outgoing relationships")

    render_property_table(outgoing)

    st.markdown("#### Declared incoming relationships")

    render_property_table(incoming)

    st.markdown("#### Directly declared attributes")

    render_property_table(attributes)

    st.caption(
        "This inspector shows direct domain and "
        "range declarations, not inherited or "
        "inferred property applicability."
    )


def render_relationships(ontology):

    section_header(
        "Object Properties",
        "Formal relationships between "
        "business entities."
    )

    render_property_table(
        ontology.get_object_properties()
    )

    st.divider()

    st.markdown("#### Understanding domain and range")

    st.write(
        "A property's domain describes the type "
        "of its subject. Its range describes "
        "the type of its object."
    )

    st.code(
        "Customer --ownsPortfolio--> Portfolio",
        language="text"
    )

    st.warning(
        "OWL domain and range axioms support "
        "logical inference. Use SHACL when "
        "you need to enforce data requirements."
    )


def render_attributes(ontology):

    section_header(
        "Data Properties",
        "Attributes that associate business "
        "entities with literal values."
    )

    render_property_table(
        ontology.get_data_properties()
    )

    st.divider()

    st.markdown("#### Understanding data properties")

    st.code(
        'Customer --customerName--> "John Smith"',
        language="text"
    )

    st.write(
        "Unlike object properties, data properties "
        "connect individuals to literal values "
        "such as strings and numbers."
    )


def render_axioms(ontology):

    section_header(
        "Property-Chain Axioms",
        "Formal semantics that allow the "
        "reasoning engine to derive new relationships."
    )

    explanations = {

        "portfolioHasExposureTo": (
            "If a portfolio holds a financial product, "
            "and that product provides exposure to an "
            "asset class, then the portfolio has "
            "exposure to that asset class."
        ),

        "customerHasExposureTo": (
            "If a customer owns a portfolio, "
            "and that portfolio has exposure to an "
            "asset class, then the customer has "
            "exposure to that asset class."
        )
    }

    chains = ontology.get_property_chains()

    if not chains:

        st.info("No property-chain axioms found.")

        return

    for index, chain in enumerate(chains, start=1):

        with st.container(border=True):

            st.markdown(
                f"#### Axiom {index}: "
                f'{chain["conclusion"]}'
            )

            st.code(
                chain["expression"],
                language="text"
            )

            explanation = explanations.get(
                chain["conclusion"]
            )

            # Only display the teaching explanation
            # when the expected chain also matches.

            expected_chains = {
                "portfolioHasExposureTo": [
                    "holdsProduct",
                    "providesExposureTo"
                ],
                "customerHasExposureTo": [
                    "ownsPortfolio",
                    "portfolioHasExposureTo"
                ]
            }

            if (
                    explanation
                    and chain["premises"]
                    == expected_chains.get(
                chain["conclusion"]
            )
            ):

                st.write(explanation)

            st.markdown("**Ordered premises**")

            for position, premise in enumerate(
                    chain["premises"],
                    start=1
            ):

                st.write(
                    f"{position}. {premise}"
                )

            st.markdown("**Derived relationship**")

            st.success(
                chain["conclusion"]
            )

    st.info(
        "These axioms are interpreted by the "
        "semantic reasoning engine. An LLM "
        "is not required to execute them."
    )


def render_source(service):

    section_header(
        "Machine-Readable Ontology",
        "Inspect the Turtle representation "
        "of the loaded schema snapshot."
    )

    schema_graph = next(
        (
            graph
            for path, graph
            in service.source_graphs.items()
            if path.replace("\\", "/").endswith(
            "/aurora-schema.ttl"
        )
        ),
        None
    )

    if schema_graph is None:

        st.warning(
            "The default schema graph was "
            "not found in the loaded sources."
        )

        return

    source = schema_graph.serialize(
        format="turtle"
    )

    st.metric(
        "Schema triples",
        len(schema_graph)
    )

    st.download_button(
        "Download Ontology",
        data=source,
        file_name="aurora-schema.ttl",
        mime="text/turtle"
    )

    st.code(
        source,
        language="turtle",
        line_numbers=True
    )

    st.caption(
        "This is a serialization of the loaded "
        "schema graph, not necessarily the "
        "original file formatting."
    )


def render(service):

    page_header(
        "Ontology Explorer",
        "Explore the formal business semantics "
        "of Aurora Wealth."
    )

    ontology = OntologyService(
        service.asserted
    )

    statistics = ontology.get_statistics()

    columns = st.columns(4)

    columns[0].metric(
        "Classes",
        statistics["classes"]
    )

    columns[1].metric(
        "Object Properties",
        statistics["object_properties"]
    )

    columns[2].metric(
        "Data Properties",
        statistics["data_properties"]
    )

    columns[3].metric(
        "Property Chains",
        statistics["property_chains"]
    )

    st.divider()

    tabs = st.tabs([
        "Overview",
        "Classes",
        "Relationships",
        "Attributes",
        "Axioms",
        "Source"
    ])

    with tabs[0]:

        render_overview(ontology)

    with tabs[1]:

        render_classes(ontology)

    with tabs[2]:

        render_relationships(ontology)

    with tabs[3]:

        render_attributes(ontology)

    with tabs[4]:

        render_axioms(ontology)

    with tabs[5]:

        render_source(service)
