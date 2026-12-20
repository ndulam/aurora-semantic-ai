"""Aurora Wealth conference UI. Run from repository root with Streamlit."""
import json
from pathlib import Path
from hashlib import sha256

import streamlit as st
from rdflib.compare import to_isomorphic
from services.knowledge_snapshot_manager import KnowledgeSnapshotManager
from services.evaluation_integrity_service import EvaluationIntegrityService

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / 'output'
CHANGES = ROOT / 'data' / 'changes'
PRODUCT = CHANGES / '01_new_product.ttl'
HOLDING = CHANGES / '02_sarah_new_holding.ttl'
INVALID = CHANGES / '03_invalid_product.ttl'
MODES = {'A': 'Standalone LLM', 'B': 'Context-augmented LLM', 'C': 'Semantic AI agent'}
JOHN = 'Why does John Smith have fixed-income exposure?'
SARAH = 'Does Sarah Johnson have equity exposure?'

st.set_page_config(page_title='Aurora Wealth | Conference', layout='wide')
st.markdown("""<style>
.block-container {max-width: 1500px; padding-top: 2rem;}
[data-testid="stMarkdownContainer"] p {font-size: 1.12rem; line-height: 1.55;}
[data-testid="stMetricValue"] {font-size: 1.8rem;}
[data-testid="stSidebar"] [data-testid="stMetricValue"] {font-size: 1.4rem;}
.stButton button {font-weight: 600; min-height: 2.6rem;}
</style>""", unsafe_allow_html=True)

MODE_COLORS = {'A': '#64748b', 'B': '#2563eb', 'C': '#0d9488'}
MODE_DESCRIPTIONS = {'A': 'General model knowledge', 'B': 'Asserted enterprise facts', 'C': 'Governed knowledge + tools'}


def fingerprint(service):
    payload = ':'.join(str(to_isomorphic(g).graph_digest())
                       for g in (service.asserted, service.reasoned))
    return sha256(payload.encode('utf-8')).hexdigest()


def load_benchmark():
    files = sorted(OUTPUT.glob('live_full_evaluation_*.json'), reverse=True)
    if not files:
        return None
    selected = st.sidebar.selectbox('Recorded benchmark', files, format_func=lambda p: p.name)
    data = json.loads(selected.read_text(encoding='utf-8'))
    if data['execution_mode'] != 'live_openai' or EvaluationIntegrityService().validate(data)['status'] != 'PASSED':
        raise ValueError('Recorded benchmark failed validation')
    return data


def show_result(result):
    st.caption(f"Status: {result.get('status')} | Model: {result.get('model') or 'Not reported'}")
    st.markdown(result.get('answer') or 'No answer returned.')
    metrics = result.get('metrics') or {}
    a, b = st.columns(2)
    elapsed = metrics.get('elapsed_seconds')
    a.metric('Latency (s)', f'{elapsed:.2f}' if elapsed is not None else 'N/A')
    b.metric('Tokens', metrics.get('total_tokens') if metrics.get('total_tokens') is not None else 'N/A')
    with st.expander('Context and tool trace'):
        st.json({'context': result.get('context'), 'tool_trace': result.get('tool_trace')})


def compare(manager, dataset):
    st.header('One question. Three architectures.')
    st.caption('Compare where enterprise knowledge and reasoning enter the AI workflow.')
    question = st.radio('Business question', [JOHN, SARAH])
    customer = 'C001' if question == JOHN else 'C002'
    source = st.radio('Response source', ['Recorded replay', 'Live OpenAI'], horizontal=True)
    modes = st.multiselect('Architectures', list(MODES), default=list(MODES), format_func=lambda m: f'{m} — {MODES[m]}')
    key = (manager.revision, question, source, tuple(modes), dataset['run_id'] if dataset else None)
    if st.button('Run comparison', disabled=not modes, type='primary'):
        st.session_state.pop('conference_results', None)
        try:
            with st.spinner('Retrieving responses...'):
                if source == 'Recorded replay':
                    if dataset is None:
                        raise ValueError('No recorded benchmark available')
                    digest = fingerprint(manager.active_service)
                    rows = [r for r in dataset['executions'] if r['question'] == question
                            and r['graph_fingerprint'] == digest
                            and r['knowledge_version'] == manager.active_version
                            and r['activation_revision'] == manager.revision
                            and r['trial'] == 1 and r['mode'] in modes]
                    if len(rows) != len(modes) or {r['mode'] for r in rows} != set(modes):
                        raise ValueError('No exact recorded question/snapshot match. Use live execution or reset.')
                else:
                    from services.live_comparison_factory import LiveComparisonFactory
                    from services.evaluation_execution_service import EvaluationExecutionService
                    executor = EvaluationExecutionService(LiveComparisonFactory()(manager.active_service))
                    rows = [executor.execute(mode=m, question=question, customer_id=customer) for m in modes]
                st.session_state['conference_results'] = (key, rows)
        except Exception as exc:
            st.error(str(exc))
    saved = st.session_state.get('conference_results')
    if saved and saved[0] == key:
        st.info('Recorded responses — no new API requests' if source == 'Recorded replay' else 'Live AI execution')
        for col, mode in zip(st.columns(len(modes)), modes):
            with col:
                with st.container(border=True):
                    st.markdown(f"<div style='height:6px;background:{MODE_COLORS[mode]};border-radius:4px'></div>", unsafe_allow_html=True)
                    st.subheader(f'{mode} — {MODES[mode]}')
                    st.caption(MODE_DESCRIPTIONS[mode])
                    show_result(next(r for r in saved[1] if r['mode'] == mode))
    st.caption('Mode B receives the selected customer ID. Mode C resolves the customer through its tools.')


