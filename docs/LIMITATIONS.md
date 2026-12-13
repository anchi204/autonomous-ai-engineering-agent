# Known limitations

- No real log, database, source-code, issue-tracker, WhatsApp, dialer or deployment integration is connected. Investigation steps are plans, not claims of completed external inspection.
- No real code patch generation, isolated repository execution, CI run or pull-request creation is wired yet.
- Duplicate detection and retrieval from historical PRDs/docs need an organisation knowledge base and access policy.
- Stakeholder conflict is represented in the audit/decision model but needs a dedicated multi-stakeholder resolution screen and explicit decision-owner workflow.
- Follow-up reminders and notifications are not scheduled; status and pending approvals are visible in the workspace.
- The local demo identity header is not secure authentication. Use SSO/OIDC and verified RBAC before multi-user deployment.
- SQLite is intended for a single-instance demo, not concurrent production scale.
- Evaluation fixtures are small and heuristic; they do not establish model accuracy.
- The app must be deployed with HTTPS, secret management, database backups, monitoring, rate limits and security review before real organisational use.
