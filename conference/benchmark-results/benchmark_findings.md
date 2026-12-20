# Benchmark findings

| Metric | A | B | C |
|---|---:|---:|---:|
| successful_executions | 11 | 11 | 11 |
| average_latency_seconds | 1.69 | 1.41 | 3.59 |
| p95_latency_seconds | 3.06 | 1.86 | 4.00 |
| average_total_tokens | 198.64 | 362.45 | 3,667.91 |
| observed_total_tokens | 2185 | 3987 | 40347 |
| observed_api_calls | 11 | 11 | 32 |
| observed_tool_calls | 0 | 0 | 21 |
| expected_mentions | 19 | 19 | 19 |
| observed_mentions | 4 | 19 | 19 |
| micro_mention_coverage | 21.05 | 100.00 | 100.00 |
| answers_requiring_review | 11 | 4 | 2 |

C/B mean latency: 2.54x; mean tokens: 10.12x. Both B and C cover 19/19 expected mentions across six applicable answers. Review flags are not errors. A's appropriate uncertainty is not a hallucination. The benchmark demonstrates trade-offs, not quality superiority. Route simple questions to simpler workflows where appropriate; this is an architectural proposal, not a tested routing policy.
