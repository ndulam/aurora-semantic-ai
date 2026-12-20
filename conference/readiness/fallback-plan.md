# Fallback plan

| Failure | Response |
|---|---|
| Internet or API unavailable | Use Recorded replay; no new model requests. |
| Live execution fails | Switch to Recorded replay and run again on matching snapshot. |
| No exact recorded match | Reset demo to baseline and repeat publication sequence; if time is short, use screenshots. |
| Missing/corrupt benchmark | Restore original live benchmark JSON to output; select correct run. Do not fabricate answers. |
| Streamlit crashes | Restart local server; reset and replay sequence. |
| Local app unavailable | Use screenshots and benchmark charts in deck or local backup folder. |
| Time runs short | Show John comparison, evidence path, Sarah lifecycle and results. |

Capture screenshots yourself from verified local app: John comparison, John evidence, Sarah baseline, product-only, holding published, rejected candidate, rollback, benchmark results. Save under conference/readiness/screenshots. Avoid API keys and sensitive paths. Label historical answers and metrics accurately. Keep local copies of deck and artifacts; do not depend on cloud access.
