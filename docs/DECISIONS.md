# Decision log

| Decision | Chosen approach | Alternatives considered | Reason |
|---|---|---|---|
| Architecture | Modular monolith | Microservices, large agent framework | Faster to deploy, easier to debug and explain in a short assignment |
| Persistence | SQLite for demo | In-memory state, PostgreSQL from day one | Durable local workflow state with zero infrastructure; PostgreSQL is the deployment upgrade |
| Model integration | OpenAI-compatible adapter + deterministic fallback | Hard dependency on one provider | Model portability and graceful failure |
| Agent control | Explicit workflow engine with model-assisted decisions | Unbounded autonomous tool loop | Auditable state transitions and safety gates |
| Bug resolution | Evidence plan and isolated fix proposal boundary | Direct production mutation | No authorised production integration exists; human review remains mandatory |
| UI | Small static browser app | Heavy SPA framework | Keeps focus on system behavior and deployability |

## Known trade-offs

- Deterministic fallback is useful for offline demos but is not a substitute for calibrated model evaluation.
- The initial PRD is a structured draft, not a substitute for stakeholder discovery.
- Duplicate detection and knowledge retrieval need a real organisation knowledge source before they can be trusted.
- Demo role headers are not production authentication.
