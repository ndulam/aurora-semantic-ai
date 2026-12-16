
import json
from html import escape

import streamlit as st
import streamlit.components.v1 as components

from pyvis.network import Network

from services.context_explorer_service import (
    ContextExplorerService,
)


NODE_COLORS = {
    "Customer": "#3B65D8",
    "Portfolio": "#8050D5",
    "Financial Product": "#D99A32",
    "Asset Class": "#45988C",
    "Other": "#94A3B8",
}

NODE_LEVELS = {
    "Customer": 0,
    "Portfolio": 1,
    "Financial Product": 2,
    "Asset Class": 3,
    "Other": 4,
}


def render_context_explorer(knowledge_service):

    explorer = ContextExplorerService(
        knowledge_service
    )

    st.title("Context Engineering Explorer")

    st.caption(
        "Construct task-specific enterprise knowledge "
        "with evidence, semantic conclusions and provenance."
    )

    st.divider()

    customers = explorer.get_customers()
    assets = explorer.get_asset_classes()

    if not customers:
        st.warning("No customers are available.")
        return

    col1, col2, col3 = st.columns([2, 2, 2])

    with col1:

        scope = st.selectbox(
            "Context scope",
            [
                "Exposure explanation",
                "Customer overview",
            ],
            key="ctx_scope",
        )

    with col2:

        customer = st.selectbox(
            "Customer",
            customers,
            format_func=lambda item: (
                f"{item['customer_name']} "
                f"({item['customer_id']})"
            ),
            key="ctx_customer",
        )

    customer_id = customer["customer_id"]
    customer_name = customer["customer_name"]

    with col3:

        asset_class = st.selectbox(
            "Asset class",
            assets,
            disabled=scope == "Customer overview",
            key="ctx_asset",
        )

    if scope == "Exposure explanation":

        if asset_class is None:
            st.warning("No asset classes are available.")
            return

        result = explorer.build_exposure_context(
            customer_id,
            asset_class,
        )

        st.info(
            f"Task: Explain whether {customer_name} "
            f"has {asset_class} exposure."
        )

    else:

        result = explorer.build_customer_context(
            customer_id
        )

        st.info(
            f"Task: Assemble a knowledge overview "
            f"for {customer_name}."
        )

    metrics = result["metrics"]

    columns = st.columns(5)

    columns[0].metric(
        "Full Graph",
        metrics["full_graph_triples"],
    )

    columns[1].metric(
        "Context Triples",
        metrics["context_triples"],
    )

    columns[2].metric(
        "Asserted",
        metrics["asserted_triples"],
    )

    columns[3].metric(
        "Inferred",
        metrics["inferred_triples"],
    )

    columns[4].metric(
        "Evidence Paths",
        metrics["evidence_path_count"],
    )

    st.divider()

    tabs = st.tabs([
        "Context Overview",
        "Context Graph",
        "Evidence & Provenance",
        "Context Payload",
        "Context Comparison",
    ])

    with tabs[0]:
        render_overview(result, scope)

    with tabs[1]:
        render_graph(result)

    with tabs[2]:
        render_evidence(result)

    with tabs[3]:
        render_payload(result)

    with tabs[4]:
        render_comparison(result)


def render_overview(result, scope):

    st.subheader("Context Construction")

    st.caption(
        "The context is assembled from the approved "
        "enterprise knowledge snapshot."
    )

    payload = result["payload"]
    metrics = result["metrics"]

    if scope == "Exposure explanation":

        if payload["established"]:

            st.success(
                "Exposure established — "
                f"{payload['knowledge_type']}"
            )

        else:

            st.warning(
                "Exposure is not established by "
                "the available knowledge."
            )

        st.write(payload["explanation"])

    else:

        st.success(
            "Customer knowledge context constructed."
        )

    left, right = st.columns([1, 1])

    with left:

        st.graphviz_chart("""
        digraph ContextPipeline {

            rankdir=TB;

            node [
                shape=box,
                style="rounded,filled",
                fontname="Arial",
                color="#64748B",
                fillcolor="#DBEAFE"
            ];

            Task [
                label="Business Task"
            ];

            Entity [
                label="Customer / Asset Selection"
            ];

            Knowledge [
                label="Approved Knowledge Graph"
            ];

            Evidence [
                label="Relevant Facts and Conclusions"
            ];

            Enrichment [
                label="Axioms and Provenance"
            ];

            Context [
                label="Structured Context Package",
                fillcolor="#CCFBF1"
            ];

            Task -> Entity;
            Entity -> Knowledge;
            Knowledge -> Evidence;
            Evidence -> Enrichment;
            Enrichment -> Context;
        }
        """)

    with right:

        stages = [
            (
                "1. Task identification",
                "Determine the scope of the business question."
            ),
            (
                "2. Entity selection",
                "Identify the customer and relevant asset class."
            ),
            (
                "3. Knowledge selection",
                "Retrieve task-relevant enterprise relationships."
            ),
            (
                "4. Semantic enrichment",
                "Include established conclusions and evidence."
            ),
            (
                "5. Context packaging",
                "Serialize the context for downstream consumption."
            ),
        ]

        for title, description in stages:

            st.markdown(f"**{title}**")
            st.write(description)

    st.divider()

    st.subheader("Context Composition")

    st.dataframe(
        [
            {
                "Knowledge type": "Asserted relationships",
                "Triples": metrics["asserted_triples"],
            },
            {
                "Knowledge type": "Inferred relationships",
                "Triples": metrics["inferred_triples"],
            },
        ],
        hide_index=True,
        use_container_width=True,
    )

    st.metric(
        "Graph Triple Count Reduction",
        f"{metrics['reduction_percentage']:.2f}%",
    )

    st.caption(
        "Reduction compares RDF triple counts. "
        "It does not measure token savings or answer quality."
    )

    st.subheader("Context Limitations")

    for limitation in payload.get("limitations", []):
        st.write(f"- {limitation}")


