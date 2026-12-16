
import json
from html import escape

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from pyvis.network import Network

from services.knowledge_graph_service import (
    KnowledgeGraphService
)

from ui.components import (
    page_header,
    section_header
)


CATEGORY_COLORS = {
    "Customer": "#2563EB",
    "Portfolio": "#7C3AED",
    "Financial Product": "#D97706",
    "Asset Class": "#0D9488",
    "Other": "#64748B"
}


CATEGORY_LEVELS = {
    "Customer": 0,
    "Portfolio": 1,
    "Financial Product": 2,
    "Asset Class": 3,
    "Other": 4
}


def wrap_label(label, max_length=22):

    words = label.split()

    lines = []

    current = ""

    for word in words:

        candidate = (
            f"{current} {word}".strip()
        )

        if len(candidate) > max_length and current:

            lines.append(current)

            current = word

        else:

            current = candidate

    if current:

        lines.append(current)

    return "\n".join(lines)


def build_network(
        graph_data,
        layout="Hierarchical",
        show_edge_labels=True
):

    network = Network(
        height="650px",
        width="100%",
        directed=True,
        bgcolor="#FFFFFF",
        font_color="#0F172A",
        cdn_resources="in_line"
    )

    for node in graph_data["nodes"]:

        category = node["category"]

        color = CATEGORY_COLORS.get(
            category,
            CATEGORY_COLORS["Other"]
        )

        tooltip = (
            f'<b>{escape(node["label"])}</b>'
            f'<br>Category: {escape(category)}'
            f'<br>Asserted types: '
            f'{escape(", ".join(node["asserted_types"]))}'
            f'<br>URI: {escape(node["id"])}'
        )

        options = {
            "label": wrap_label(node["label"]),
            "title": tooltip,
            "shape": "box",
            "color": {
                "background": color,
                "border": color,
                "highlight": {
                    "background": color,
                    "border": "#0F172A"
                }
            },
            "font": {
                "color": "#FFFFFF",
                "size": 15,
                "face": "Arial"
            },
            "margin": 12,
            "borderWidth": 1
        }

        if layout == "Hierarchical":

            options["level"] = CATEGORY_LEVELS.get(
                category,
                4
            )

        network.add_node(
            node["id"],
            **options
        )

    for edge in graph_data["edges"]:

        inferred = (
                edge["knowledge_type"] == "inferred"
        )

        color = (
            "#0D9488"
            if inferred
            else "#64748B"
        )

        source_files = (
                ", ".join(edge["source_files"])
                or "No directly asserted source file"
        )

        tooltip = (
            f'<b>{escape(edge["relationship"])}</b>'
            f'<br>From: {escape(edge["source_label"])}'
            f'<br>To: {escape(edge["target_label"])}'
            f'<br>Knowledge type: '
            f'{escape(edge["knowledge_type"])}'
            f'<br>Source: {escape(source_files)}'
        )

        network.add_edge(
            edge["source"],
            edge["target"],
            label=(
                edge["relationship"]
                if show_edge_labels
                else ""
            ),
            title=tooltip,
            color=color,
            dashes=inferred,
            width=2.5 if inferred else 1.5,
            arrows="to",
            font={
                "size": 11,
                "color": color,
                "strokeWidth": 3,
                "strokeColor": "#FFFFFF",
                "align": "middle"
            }
        )

    options = {
        "interaction": {
            "hover": True,
            "navigationButtons": True,
            "keyboard": False,
            "dragNodes": True,
            "dragView": True,
            "zoomView": True,
            "multiselect": True
        },
        "edges": {
            "smooth": {
                "enabled": True,
                "type": "cubicBezier"
            }
        },
        "physics": {
            "enabled": layout == "Network"
        }
    }

    if layout == "Hierarchical":

        options["layout"] = {
            "hierarchical": {
                "enabled": True,
                "direction": "UD",
                "sortMethod": "directed",
                "levelSeparation": 160,
                "nodeSpacing": 210,
                "treeSpacing": 220
            }
        }

        options["edges"]["smooth"] = {
            "enabled": True,
            "type": "cubicBezier",
            "forceDirection": "vertical",
            "roundness": 0.4
        }

    else:

        options["physics"] = {
            "enabled": True,
            "solver": "barnesHut",
            "barnesHut": {
                "gravitationalConstant": -3500,
                "springLength": 180,
                "springConstant": 0.04,
                "avoidOverlap": 0.5
            },
            "stabilization": {
                "enabled": True,
                "iterations": 200
            }
        }

    network.set_options(
        json.dumps(options)
    )

    return network.generate_html(
        notebook=False
    )


