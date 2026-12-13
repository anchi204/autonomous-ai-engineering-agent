# Architecture

## System shape

The v1 is a modular monolith: FastAPI API + lightweight browser UI + SQLite persistence + optional OpenAI-compatible model endpoint. This keeps the seven-day deliverable deployable and easy to inspect rather than hiding behavior inside a large agent framework.

```text
Requester / Product / Engineering
             |
       Browser UI
             |
       FastAPI API
             |
   Workflow & decision engine
      /       |       \
  AI adapter  PRD   Bug investigator
      \       |       /
       SQLite + audit events
```

## Request lifecycle

1. Intake stores the original statement and requester.
2. The reasoning adapter returns structured classification, confidence, rationale, assumptions and missing questions. If no model is configured or the model fails validation, a deterministic fallback is used.
3. The workflow asks follow-up questions and persists every response. New evidence triggers reclassification.
4. Bug path records expected/actual behavior, evidence to collect, hypotheses and validation plan. Integrations are represented as explicit future adapters; no production access is implied.
5. Feature/enhancement path creates an evolving PRD draft with outcomes, alternatives, scope, criteria, metrics and open questions.
6. Product approval is a human gate. Engineering updates work status. Every important action is appended to the audit table.

## Trust boundaries

- The demo has no production credentials or production write integrations.
- Model output is untrusted input: category is allow-listed, confidence bounded, and JSON shape is checked.
- The agent may propose but does not apply production changes, merge PRs, or bypass approval.
- Role headers demonstrate API authorization only. Production must replace them with verified identity and server-side role claims.
- SQLite is appropriate for local demo; use PostgreSQL and migrations for multi-user deployment.

## Failure and recovery

Model timeouts, invalid JSON or provider errors fall back to deterministic triage. Failed tests must keep a proposed patch in an unapproved state, record the failure evidence, revisit assumptions and escalate with the investigation bundle. No test failure should be silently treated as success.

## Observability

The `events` table is an append-only activity record for request creation, classification, reclassification, context, investigation, PRD, approvals and status transitions. A production version should add structured logs, trace IDs, metrics, retention policies and immutable external audit storage.
