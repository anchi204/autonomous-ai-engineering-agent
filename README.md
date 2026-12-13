# Autonomous AI Product & Engineering Agent

An AI-native workspace for turning incomplete business requests into investigated, classified, actionable work. It combines adaptive requirement gathering, bug triage, PRD generation, approvals, workflow tracking and an auditable decision history.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000. The app works in deterministic demo mode without an API key. Set `LLM_API_KEY` and `LLM_BASE_URL` to enable model-backed reasoning.

## What is implemented

- Natural-language request intake with adaptive follow-up questions and conversation memory.
- Classification into bug, feature, enhancement, configuration/operations or duplicate.
- Bug investigation with evidence checklist, root-cause hypotheses, safe fix proposal and test-gated resolution.
- Product discovery and evolving PRDs with acceptance criteria and success metrics.
- Human approval gates, status tracking, blockers, stakeholder updates and audit events.
- Five mandatory scenario seeds and a deterministic evaluation suite.
- Role-aware API actions (requester, product, engineering, admin).

## Safety boundary

The demo uses a local sandbox and simulated integrations. It does not connect to production systems, mutate production data, or autonomously merge code. Proposed fixes require tests and human approval. Replace demo identity headers with real SSO/OIDC and add secret management before deployment.

See [ARCHITECTURE.md](docs/ARCHITECTURE.md), [DECISIONS.md](docs/DECISIONS.md), [EVALUATION.md](docs/EVALUATION.md), and [LIMITATIONS.md](docs/LIMITATIONS.md).
