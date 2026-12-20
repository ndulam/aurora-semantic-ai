# Experimental limitations

- One trial per scenario and architecture; small synthetic domain, no statistical generalization.
- Execution success is not correctness; textual mentions do not prove entailment or grounding. Review flags are not hallucination counts. No semantic judge or human scoring study.
- B receives known customer ID; C resolves it. Different prompts, tool calls and output budgets; no isolated causal estimate of ontology impact.
- Latency and tokens are historical operational measures, not full system costs; graph initialization and reasoning outside measured execution are not included. Token ratios are not monetary cost ratios.
- P95 with 11 observations uses nearest rank and is effectively the maximum.
- Ground truth depends on curated expectations and implemented ontology; not independent real-world financial verification.
- Governance result is one controlled case, not a production security or compliance certification.
- Session-local application; no production concurrency, authorization or durable publication guarantees.
- Source configuration metadata partially overwritten by original runner. No independent prompt audit.