def render_graph(result):

    st.subheader("Task-Specific Context Graph")

    st.caption(
        "Solid gray edges are asserted relationships. "
        "Dashed teal edges are inferred relationships."
    )

    graph = result["graph"]

    if not graph["nodes"]:

        st.warning(
            "No supporting exposure subgraph "
            "is established for this task."
        )

        st.info(
            "An empty evidence graph does not establish "
            "that the exposure is absent."
        )

        return

    show_labels = st.checkbox(
        "Show relationship labels",
        value=True,
        key="ctx_graph_labels",
    )

    legend = st.columns(4)

    for column, category in zip(
            legend,
            [
                "Customer",
                "Portfolio",
                "Financial Product",
                "Asset Class",
            ],
    ):

        with column:

            st.markdown(
                f"<span style='color:"
                f"{NODE_COLORS[category]}'>●</span> "
                f"{category}",
                unsafe_allow_html=True,
            )

    network = Network(
        height="650px",
        width="100%",
        directed=True,
        bgcolor="#FFFFFF",
        cdn_resources="in_line",
    )

    for node in graph["nodes"]:

        category = node["category"]

        network.add_node(
            node["id"],
            label=node["label"],
            title=escape(
                f"{category}: {node['label']}"
            ),
            color=NODE_COLORS.get(
                category, "#94A3B8"
            ),
            shape="box",
            level=NODE_LEVELS.get(category, 4),
            font={"color": "#111827", "size": 16},
            margin=12,
        )

    for edge in graph["edges"]:

        inferred = (
                edge["knowledge_type"] == "inferred"
        )

        source_files = ", ".join(
            edge["source_files"]
        )

        tooltip = (
            f"{edge['predicate']} | "
            f"{edge['knowledge_type']} | "
            f"{source_files or 'Derived relationship'}"
        )

        network.add_edge(
            edge["source"],
            edge["target"],
            label=(
                edge["predicate"]
                if show_labels
                else ""
            ),
            title=escape(tooltip),
            color=(
                "#0D9488"
                if inferred
                else "#64748B"
            ),
            dashes=inferred,
            width=2 if inferred else 1.5,
            arrows="to",
        )

    network.set_options(json.dumps({
        "layout": {
            "hierarchical": {
                "enabled": True,
                "direction": "UD",
                "sortMethod": "directed",
                "levelSeparation": 130,
                "nodeSpacing": 220,
                "treeSpacing": 250,
            }
        },
        "physics": {
            "enabled": False,
        },
        "interaction": {
            "navigationButtons": True,
            "hover": True,
            "zoomView": True,
        },
        "edges": {
            "smooth": {
                "enabled": True,
                "type": "cubicBezier",
                "forceDirection": "vertical",
                "roundness": 0.35,
            },
            "font": {
                "size": 12,
                "align": "middle",
            },
        },
    }))

    components.html(
        network.generate_html(),
        height=670,
        scrolling=False,
    )

    st.subheader("Context Relationships")

    rows = []

    for edge in graph["edges"]:

        rows.append({
            "Subject": edge["subject"],
            "Relationship": edge["predicate"],
            "Object": edge["object"],
            "Knowledge Type": edge["knowledge_type"],
            "Source": ", ".join(
                edge["source_files"]
            ) or "Derived relationship",
        })

    st.dataframe(
        rows,
        hide_index=True,
        use_container_width=True,
    )


