# Aurora Wealth — Conference Demonstration Storyboard

## Conference

Context Engineering and Context Graphs: The Missing Architecture for Agentic AI

## Objective

Demonstrate how enterprise semantics, knowledge graphs, reasoning, context engineering and knowledge governance enable AI agents to operate on evolving enterprise knowledge.

## Duration

15 minutes (proposed).

## Demonstration prerequisites

- Application running successfully.
- Baseline knowledge V1, activation revision 0.
- OpenAI API connectivity verified.
- Previously recorded benchmark results available.
- Offline demonstration responses available.
- Knowledge change files available.
- Application reset capability verified.

## Scene 1 — Standalone LLM

Duration: 1 minute.

Question: Why does John Smith have fixed-income exposure?

Architecture: Mode A.

Expected outcome: The model cannot establish the answer without enterprise records.

Message: General intelligence is not enterprise knowledge.

## Scene 2 — Context-Augmented LLM

Duration: 1 minute.

Question: Why does John Smith have fixed-income exposure?

Architecture: Mode B.

Expected outcome: Identify the Aurora Retirement Income Capsule held in PF101 as the source of fixed-income exposure.

Message: Context engineering enables enterprise-informed answers.

## Scene 3 — Semantic AI Agent

Duration: 3 minutes.

Question: Why does John Smith have fixed-income exposure?

Architecture: Mode C.

Expected outcome: Identify the correct exposure, supporting evidence path and inferred relationship.

Display:
- Business ontology.
- Asserted facts.
- Inferred relationships.
- Supporting evidence.
- Knowledge version.
- Agent tool trace.
- Recorded architecture comparison metrics.

Message: Business semantics and inference can exist independently of the language model.

## Scene 4 — Sarah's Baseline

Duration: 1 minute.

Question: Does Sarah Johnson have equity exposure?

Knowledge: V1, revision 0.

Expected outcome: Equity exposure is not established.

Message: Missing knowledge does not necessarily establish a negative fact.

## Scene 5 — New Product Launch

Duration: 2 minutes.

Change file: data/changes/01_new_product.ttl

Evaluate and publish the product-only candidate.

Expected knowledge: V2, revision 1.

Question: Does Sarah Johnson have equity exposure?

Expected outcome: Equity exposure remains unestablished.

Message: Launching a product does not establish that a customer holds it.

## Scene 6 — Publish Customer Holding

Duration: 3 minutes.

Change files:
- data/changes/01_new_product.ttl
- data/changes/02_sarah_new_holding.ttl

Evaluate and publish the complete candidate overlay.

Expected knowledge: V3, revision 2.

Question: Does Sarah Johnson have equity exposure?

Expected outcome: Equity exposure is established through the Global Diversified Income Fund held in PF102.

Display the newly inferred relationship and supporting evidence.

Message: Enterprise knowledge evolves independently of model retraining and existing reasoning rules.

## Scene 7 — Reject Invalid Knowledge

Duration: 2 minutes.

Evaluate the currently active change-file overlay together with data/changes/03_invalid_product.ttl.

Expected outcome:
- Candidate rejected.
- Publication blocked.
- Active knowledge remains V3, revision 2.

Message: Enterprise knowledge must be governed before it becomes available to AI.

## Scene 8 — Knowledge Rollback

Duration: 2 minutes.

Roll back to V2.

Expected knowledge: V2, revision 3.

Question: Does Sarah Johnson have equity exposure?

Expected outcome: Equity exposure is no longer established.

Message: Enterprise knowledge can be versioned, governed and restored independently of the AI model.

## Application requirements

1. Architecture comparison.
2. Enterprise knowledge explorer.
3. Knowledge evolution studio.
4. Benchmark results.
5. Persistent active knowledge indicator.
6. Reset-to-baseline capability.
7. Recorded-response fallback with explicit replay labeling.

## Demonstration success criteria

- All three AI architectures can be demonstrated.
- Asserted and inferred relationships are distinguishable.
- Product-only publication does not establish customer exposure.
- Publishing the customer holding establishes equity exposure.
- Invalid knowledge publication is prevented.
- Rollback restores the previous knowledge state.
- Evidence paths are inspectable.
- The demonstration completes within the allocated time.

## Limitations

- Aurora Wealth is a fictional business domain.
- The demonstration uses a small, curated enterprise knowledge graph.
- Live AI responses may vary.
- Deterministic mention coverage is not semantic correctness.
- Single-trial metrics do not establish statistical superiority.
- Knowledge governance does not guarantee that all AI-generated claims are correct.
- The implementation does not yet provide a complete historical decision-memory context graph.
- Snapshot management is session-local in the current prototype.

## Closing message

Data tells AI what exists.

Knowledge tells AI what it means.

Context tells AI what matters right now.