# Benchmark methodology

Source run: `0aec00f5-6c08-41c2-869b-f73ceb78edd8`. Configured model: `gpt-6.2-sol`. 11 business scenarios, three architectures, one trial each; 33 successful executions. 12 verified references including separate governance scenario E11. Recorded integrity validation: PASSED.

A: question without enterprise context. B: asserted enterprise facts, customer ID supplied when known. C: semantic tools, independent customer resolution and conversation. Same configured model, different workloads and interaction budgets. References generated from curated expectations and active graph snapshots. Deterministic checks inspect reference identity, expected mentions and uncertainty indicators; no semantic scoring. Governance assessed separately. No new API requests for this package.

Source configuration metadata is incomplete because the live runner overwrote some original configuration fields. Architecture descriptions reflect the known implementation, not a complete prompt audit.