def render_legend():

    columns = st.columns(4)

    for column, category in zip(
            columns,
            [
                "Customer",
                "Portfolio",
                "Financial Product",
                "Asset Class"
            ]
    ):

        color = CATEGORY_COLORS[category]

        column.markdown(
            f'<span style="color:{color};'
            f'font-size:18px;">●</span> '
            f'{category}',
            unsafe_allow_html=True
        )

    st.caption(
        "Solid gray edges = asserted relationships. "
        "Dashed teal edges = inferred relationships."
    )


def render_statistics(graph_data):

    statistics = graph_data["statistics"]

    columns = st.columns(4)

    columns[0].metric(
        "Business Entities",
        statistics["nodes"]
    )

    columns[1].metric(
        "Asserted Edges",
        statistics["asserted_edges"]
    )

    columns[2].metric(
        "Inferred Edges",
        statistics["inferred_edges"]
    )

    columns[3].metric(
        "Total Edges",
        statistics["edges"]
    )


def render_relationship_table(edges):

    if not edges:

        st.caption("No relationships to display.")

        return

    rows = []

    for edge in edges:

        rows.append({
            "Source": edge["source_label"],
            "Relationship": edge["relationship"],
            "Target": edge["target_label"],
            "Knowledge Type": edge["knowledge_type"],
            "Source Files": (
                    ", ".join(edge["source_files"])
                    or "Not directly asserted"
            )
        })

    st.dataframe(
        pd.DataFrame(rows),
        hide_index=True,
        use_container_width=True
    )


def render_entity_inspector(
        graph_service,
        graph_data,
        include_inferred
):

    section_header(
        "Entity Inspector",
        "Explore attributes, types, relationships "
        "and source provenance."
    )

    nodes = graph_data["nodes"]

    if not nodes:

        st.info("No business entities found.")

        return

    labels = {
        node["id"]: (
            f'{node["label"]} '
            f'({node["category"]})'
        )
        for node in nodes
    }

    selected = st.selectbox(
        "Select a business entity",
        options=list(labels),
        format_func=lambda uri: labels[uri],
        key="kg_entity_selector"
    )

    details = graph_service.get_entity_details(
        selected,
        include_inferred
    )

    st.markdown(
        f'### {details["label"]}'
    )

    st.write(
        "**Category:**",
        details["category"]
    )

    st.code(
        details["uri"],
        language="text"
    )

    type_columns = st.columns(2)

    with type_columns[0]:

        st.markdown("**Asserted Types**")

        for item in details["asserted_types"]:

            st.write(item)

    with type_columns[1]:

        st.markdown("**Inferred Types**")

        if details["inferred_types"]:

            for item in details["inferred_types"]:

                st.write(item)

        else:

            st.caption(
                "None displayed."
            )

    st.divider()

    st.markdown("#### Business Attributes")

    if details["attributes"]:

        rows = []

        for item in details["attributes"]:

            rows.append({
                "Attribute": item["attribute"],
                "Value": item["value"],
                "Datatype": (
                        item["datatype"]
                        or "Plain literal"
                ),
                "Source Files": ", ".join(
                    item["source_files"]
                )
            })

        st.dataframe(
            pd.DataFrame(rows),
            hide_index=True,
            use_container_width=True
        )

    else:

        st.caption(
            "No literal attributes recorded."
        )

    # Limit relationship tables to the
    # currently visible graph projection.

    visible_edges = {
        (
            edge["source"],
            edge["predicate_uri"],
            edge["target"]
        )
        for edge in graph_data["edges"]
    }

    def is_visible(edge):

        return (
            edge["source"],
            edge["predicate_uri"],
            edge["target"]
        ) in visible_edges

    st.markdown("#### Outgoing Relationships")

    render_relationship_table([
        edge
        for edge in details["outgoing_relationships"]
        if is_visible(edge)
    ])

    st.markdown("#### Incoming Relationships")

    render_relationship_table([
        edge
        for edge in details["incoming_relationships"]
        if is_visible(edge)
    ])