def knowledge(manager):
    st.header('Explore enterprise knowledge')
    customer = st.selectbox('Customer', ['C001', 'C002'], format_func=lambda c: 'John Smith' if c == 'C001' else 'Sarah Johnson')
    asset = st.selectbox('Asset class', ['FixedIncome', 'Equity', 'Cash'])
    result = manager.active_service.explain_customer_exposure(customer, asset)
    if result['established']:
        st.success('Exposure established')
    else:
        st.info('Exposure not established — this does not prove absence.')
    st.markdown(f"**{result.get('customer_name', customer)} → {asset}**")
    with st.expander('Technical conclusion (RDF)'):
        st.write(result.get('conclusion'))
    st.caption(f"Knowledge type: {result.get('knowledge_type')}")
    for i, path in enumerate(result.get('evidence_paths', []), 1):
        st.subheader(f'Evidence path {i}')
        def q(value):
            return json.dumps(str(value), ensure_ascii=False)
        st.graphviz_chart('digraph { rankdir=LR; bgcolor=transparent; nodesep=0.5; ranksep=0.8; node [shape=box, style="rounded,filled", fillcolor="#e8f1fa", color="#64748b", fontname=Arial, fontsize=18, margin=0.18]; edge [fontname=Arial, fontsize=14, color="#64748b"]; '
                          f'c [label={q(result.get("customer_name", customer))}]; '
                          f'p [label={q(path["portfolio_id"])}]; '
                          f'f [label={q(path["product_name"])}]; '
                          f'a [label={q(asset)}]; '
                          'c -> p [label="owns"]; p -> f [label="holds"]; '
                          'f -> a [label="provides exposure"]; '
                          'c -> a [style=dashed,color="#0d9488",penwidth=3,label="inferred exposure"]; }')
        st.caption('Solid arrows: recorded facts · Dashed arrow: derived exposure')
        with st.expander('Supporting facts and provenance'):
            st.json(path.get('supporting_facts', []))
    with st.expander('Semantic rules'):
        st.json(result.get('supporting_axioms', []))
    with st.expander('Customer holdings'):
        st.json(manager.active_service.get_customer_holdings(customer))


