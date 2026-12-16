
import json
from html import escape

import pandas as pd
import streamlit as st

from services.reasoning_explorer_service import (
    ReasoningExplorerService
)

from ui.components import (
    page_header,
    section_header
)


def render_statistics(explorer):

    statistics = explorer.get_statistics()

    columns = st.columns(4)

    columns[0].metric(
        "Asserted Triples",
        statistics["asserted_triples"]
    )

    columns[1].metric(
        "Reasoned Triples",
        statistics["reasoned_triples"]
    )

    columns[2].metric(
        "New Entailments",
        statistics["inferred_triples"]
    )

    columns[3].metric(
        "Business Exposure Inferences",
        statistics["business_exposure_inferences"]
    )


def render_overview(explorer):

    section_header(
        "Knowledge Expansion",
        "Compare explicitly recorded knowledge "
        "with logically derived knowledge."
    )

    statistics = explorer.get_statistics()

    columns = st.columns(2)

    columns[0].metric(
        "Graph Expansion Factor",
        f'{statistics["expansion_factor"]}x'
    )

    seconds = statistics["reasoning_seconds"]

    columns[1].metric(
        "Reasoning Time",
        f"{seconds:.4f} seconds"
        if seconds is not None
        else "Not recorded"
    )

    composition = pd.DataFrame([
        {
            "Knowledge": "Asserted triples",
            "Count": statistics["asserted_triples"]
        },
        {
            "Knowledge": "Business exposure inferences",
            "Count": statistics[
                "business_exposure_inferences"
            ]
        },
        {
            "Knowledge": "Other inferred triples",
            "Count": statistics["other_inferences"]
        }
    ])

    st.bar_chart(
        composition.set_index("Knowledge")
    )

    st.info(
        "Not every inferred RDF triple represents "
        "a new business relationship. The reasoner "
        "also derives type, schema and identity "
        "entailments."
    )

    st.divider()

    section_header(
        "Business Exposure Entailments",
        "Exposure relationships established by "
        "formal semantic reasoning."
    )

    rows = explorer.get_business_exposure_inferences()

    st.dataframe(
        pd.DataFrame(rows),
        hide_index=True,
        use_container_width=True
    )

    st.divider()

    section_header(
        "Inference Distribution",
        "Newly derived triples grouped by predicate."
    )

    distribution = pd.DataFrame(
        explorer.get_predicate_distribution()
    )

    if not distribution.empty:

        st.bar_chart(
            distribution.set_index("predicate")[
                ["count"]
            ]
        )

        st.dataframe(
            distribution,
            hide_index=True,
            use_container_width=True
        )


def render_statement(statement):

    subject = statement["subject"].rsplit(
        "#", 1
    )[-1]

    predicate = statement["predicate"].rsplit(
        "#", 1
    )[-1]

    obj = statement["object"].rsplit(
        "#", 1
    )[-1]

    text = f"{subject} — {predicate} — {obj}"

    knowledge_type = statement["knowledge_type"]

    if knowledge_type == "inferred":

        st.success(text)

    elif knowledge_type == "asserted":

        st.info(text)

    else:

        st.warning(text)

    st.caption(
        f"Knowledge type: {knowledge_type}"
    )

    if statement["source_files"]:

        st.caption(
            "Source: "
            + ", ".join(statement["source_files"])
        )

    elif knowledge_type == "inferred":

        st.caption(
            "Derived statement; no directly "
            "asserted source file."
        )


