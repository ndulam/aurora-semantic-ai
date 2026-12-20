# Architecture comparison

| Capability | A | B | C |
|---|---|---|---|
| Enterprise context | None supplied | Asserted facts | Tool-retrieved knowledge |
| Customer resolution | No enterprise lookup | ID supplied when known | Tool-based |
| Formal inference exposed to model | No | No | Yes |
| Evidence | No enterprise evidence | Supplied facts | Explicit paths and supporting axioms |
| Publication and rollback | Not integrated | Shared backend | Shared backend |

All three can reason in natural language. These are implementation-specific distinctions, not universal limits of context augmentation or RAG.
