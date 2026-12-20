# Eight-minute demonstration script

Proposed duration: eight minutes, subject to conference slot and rehearsal.
Use Recorded replay by default. Explain that answers and metrics are historical live results, not new generation. Knowledge operations are executed locally in real time.

| Time | Screen and action | Narration / expected result |
|---|---|---|
| 0:00–0:30 | Reset demo to baseline; Compare | Same question, three architectures. V1 revision 0; 114 asserted, 419 reasoned triples. |
| 0:30–1:45 | John question; all modes; Run comparison | A appropriately lacks records; B interprets facts; C explains inferred exposure. B works well too. |
| 1:45–2:45 | Knowledge; John Smith; FixedIncome | John owns PF101, which holds the Capsule, which provides fixed-income exposure. Show rules and provenance. No LLM needed for inference. |
| 2:45–3:15 | Compare; Sarah question | V1r0: equity exposure not established; not proof of absence. |
| 3:15–4:00 | Evolution; Launch new product; Evaluate candidate; Publish candidate; Compare Sarah | V2r1: 121/434 triples; still not established. |
| 4:00–5:00 | Evolution; Publish Sarah’s holding; Evaluate candidate; Publish candidate; Compare Sarah | V3r2: 122/440 triples; exposure established. Both B and C adapt. |
| 5:00–5:45 | Evolution; Evaluate invalid product; Evaluate candidate | Rejected; publish disabled; V3r2 unchanged. Show validation details; discard candidate. |
| 5:45–6:30 | Restore snapshot 2; Roll back; Compare Sarah | V2r3: exposure not established. Do not roll back again. |
| 6:30–7:30 | Results | 33/33 successful executions, not accuracy. Mean latency A/B/C 1.69/1.41/3.59s; mean tokens 199/362/3668. C costs more in this implementation. |
| 7:30–8:00 | Closing | Enterprise knowledge can be reusable, independently reasoned over, validated and versioned. Select execution architecture by workload. |

Replay must match question, graph fingerprint, version and activation revision. Reset rather than repeatedly rolling back to restart. If time is short, skip repeated comparison screens but preserve the publication order. Do not claim a separate persistent decision-context graph is implemented.