def render_derivation_graph(
        explanation,
        derivation,
        step
):

    def quoted(value):

        return json.dumps(str(value))

    customer = quoted(
        explanation["customer_name"]
    )

    portfolio = quoted(
        derivation["portfolio_id"]
    )

    product = quoted(
        derivation["product_name"]
    )

    asset = quoted(
        derivation["asset_class"]
    )

    lines = [
        "digraph reasoning {",
        'rankdir=TB;',
        'graph [bgcolor="transparent", nodesep=0.7, ranksep=0.8];',
        'node [shape=box, style="rounded,filled", fontname="Arial", fontsize=13, margin=0.18];',
        'edge [fontname="Arial", fontsize=11, color="#64748B"];',
        f'customer [label={customer}, fillcolor="#DBEAFE"];',
        f'portfolio [label={portfolio}, fillcolor="#EDE9FE"];',
        f'product [label={product}, fillcolor="#FEF3C7"];',
        f'asset [label={asset}, fillcolor="#CCFBF1"];',
        'customer -> portfolio [label="ownsPortfolio"];',
        'portfolio -> product [label="holdsProduct"];',
        'product -> asset [label="providesExposureTo"];'
    ]

    if step >= 2:

        knowledge_type = derivation["steps"][1][
            "conclusion"
        ]["knowledge_type"]

        if knowledge_type != "not_established":

            style = (
                "dashed"
                if knowledge_type == "inferred"
                else "solid"
            )

            color = (
                "#0D9488"
                if knowledge_type == "inferred"
                else "#64748B"
            )

            lines.append(
                'portfolio -> asset '
                '[label="portfolioHasExposureTo", '
                f'color="{color}", '
                f'fontcolor="{color}", '
                f'style="{style}", '
                'penwidth=2, constraint=false];'
            )

    if step >= 3:

        knowledge_type = derivation["steps"][2][
            "conclusion"
        ]["knowledge_type"]

        if knowledge_type != "not_established":

            style = (
                "dashed"
                if knowledge_type == "inferred"
                else "solid"
            )

            color = (
                "#0D9488"
                if knowledge_type == "inferred"
                else "#64748B"
            )

            lines.append(
                'customer -> asset '
                '[label="customerHasExposureTo", '
                f'color="{color}", '
                f'fontcolor="{color}", '
                f'style="{style}", '
                'penwidth=2, constraint=false];'
            )

    lines.append("}")

    st.graphviz_chart(
        "\n".join(lines),
        use_container_width=True
    )


def render_exposure_reasoning(explorer):

    section_header(
        "Exposure Reasoning",
        "Understand how customer exposure "
        "is established from business facts."
    )

    customers = explorer.get_customers()

    if not customers:

        st.info("No customers available.")

        return

    customer_labels = {
        item["customer_id"]: (
            f'{item["customer_name"]} '
            f'({item["customer_id"]})'
        )
        for item in customers
    }

    assets = explorer.get_asset_classes()

    if not assets:

        st.info("No asset classes available.")

        return

    columns = st.columns(2)

    with columns[0]:

        customer_id = st.selectbox(
            "Customer",
            options=list(customer_labels),
            format_func=lambda value: (
                customer_labels[value]
            ),
            key="reasoning_customer"
        )

    with columns[1]:

        asset_class = st.selectbox(
            "Asset Class",
            options=assets,
            index=(
                assets.index("FixedIncome")
                if "FixedIncome" in assets
                else 0
            ),
            key="reasoning_asset"
        )

    result = explorer.get_exposure_derivation(
        customer_id,
        asset_class
    )

    explanation = result["explanation"]

    st.markdown(
        f'### Does {explanation["customer_name"]} '
        f'have {asset_class} exposure?'
    )

    if not explanation["established"]:

        st.warning(
            "Exposure is not established by "
            "the available knowledge."
        )

        st.info(
            "Under open-world semantics, missing "
            "knowledge does not establish absence."
        )

        with st.expander("Inspect conclusion"):

            st.json(explanation)

        return

    st.success(
        f"Exposure established — "
        f'{explanation["knowledge_type"]}'
    )

    st.metric(
        "Supporting Product Paths",
        result["derivation_count"]
    )

    if not result["derivations"]:

        st.info(explanation["explanation"])

        render_statement(
            explanation["conclusion"]
        )

        return

    paths = result["derivations"]

    path_index = st.selectbox(
        "Supporting Evidence Path",
        options=list(range(len(paths))),
        format_func=lambda index: (
            f'{paths[index]["portfolio_id"]} — '
            f'{paths[index]["product_name"]}'
        ),
        key="reasoning_path"
    )

    derivation = paths[path_index]

    step_labels = {
        1: "1. Asserted facts",
        2: "2. Portfolio exposure",
        3: "3. Customer exposure",
        4: "4. Final conclusion"
    }

    step = st.radio(
        "Derivation Stage",
        options=[1, 2, 3, 4],
        format_func=lambda value: step_labels[value],
        horizontal=True,
        key="reasoning_stage"
    )

    graph_column, evidence_column = st.columns(
        [1, 1]
    )

    with graph_column:

        render_derivation_graph(
            explanation,
            derivation,
            step
        )

        st.caption(
            "Solid edges represent asserted facts. "
            "Dashed teal edges represent inferred "
            "relationships."
        )

    with evidence_column:

        if step == 1:

            st.markdown(
                "#### Establish asserted facts"
            )

            for fact in derivation["steps"][0]["facts"]:

                render_statement(fact)

        elif step in (2, 3):

            stage = derivation["steps"][step - 1]

            st.markdown(
                f'#### {stage["title"]}'
            )

            st.code(
                stage["axiom"],
                language="text"
            )

            render_statement(
                stage["conclusion"]
            )

        else:

            st.markdown("#### Final conclusion")

            st.write(
                f'{explanation["customer_name"]} '
                f'has {asset_class} exposure through '
                f'{derivation["product_name"]}, '
                f'held in portfolio '
                f'{derivation["portfolio_id"]}.'
            )

            render_statement(
                explanation["conclusion"]
            )

            st.write(
                "**Supporting facts:**",
                len(derivation["steps"][0]["facts"])
            )

            st.write(
                "**Supporting axioms:**",
                len(explanation["supporting_axioms"])
            )

            st.write("**LLM calls required:** 0")

    st.caption(
        "This is a reconstructed logical explanation, "
        "not a captured internal reasoner execution trace."
    )

    with st.expander("Complete Evidence and Provenance"):

        st.json(explanation)

    st.download_button(
        "Download Derivation",
        data=json.dumps(
            result,
            indent=2,
            ensure_ascii=False
        ),
        file_name=(
            f"derivation-{customer_id}-{asset_class}.json"
        ),
        mime="application/json"
    )