def render_evidence(result):

    st.subheader("Evidence and Provenance")

    for explanation in result["explanations"]:

        asset = explanation["asset_class"]

        with st.container(border=True):

            st.markdown(f"### {asset} Exposure")

            if not explanation["established"]:

                st.warning(
                    "Exposure not established."
                )

                st.write(explanation["explanation"])
                continue

            st.success(
                f"Conclusion established — "
                f"{explanation['knowledge_type']}"
            )

            st.write(explanation["explanation"])

            paths = explanation["evidence_paths"]

            if not paths:

                st.info(
                    "No supporting product path "
                    "was reconstructed."
                )

            for index, path in enumerate(paths, 1):

                with st.expander(
                        f"Evidence Path {index} — "
                        f"{path['product_name']}",
                        expanded=index == 1,
                ):

                    st.write(
                        f"Portfolio: {path['portfolio_id']}"
                    )

                    for fact in path["supporting_facts"]:

                        subject = local_name(
                            fact["subject"]
                        )

                        predicate = local_name(
                            fact["predicate"]
                        )

                        obj = local_name(
                            fact["object"]
                        )

                        st.info(
                            f"{subject} — "
                            f"{predicate} — {obj}"
                        )

                        st.caption(
                            "Knowledge type: "
                            f"{fact['knowledge_type']}"
                        )

                        st.caption(
                            "Source: "
                            + (
                                    ", ".join(
                                        fact["source_files"]
                                    )
                                    or "No direct source"
                            )
                        )

            st.markdown("**Supporting Semantic Axioms**")

            axioms = explanation["supporting_axioms"]

            if result["payload"]["context_type"] == (
                    "exposure_explanation"
            ):

                axioms = result["payload"][
                    "supporting_axioms"
                ]

            for axiom in axioms:

                expression = (
                        " o ".join(axiom["premises"])
                        + " -> "
                        + axiom["conclusion"]
                )

                st.code(expression, language="text")

                st.caption(
                    "Ontology source: "
                    + (
                            ", ".join(
                                axiom.get("source_files", [])
                            )
                            or "Source not reconstructed"
                    )
                )


def render_payload(result):

    st.subheader("Structured Context Payload")

    st.caption(
        "Inspect the machine-readable context that "
        "can be supplied to downstream AI services."
    )

    metrics = result["metrics"]

    col1, col2 = st.columns(2)

    col1.metric(
        "JSON Characters",
        f"{metrics['payload_characters']:,}",
    )

    col2.metric(
        "JSON UTF-8 Bytes",
        f"{metrics['payload_bytes']:,}",
    )

    json_tab, turtle_tab = st.tabs([
        "JSON Context",
        "RDF Context Graph",
    ])

    with json_tab:

        st.code(
            result["payload_json"],
            language="json",
        )

        st.download_button(
            "Download JSON Context",
            data=result["payload_json"],
            file_name="aurora-context.json",
            mime="application/json",
            key="ctx_download_json",
        )

    with turtle_tab:

        st.code(
            result["turtle"],
            language="turtle",
        )

        st.download_button(
            "Download Context Graph",
            data=result["turtle"],
            file_name="aurora-context.ttl",
            mime="text/turtle",
            key="ctx_download_turtle",
        )

    st.info(
        "The JSON payload contains explanations, "
        "axioms, provenance and limitations in addition "
        "to the relationships represented in RDF."
    )


def render_comparison(result):

    st.subheader("Knowledge Scope Comparison")

    metrics = result["metrics"]

    full_count = metrics["full_graph_triples"]
    asserted = metrics["asserted_triples"]
    inferred = metrics["inferred_triples"]
    context_count = metrics["context_triples"]

    rows = [
        {
            "Knowledge Scope": "Full reasoned graph",
            "Triples": full_count,
            "Purpose": "Enterprise knowledge snapshot",
        },
        {
            "Knowledge Scope": "Asserted context",
            "Triples": asserted,
            "Purpose": "Relevant explicit relationships",
        },
        {
            "Knowledge Scope": "Reasoned context",
            "Triples": context_count,
            "Purpose": "Relevant facts and conclusions",
        },
    ]

    st.dataframe(
        rows,
        hide_index=True,
        use_container_width=True,
    )

    for row in rows:

        st.markdown(
            f"**{row['Knowledge Scope']}** "
            f"— {row['Triples']} triples"
        )

        fraction = (
            row["Triples"] / full_count
            if full_count
            else 0.0
        )

        st.progress(
            min(max(fraction, 0.0), 1.0)
        )

    st.divider()

    col1, col2 = st.columns(2)

    col1.metric(
        "Triples Excluded",
        full_count - context_count,
        )

    col2.metric(
        "Graph Reduction",
        f"{metrics['reduction_percentage']:.2f}%",
    )

    st.markdown("### Context Enrichment")

    st.write(
        f"The selected context contains {asserted} "
        f"asserted relationships and {inferred} "
        f"inferred relationships."
    )

    st.warning(
        "Smaller context is not automatically better. "
        "The context must contain sufficient evidence "
        "to support the requested task."
    )


def local_name(value):

    return (
        str(value)
        .rsplit("#", 1)[-1]
        .rsplit("/", 1)[-1]
    )