def evolution(manager):
    st.header('Evolve and govern enterprise knowledge')
    result = manager.active_service.explain_customer_exposure('C002', 'Equity')
    a, b, c = st.columns(3)
    a.metric('Active snapshot', f'V{manager.active_version}')
    b.metric('Activation revision', manager.revision)
    c.metric('Evidence paths', len(result.get('evidence_paths', [])))
    if result['established']:
        st.success('Sarah Johnson: equity exposure established')
        for path in result.get('evidence_paths', []):
            st.markdown(f"**Sarah Johnson → {path['portfolio_id']} → {path['product_name']} → Equity**")
    else:
        st.info('Sarah Johnson: equity exposure not established. This does not prove absence.')
    active = tuple(manager.active_snapshot.change_files)
    actions = {'Launch new product': (PRODUCT,), 'Publish Sarah’s holding': (PRODUCT, HOLDING),
               'Evaluate invalid product': (*active, INVALID)}
    action = st.selectbox('Proposed change', list(actions))
    if st.button('Evaluate candidate', type='primary'):
        try:
            with st.spinner('Validating and reasoning over candidate knowledge...'):
                manager.evaluate_candidate(actions[action], action)
        except Exception as exc:
            st.error(str(exc))
    candidate = manager.get_candidate()
    if candidate:
        result = candidate['result']
        status = result['status']
        st.write(f"Candidate: {candidate['description']}")
        if status == 'ACCEPTED':
            st.success('Accepted — eligible for publication')
        else:
            st.error(f'{status} — publication blocked')
        with st.expander('Validation and knowledge changes', expanded=status != 'ACCEPTED'):
            st.json(json.loads(json.dumps(result, default=str)))
        a, b = st.columns(2)
        if a.button('Publish candidate', disabled=status != 'ACCEPTED'):
            manager.publish_candidate()
            st.session_state.pop('conference_results', None)
            st.rerun()
        if b.button('Discard candidate'):
            manager.discard_candidate()
            st.rerun()
    history = manager.get_history()
    versions = [r['version'] for r in history if not r['active']]
    if versions:
        target = st.selectbox('Restore snapshot', versions)
        if st.button('Roll back'):
            manager.rollback(target)
            st.session_state.pop('conference_results', None)
            st.rerun()
    st.subheader('Knowledge lifecycle')
    events = manager.get_events()
    for event in events:
        st.markdown(f"**{event['action']}** — V{event['version']} · Revision {event['revision']}")
    with st.expander('Snapshot history and activation audit'):
        st.dataframe(history)
        st.dataframe(events)


def benchmark(dataset):
    st.header('Recorded benchmark results')
    if dataset is None:
        st.warning('No recorded live benchmark found in output/.')
        return
    st.caption(f"Source run: {dataset['run_id']} — historical results, not the current snapshot")
    rows = []
    for mode, values in dataset['operational_metrics']['architectures'].items():
        metrics = values['successful_execution_metrics']
        rows.append({'Mode': mode, 'Successful': values['successful_executions'],
                     'Executions': values['total_executions'],
                     'Mean latency (s)': metrics['elapsed_seconds']['average'],
                     'Mean tokens': metrics['total_tokens']['average']})
    st.metric('Successful recorded executions', f"{sum(r['Successful'] for r in rows)}/{sum(r['Executions'] for r in rows)}")
    import pandas as pd
    import altair as alt
    frame = pd.DataFrame(rows)
    left, right = st.columns(2)
    for col, field, fmt in [(left, 'Mean latency (s)', '.2f'), (right, 'Mean tokens', ',.0f')]:
        with col:
            st.subheader(field)
            base = alt.Chart(frame).encode(y=alt.Y('Mode:N', sort=['A','B','C'], title=None), x=alt.X(field+':Q', title=None, scale=alt.Scale(zero=True)))
            bars = base.mark_bar(size=36).encode(color=alt.Color('Mode:N', scale=alt.Scale(domain=list(MODE_COLORS), range=list(MODE_COLORS.values())), legend=None))
            labels = base.mark_text(align='right', dx=-6, color='white', fontSize=14).encode(text=alt.Text(field+':Q', format=fmt))
            st.altair_chart((bars+labels).properties(height=190), use_container_width=True)
    st.dataframe(rows)
    st.info('Operational measurements only. Single-trial results do not establish answer-quality superiority.')


if 'conference_manager' not in st.session_state:
    with st.spinner('Initializing baseline knowledge...'):
        st.session_state['conference_manager'] = KnowledgeSnapshotManager()
manager = st.session_state['conference_manager']
with st.sidebar:
    st.title('Aurora Wealth')
    st.caption('Enterprise Semantic AI')
    page = st.radio('Navigate', ['Compare', 'Knowledge', 'Evolution', 'Results'])
    if st.button('Reset demo to baseline'):
        st.session_state.pop('conference_manager', None)
        st.session_state.pop('conference_results', None)
        st.rerun()
    st.metric('Active version', f'V{manager.active_version}')
    st.metric('Activation revision', manager.revision)
    st.metric('Asserted triples', len(manager.active_service.asserted))
    st.metric('Reasoned triples', len(manager.active_service.reasoned))
try:
    dataset = load_benchmark()
except Exception as exc:
    dataset = None
    st.warning(f'Replay unavailable: {exc}')
st.title('Aurora Wealth | Enterprise Semantic AI')
st.markdown('**Business meaning. Governed knowledge. Context-aware AI.**')
st.caption(f'Active knowledge V{manager.active_version} · Revision {manager.revision}')
if page == 'Compare':
    compare(manager, dataset)
elif page == 'Knowledge':
    knowledge(manager)
elif page == 'Evolution':
    evolution(manager)
else:
    benchmark(dataset)