def render_class_inheritance(explorer):

    section_header(
        "Class Inheritance",
        "Explore how subclass semantics establish "
        "additional entity classifications."
    )

    nodes = explorer.graph_service.get_nodes()

    if not nodes:

        st.info("No business entities available.")

        return

    labels = {
        node["id"]: node["label"]
        for node in nodes
    }

    default_entity = next(
        (
            index
            for index, uri in enumerate(labels)
            if uri.endswith("#AuroraBondFund")
        ),
        0
    )

    entity_uri = st.selectbox(
        "Business Entity",
        options=list(labels),
        index=default_entity,
        format_func=lambda uri: labels[uri],
        key="reasoning_inheritance_entity"
    )

    result = explorer.get_class_inheritance(
        entity_uri
    )

    st.markdown(
        f'### {result["entity"]}'
    )

    columns = st.columns(2)

    with columns[0]:

        st.markdown("**Asserted Types**")

        for item in result["asserted_types"]:

            st.info(item)

    with columns[1]:

        st.markdown("**Inferred Types**")

        if result["inferred_types"]:

            for item in result["inferred_types"]:

                st.success(item)

        else:

            st.caption(
                "No additional domain types established."
            )

    st.divider()

    section_header(
        "Inheritance Paths",
        "Explicit subclass relationships supporting "
        "additional classifications."
    )

    if not result["inheritance_paths"]:

        st.caption(
            "No named domain subclass paths found."
        )

        return

    for path in result["inheritance_paths"]:

        st.code(
            " -> ".join(path),
            language="text"
        )

    lines = [
        "digraph inheritance {",
        "rankdir=BT;",
        'node [shape=box, style="rounded,filled", fontname="Arial"];',
        'edge [fontname="Arial", fontsize=11];',
        f'entity [label={json.dumps(result["entity"])}, fillcolor="#FEF3C7"];'
    ]

    types = set(
        result["asserted_types"]
        + result["inferred_types"]
    )

    for item in sorted(types):

        color = (
            "#DBEAFE"
            if item in result["asserted_types"]
            else "#CCFBF1"
        )

        lines.append(
            f'{json.dumps(item)} '
            f'[fillcolor="{color}"];'
        )

    for item in result["asserted_types"]:

        lines.append(
            f'entity -> {json.dumps(item)} '
            '[label="rdf:type"];'
        )

    subclass_edges = set()

    for path in result["inheritance_paths"]:

        subclass_edges.update(
            zip(path, path[1:])
        )

    for child, parent in sorted(subclass_edges):

        lines.append(
            f'{json.dumps(child)} -> '
            f'{json.dumps(parent)} '
            '[label="subClassOf"];'
        )

    lines.append("}")

    st.graphviz_chart(
        "\n".join(lines),
        use_container_width=True
    )

    st.caption(
        "Blue classes are explicitly asserted types. "
        "Teal classes are additional inferred types."
    )