def render_graph_summary(graph_data):

    section_header(
        "Graph Summary",
        "Business entities and relationships "
        "in the selected graph projection."
    )

    categories = graph_data["statistics"]["categories"]

    category_rows = [
        {
            "Entity Category": category,
            "Count": count
        }
        for category, count in sorted(
            categories.items()
        )
    ]

    st.dataframe(
        pd.DataFrame(category_rows),
        hide_index=True,
        use_container_width=True
    )

    st.markdown("#### Business Relationships")

    render_relationship_table(
        graph_data["edges"]
    )

    st.download_button(
        "Download Graph Data",
        data=json.dumps(
            graph_data,
            indent=2,
            ensure_ascii=False
        ),
        file_name="aurora-knowledge-graph.json",
        mime="application/json"
    )


def render(service):

    page_header(
        "Knowledge Graph Explorer",
        "Explore connected business entities, "
        "asserted facts and inferred knowledge."
    )

    graph_service = KnowledgeGraphService(
        service
    )

    customers = graph_service.get_customers()

    customer_labels = {
        None: "All customers"
    }

    customer_labels.update({
        item["customer_id"]: (
            f'{item["customer_name"]} '
            f'({item["customer_id"]})'
        )
        for item in customers
    })

    filter_columns = st.columns([2, 2, 1])

    with filter_columns[0]:

        customer_id = st.selectbox(
            "Customer",
            options=list(customer_labels),
            format_func=lambda value: (
                customer_labels[value]
            ),
            key="kg_customer_filter"
        )

    with filter_columns[1]:

        mode = st.radio(
            "Knowledge Mode",
            options=[
                "Asserted only",
                "Asserted + Inferred"
            ],
            horizontal=True,
            key="kg_knowledge_mode"
        )

    with filter_columns[2]:

        layout = st.selectbox(
            "Layout",
            options=[
                "Hierarchical",
                "Network"
            ],
            key="kg_layout"
        )

    show_edge_labels = st.checkbox(
        "Show relationship labels",
        value=True,
        key="kg_edge_labels"
    )

    include_inferred = (
            mode == "Asserted + Inferred"
    )

    graph_data = graph_service.get_graph_data(
        customer_id=customer_id,
        include_inferred=include_inferred
    )

    render_statistics(graph_data)

    st.divider()

    tabs = st.tabs([
        "Interactive Graph",
        "Entity Inspector",
        "Graph Summary"
    ])

    with tabs[0]:

        section_header(
            "Business Knowledge Graph",
            "Navigate the connected knowledge "
            "of Aurora Wealth."
        )

        render_legend()

        if graph_data["nodes"]:

            graph_html = build_network(
                graph_data,
                layout=layout,
                show_edge_labels=show_edge_labels
            )

            components.html(
                graph_html,
                height=680,
                scrolling=False
            )

        else:

            st.info(
                "No entities match the selected filter."
            )

        st.caption(
            "Hover over nodes and edges for details. "
            "Use the mouse wheel to zoom and drag "
            "the canvas to navigate."
        )

        st.info(
            "The visualization displays a selected "
            "business projection of the RDF graph, "
            "not every RDF or OWL triple."
        )

    with tabs[1]:

        render_entity_inspector(
            graph_service,
            graph_data,
            include_inferred
        )

    with tabs[2]:

        render_graph_summary(
            graph_data
        )