def render_axiom_experiment(explorer):

    section_header(
        "Axiom Experiment",
        "Explore how changes to formal semantics "
        "affect the knowledge that can be derived."
    )

    st.info(
        "Experiments execute on an isolated copy "
        "of asserted knowledge. The approved graph "
        "and ontology files are not modified."
    )

    portfolio_enabled = st.checkbox(
        "Enable portfolio exposure axiom",
        value=True,
        key="experiment_portfolio_axiom"
    )

    st.code(
        "holdsProduct o providesExposureTo "
        "-> portfolioHasExposureTo",
        language="text"
    )

    customer_enabled = st.checkbox(
        "Enable customer exposure axiom",
        value=True,
        key="experiment_customer_axiom"
    )

    st.code(
        "ownsPortfolio o portfolioHasExposureTo "
        "-> customerHasExposureTo",
        language="text"
    )

    # Include the current snapshot in the
    # experiment identity to avoid stale results.

    snapshot = frozenset(explorer.asserted)

    settings = (
        portfolio_enabled,
        customer_enabled,
        snapshot
    )

    if st.button(
            "Run Reasoning Experiment",
            type="primary",
            key="run_axiom_experiment"
    ):

        with st.spinner(
                "Executing isolated OWL-RL reasoning..."
        ):

            result = explorer.run_axiom_experiment(
                enable_portfolio_axiom=portfolio_enabled,
                enable_customer_axiom=customer_enabled
            )

            st.session_state[
                "axiom_experiment_result"
            ] = result

            st.session_state[
                "axiom_experiment_settings"
            ] = settings

    result = st.session_state.get(
        "axiom_experiment_result"
    )

    if result is None:

        st.caption(
            "Select axioms and run the experiment."
        )

        return

    if st.session_state.get(
            "axiom_experiment_settings"
    ) != settings:

        st.warning(
            "Settings or knowledge snapshot changed. "
            "Run the experiment again."
        )

        return

    columns = st.columns(4)

    columns[0].metric(
        "Portfolio Exposures",
        result["portfolio_exposures"]
    )

    columns[1].metric(
        "Customer Exposures",
        result["customer_exposures"]
    )

    columns[2].metric(
        "New Entailments",
        result["inferred_triples"]
    )

    columns[3].metric(
        "Reasoning Time",
        f'{result["reasoning_seconds"]:.4f}s'
    )

    if result["removed_axioms"]:

        st.write(
            "**Removed property-chain axioms:**",
            ", ".join(result["removed_axioms"])
        )

    else:

        st.write("Both configured axioms retained.")

    if result["exposures"]:

        st.dataframe(
            pd.DataFrame(result["exposures"]),
            hide_index=True,
            use_container_width=True
        )

    else:

        st.warning(
            "No exposure relationships established "
            "in this experimental graph."
        )

    st.caption(
        "Experimental results are not approved "
        "enterprise knowledge. SHACL validation "
        "is not executed in this isolated experiment."
    )


def render_inference_catalog(explorer):

    section_header(
        "Inference Catalog",
        "Inspect triples present in the reasoned "
        "graph but absent from the asserted graph."
    )

    distribution = explorer.get_predicate_distribution()

    predicates = {
        None: "All predicates"
    }

    predicates.update({
        item["predicate_uri"]: (
            f'{item["predicate"]} '
            f'({item["count"]})'
        )
        for item in distribution
    })

    selected = st.selectbox(
        "Predicate Filter",
        options=list(predicates),
        format_func=lambda uri: predicates[uri],
        key="reasoning_predicate_filter"
    )

    rows = explorer.get_inference_catalog(
        predicate_uri=selected
    )

    st.metric(
        "Matching Inferred Triples",
        len(rows)
    )

    if rows:

        dataframe = pd.DataFrame(rows)

        st.dataframe(
            dataframe,
            hide_index=True,
            use_container_width=True
        )

        st.download_button(
            "Download Inference Catalog",
            data=dataframe.to_csv(index=False),
            file_name="inference-catalog.csv",
            mime="text/csv"
        )

    else:

        st.caption(
            "No inferred triples match the filter."
        )


def render(service):

    page_header(
        "Semantic Reasoning Explorer",
        "Discover how formal business semantics "
        "derive new knowledge from existing facts."
    )

    explorer = ReasoningExplorerService(service)

    render_statistics(explorer)

    st.divider()

    tabs = st.tabs([
        "Reasoning Overview",
        "Exposure Reasoning",
        "Class Inheritance",
        "Axiom Experiment",
        "Inference Catalog"
    ])

    with tabs[0]:

        render_overview(explorer)

    with tabs[1]:

        render_exposure_reasoning(explorer)

    with tabs[2]:

        render_class_inheritance(explorer)

    with tabs[3]:

        render_axiom_experiment(explorer)

    with tabs[4]:

        render_inference_catalog(explorer)
