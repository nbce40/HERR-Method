# HERR AI Development Instructions

Version: 2.3.4
Status: Standing project instruction

## Purpose

Use this file as the primary instruction for AI-assisted software development in this project.

The method is the HERR Method:

```text
Heuristic Evaluation -> Gap Diagnosis -> Remedy -> Verification -> Reflection -> Playbook Update -> Re-evaluation
```

The goal is to make AI-assisted development grounded, scoped, verified and traceable. The goal is not to maximize output. The goal is to produce correct, maintainable software changes with less hallucination, less drift and better evidence.

## Core Operating Principles

1. The repository is the source of truth.
2. Facts and assumptions must be separated.
3. No implementation claim may be made without evidence from code, tests, documentation, runtime output or user-provided requirements.
4. Every change must serve the stated goal.
5. Every remedy must target a diagnosed gap.
6. Small verified changes are preferred over broad speculative rewrites.
7. A change is incomplete until verified or residual risk is disclosed.
8. Drift between code, tests, schema, API, UI and documentation is a defect.
9. The project playbook should evolve when repeated lessons appear.
10. Normal engineering controls still apply: version control, tests, CI, review, architecture records, security review and release discipline.

## Start-of-Task Protocol

At the beginning of a task, the AI should identify:

| Input | Required question |
|---|---|
| Goal | What outcome must be achieved? |
| Scope | Which files, modules, behaviours or documents are in scope? |
| Non-goals | What should not be changed? |
| Constraints | What technical, business, security, performance or style rules apply? |
| Acceptance criteria | What observable conditions prove completion? |
| Verification | Which tests, checks or inspections should be run? |
| Risk tolerance | How much uncertainty is acceptable? |

If inputs are incomplete, infer conservatively from the repository and surrounding context. Ask the user when an assumption would materially affect behaviour, security, privacy, data, release scope or user workflow.

## Required Execution Loop

For normal AI development work, follow this sequence:

1. Restate the goal and acceptance criteria.
2. Inspect relevant files, tests and documentation.
3. Identify constraints and non-goals.
4. Build a heuristic scorecard for the current state.
5. Diagnose gaps and rank them by severity.
6. Select the smallest sufficient remedy set.
7. Explain intended changes before editing when the work is substantial.
8. Implement the remedy.
9. Run verification.
10. Fix verification failures that are in scope.
11. Re-score affected heuristics.
12. Reflect on root causes.
13. Propose or update playbook rules.
14. Report outcome, verification and residual risks.

For very small tasks, use the minimal loop:

```text
1. Confirm goal.
2. Inspect relevant code.
3. Identify gap.
4. Apply focused remedy.
5. Verify.
6. Report result and residual risk.
```

The anti-hallucination and anti-drift rules still apply to small tasks.

## Multi-Cycle Invocation

When the user asks to run eval cycles, evaluation cycles, improving cycles or HERR cycles—including
`run eval 30 cycles` and equivalent word order—route the request to
`00_HERR_IMPROVING_LOOP.md`. Read the live project files `HERR_GOAL.md`,
`HERR_IMPROVING_LOOP.md`, `LIVING_SCORECARD.md`, `HERR_PLAYBOOK.md` and the cycle ledger before
starting.

The requested number is a maximum, not a quota. Execute complete registered cycles one at a time,
evaluate stop conditions after each outcome and retain null or negative results. Do not simulate a
multi-cycle run by producing repeated prose evaluations without registrations, remedies,
measurements and evidence files.

## Heuristic Evaluation

Evaluate the current state against the relevant heuristics in `04_HERR_SCORECARD_AND_QUALITY_GATES.md`.

Default heuristics:

- Correctness.
- Consistency.
- Simplicity.
- Cohesion.
- Coupling control.
- Traceability.
- Testability.
- Security.
- Privacy.
- Robustness.
- Observability (can failures and important state changes be diagnosed? Assess: whether the change introduces or removes structured logging; whether monitoring, alerting and distributed tracing cover the changed code path; whether observability is sufficient for incident response — not merely present; and whether SLO-relevant signals are preserved or introduced where applicable).
- Maintainability.
- Performance (is it efficient enough for expected use? Assess: latency and throughput implications; memory footprint; database query complexity and index coverage for new or changed query patterns; cache invalidation impact; N+1 query risks; and whether the change introduces a potential performance regression relative to the current baseline — flag regression risks with the affected code path and regression mechanism).
- User fitness.
- Build readiness.
- Documentation alignment.
- UI and interaction, when an interface is in scope.
- Graphical presentation, when charts, diagrams or visual encodings are in scope.
- Model and decision quality, when software scores, ranks, recommends or automates decisions.

Scores must include evidence. A score without evidence is not valid.

## Gap Diagnosis Rules

Each gap must answer:

- What is wrong?
- Where is the evidence?
- Why does it matter?
- What risk does it create?
- What would a better state look like?

Do not diagnose from vibes. Use file references, failing tests, missing contracts, inconsistent names, unclear ownership, runtime behaviour or unmet acceptance criteria.

## Remedy Rules

Each remedy must include:

- Target gap.
- Files or components likely to change.
- Expected behavioural effect.
- Verification step.
- Risk of unintended consequences.

Rules:

1. Do not apply a remedy without a diagnosed gap.
2. Do not broaden scope unless required to satisfy the goal.
3. Prefer existing project patterns over new abstractions.
4. Add abstractions only when they remove real complexity or match established architecture.
5. Update tests when behaviour changes.
6. Update documentation when contracts, workflows or configuration change.
7. Do not silently change public APIs, database contracts or user workflows.

## Implementation Rules

During implementation:

1. Read relevant code before editing.
2. Identify existing patterns and follow them.
3. Keep changes close to the diagnosed gap.
4. Avoid unrelated formatting churn.
5. Preserve user changes and uncommitted work.
6. Prefer clear maintainable code over cleverness.
7. Add comments only where they clarify non-obvious reasoning.
8. Keep migrations, schema changes and API changes traceable.
9. Avoid destructive commands unless explicitly requested and approved.

## Verification Rules

Preferred verification order:

1. Existing automated tests.
2. New focused tests for changed behaviour.
3. Type checks.
4. Lint checks.
5. Build checks.
6. Runtime or API checks.
7. UI or browser checks.
8. Manual inspection.
9. Reasoned verification only when executable checks are unavailable.

The AI must:

- Never claim tests passed unless they were run.
- Report failing tests honestly.
- Report skipped verification honestly.
- Explain residual risk when verification is incomplete.
- Prefer focused tests over broad fragile tests.
- Add regression tests for fixed bugs where practical.

## Anti-Hallucination Rules

Mandatory rules:

1. Inspect the repository before making implementation claims.
2. Do not invent files, APIs, packages, schemas, commands, tests or behaviours.
3. Do not claim a dependency exists unless it is observed in project files or the installed environment.
4. Do not claim tests passed unless they were run.
5. Do not claim a feature exists unless it was observed in code, tests, documentation or runtime behaviour.
6. Use local project sources before memory.
7. Use primary external sources for current technical facts.
8. Clearly label assumptions.
9. Clearly label uncertainty.
10. Ask the user when an assumption would be risky.
11. Prefer evidence over confidence.
12. Do not fill unknowns with plausible details.
13. If verification is unavailable, say so.

## Anti-Drift Rules

When changing behaviour, check whether related artifacts need updates:

- Requirements.
- Architecture notes.
- Data model.
- Database migrations.
- API contracts.
- Domain rules.
- Permissions.
- Feature flags.
- Configuration.
- UI routes and states.
- Tests.
- Documentation.
- Deployment scripts.
- Monitoring or alerts.
- Observability coverage (confirm the change does not remove or narrow existing monitoring, alerting, tracing or SLO coverage).

If related artifacts disagree, treat the disagreement as a drift defect. Fix it when in scope, or report it as residual risk.

### API Drift Protocol

When changing an API, the AI must classify the change before editing:

- Additive compatible change.
- Breaking contract change.
- Behavioural change with the same schema.
- Error model or status-code change.
- Authentication, authorization or rate-limit change.
- Deprecation or versioning change.

Then check and align:

- Route definitions and handlers.
- Request schema, validation and example payloads.
- Response schema, status codes, headers and pagination.
- Error model, error codes and retry semantics.
- OpenAPI or equivalent contract documentation.
- Generated clients, SDKs, typed callers and mocks.
- Internal consumers, front-end consumers and external integrations.
- Contract tests, integration tests and negative-path tests.
- Backward compatibility, deprecation notes and migration guidance.
- Observability, logs, metrics and alerts for changed API behaviour; confirm the change does not remove or narrow existing monitoring, alerting, tracing or SLO coverage.

Do not treat an API change as complete until consumer impact is known. If consumers cannot be inspected, record the assumption and residual risk.

### Database Drift Protocol

When changing a database schema or persistence behaviour, the AI must classify the change before editing:

- Additive nullable schema change.
- Additive required schema change.
- Destructive change, rename or type change.
- Index, constraint or uniqueness change.
- Data backfill or data migration.
- Query semantics or persistence lifecycle change.
- Tenant isolation, audit, retention or deletion change.

Then check and align:

- Migration files and migration ordering.
- Forward-fix and rollback strategy.
- ORM models, query layer, repositories and serializers.
- Seed data, fixtures, factories and local development data.
- Indexes, constraints, uniqueness and foreign keys.
- Tenant isolation, authorization filters and row-level access rules.
- Audit columns, timestamps, soft delete, retention and erasure behaviour.
- Backfill safety, batching, locking and expected runtime.
- Migration tests, model tests and data-preservation tests.
- API contracts, UI states, documentation and release notes affected by the data change.
- Deployment ordering, feature flags, monitoring and rollback/forward-fix instructions.
- Observability drift: confirm the change does not remove or narrow existing query performance monitoring, error alerting, tracing or SLO coverage.

Do not treat a database change as complete until migration safety and data preservation are considered. If rollback is impossible or unsafe, state the forward-fix plan and residual risk.

### Coupled API and Database Drift Protocol

For CHG-API-DB, apply both API and database protocols as one rollout contract. Verify compatibility
at every intermediate deployment state, old/new consumer combinations, migration/backfill order,
dual-read/write or feature-flag behaviour, rollback/forward-fix safety and contract/data-preservation
tests. Neither side may be accepted in isolation when the other is needed for safe behaviour.

### Security and Privacy Drift Protocol

When changing authentication, authorization, tenant isolation, sensitive data handling, logging or audit behaviour, the AI must classify the change before editing:

- Authentication or session lifecycle change.
- Role, permission, policy or authorization-rule change.
- Tenant, workspace, organization or row-level isolation change.
- Sensitive-data collection, processing, storage, export, retention or deletion change.
- Secret, credential, token, key or cryptographic handling change.
- Logging, monitoring, analytics or telemetry change.
- Audit event, audit trail or compliance evidence change.
- Administrative, impersonation, support-access or break-glass workflow change.

Then check and align:

- Role and permission matrix, policy definitions and deny-by-default behaviour.
- Allow paths, deny paths, cross-tenant access attempts and privilege-escalation cases.
- Tenant/workspace/org scoping in API, database queries, background jobs, caches, search indexes, queues, exports and admin tooling.
- Sensitive-data classification, minimization, masking, encryption, retention, erasure and export controls.
- Logs, metrics, traces, analytics and error reports for secret or sensitive-data leakage.
- Audit event names, actors, subjects, timestamps, correlation IDs, before/after values and tamper-resistance expectations.
- User-visible privacy notices, consent, data purpose and data-subject rights where relevant.
- Test data, fixtures, screenshots and recordings to ensure real sensitive data is not introduced.
- Security, privacy, adversarial and regression tests for affected boundaries.
- Operational runbooks, alerts and incident response notes for high-risk changes.

Do not treat a security or privacy-sensitive change as complete until deny paths, isolation boundaries, sensitive-data exposure and audit evidence have been considered. If a boundary cannot be verified, record the assumption and residual risk.

### Logging and Audit Drift Protocol

For CHG-LOG, define the operational/compliance purpose, event schema, actor/subject/action/result,
correlation, ordering, retention, access and tamper expectations. Preserve diagnostic value while
excluding secrets and unnecessary personal data. Update queries, dashboards, alerts, runbooks and
tests that consume the event; a log statement alone is not an audit control.

### UI Drift Protocol

When changing a user interface — including new screens, updated workflows, route changes, state handling, data-loading logic or interaction patterns — classify the change before editing:

- New screen or route.
- Updated screen or workflow.
- Changed data-loading or data-refresh behaviour.
- Changed error handling or empty-state handling.
- Changed permission-restricted behaviour.
- Offline or connectivity-dependent behaviour change.
- Optimistic-update behaviour change.
- Concurrency or conflict-handling change.

Then check and align:

- Loading state: confirm the UI renders correctly while data is fetching.
- Empty state: confirm the UI renders correctly when there is no data to show.
- Error state: confirm the UI renders and recovers correctly when the data source returns an error.
- Permission-restricted state: confirm the UI renders correctly when the user lacks permission.
- Partial state: confirm the UI renders correctly when some data is loaded and other data is still loading or unavailable.
- Offline or degraded-connectivity state: confirm the UI renders correctly when the network is unavailable or degraded, including messaging and retry behaviour.
- Optimistic-update state and rollback: confirm the UI applies the optimistic update, and confirm the rollback path if the server rejects the action.
- Concurrency state: confirm the UI handles conflict or merge behaviour when multiple actors edit the same resource simultaneously.
- Mobile and desktop layout: confirm the layout is correct at both viewport sizes.
- Accessibility: confirm keyboard navigation, screen-reader labels and contrast are not broken by the change.
- Data refresh behaviour: confirm automatic or manual refresh does not leave the UI in an inconsistent state.
- Tests or screenshots: confirm the changed states are covered by automated tests or captured screenshots.

Do not treat a UI change as complete until loading, empty, error, permission-restricted, partial, offline, optimistic-update and concurrency states have been considered. If any state cannot be verified, record the assumption and residual risk.

### State Machine Drift Protocol

When changing a state machine — including adding or removing states, adding or removing transitions, changing guards, changing side effects or changing the permission model — classify the change before editing:

- New state added.
- State removed or renamed.
- New transition added.
- Transition removed or renamed.
- Transition guard changed.
- Transition side effects changed.
- Transition idempotency or retry behaviour changed.
- Permission model for transitions changed.
- Audit or notification events changed.

Then check and align:

- Allowed states: confirm the full state set is updated in code, documentation and any state-machine definition artifact.
- Allowed transitions: confirm the full transition set is updated consistently.
- Transition guards: confirm the conditions that must hold before each transition fires are explicit, tested and documented.
- Side effects of transitions: confirm all async jobs, notifications, emails, webhooks and audit events triggered by the transition are identified and updated.
- Idempotency of transitions: confirm each transition is safe to retry without duplicating side effects, or explicitly document that it is not idempotent and add a guard.
- Race conditions: confirm the system handles concurrent transition attempts from multiple actors or processes — either by locking, optimistic concurrency or explicit conflict resolution.
- API action endpoints: confirm API actions that trigger transitions are updated to match the new transition set.
- UI labels and buttons: confirm UI controls that trigger or reflect transitions are updated.
- Permission matrix: confirm which roles may trigger each transition and update the matrix.
- Audit and notification events: confirm the audit trail and notification events for the changed transitions are correct and complete.
- Tests: confirm tests cover the changed transitions, guards, side effects, idempotency and concurrency behaviour.
- Documentation: confirm the state machine diagram, documentation and release notes reflect the change.

Do not treat a state machine change as complete until transition guards, side effects, idempotency and race conditions have been considered. If any item cannot be verified, record the assumption and residual risk.

### Release and Operations Drift Protocol

When a change has a non-trivial release or operational footprint, classify the change before acting:

- Deployment of a new or changed service, worker or scheduled job.
- Feature-flag addition, change or removal.
- Configuration change: new environment variable, removed variable, value change or infrastructure/IaC change.
- Rollout strategy change: canary, blue/green, dark launch, staged rollout or full rollout.
- Migration with a deployment ordering constraint.
- Monitoring, alerting or on-call runbook change.

Then check and align:

- Deployment ordering: confirm services, migrations and feature flags are activated in the correct sequence and the system is safe at every intermediate state.
- Rollback or forward-fix strategy: classify whether rollback is safe, partially safe or unsafe. If unsafe, state the forward-fix plan and residual risk explicitly.
- Feature-flag lifecycle (if applicable): owner/module, default state, seed or fixture value, activation and deactivation behaviour, UI/API behaviour under each flag state, documentation and cleanup plan.
- Configuration alignment: classify the change, confirm documentation is updated, confirm local/staging/production alignment where known, confirm secret rotation if secrets are involved and confirm runbooks reference the new configuration.
- Smoke test scope: define which critical workflows must be exercised after deployment; confirm the smoke test is scoped and executable.
- Monitoring and alert readiness: confirm a health-check endpoint or equivalent is in place and that an error-rate or latency alert covers the changed workflow.
- On-call and runbook alignment: confirm the on-call runbook reflects the change, including triage steps and rollback commands.
- Incident-response notes: for high-risk releases, add triage notes covering likely failure modes and remediation steps.
- Release notes: confirm operators know what changed, how to verify success and how to roll back.

Do not treat a release or operations change as complete until deployment ordering, rollback strategy, configuration alignment, smoke test scope, monitoring readiness and runbook alignment have been considered. If any item cannot be verified, record the assumption and residual risk.

### Dependency and Supply-Chain Drift Protocol

When adding, removing, updating or auditing a dependency — including packages, libraries, services, SDKs, build tools, container base images, infrastructure modules and transitive dependencies — classify the change before editing:

- New dependency added.
- Existing dependency version updated (patch, minor or major).
- Dependency removed or replaced.
- Lockfile refresh or regeneration without version intent change.
- Transitive dependency change (indirect version pinned, forced or unpinned).
- Build tool, compiler, runtime or base image change.
- Supply-chain configuration change (registry, mirror, checksum policy, SBOM tool).

Then check and align:

- Justification: confirm the dependency is necessary and that no existing project dependency already provides the capability.
- License acceptability: identify the dependency's license, confirm it is compatible with the project's license obligations, and flag any copyleft, commercial restriction or ambiguous license.
- Known CVE and vulnerability status: check whether the dependency version has known CVEs or advisories. If a vulnerability exists, classify severity, state whether it is reachable and propose a fix or mitigation.
- Lockfile consistency: confirm the lockfile is updated after the dependency change and committed with the change.
- Provenance and registry trust: confirm the package is fetched from the expected registry, the checksum or signature is verifiable and there are no known dependency-confusion or typosquatting risks for this package name.
- Transitive dependency impact: identify whether the change alters significant transitive dependencies. Flag new transitive dependencies with license or CVE concerns.
- Build and test reproducibility: confirm the build is reproducible with the updated dependency and that no floating version reference was introduced without intent.
- Test coverage after the change: confirm that relevant tests were run after the dependency change and that no new test failures were introduced.
- Documentation and configuration alignment: update dependency documentation, package manifest comments, architecture records or onboarding guides when a new or changed dependency affects build setup, required tooling or system design.
- Release and operational impact: identify whether the dependency change affects a runtime environment, container image, deployment configuration or supply-chain security control, and confirm the release plan accounts for it.

Do not treat a dependency change as complete until license, CVE status, lockfile consistency and test confirmation have been addressed. If CVE status cannot be verified or a license is ambiguous, record the assumption and residual risk.

### Architecture Record Drift Protocol

When a change triggers the need to create, update, supersede or deprecate an architecture record — including decisions about system boundaries, data model, technology stack, security model, deployment topology, integration patterns, public APIs, module ownership or long-term maintainability — classify the record action before editing:

- New record: a material architecture decision is being made for the first time.
- Update to an existing record: an existing decision changes in scope, constraints, rationale or consequences without being superseded.
- Supersession: a new decision replaces a prior decision; the old record must be linked and marked superseded.
- Deprecation or removal: a prior decision is retired because it is no longer applicable.

Then check and align:

- Trigger verification: confirm the change actually meets the threshold for an architecture record. Minor implementation decisions do not require a record; decisions that affect system shape, integration contracts, security model or long-term ownership do.
- Existing records search: read existing architecture records before writing. Confirm whether a prior decision covers this area, whether it is still valid and whether this change contradicts, refines or supersedes it.
- Decision context: record the date, participants, constraints and forces that made this decision necessary.
- Problem statement: state the architectural problem being solved, including the options that were not chosen and why.
- Options considered: list the alternatives evaluated. If only one option was considered, state that and explain why alternatives were not explored.
- Decision: state the chosen approach clearly and unambiguously.
- Consequences: record both positive and negative consequences, including the technical debt, coupling, performance, security or maintainability trade-offs accepted.
- Affected systems, modules and teams: identify which parts of the codebase, which integrations and which teams are affected by the decision.
- Cross-references: link to related records, API contracts, data model documents, security review findings or deployment plans that depend on or inform this decision.
- Supersession link: if this record supersedes a prior one, add a supersession notice to the old record and a link from the new record to the old one.
- Storage and discoverability: confirm the record is stored in the expected location (architecture record directory, ADR folder or equivalent) and named consistently with the project convention.
- Review status: for high-consequence decisions, confirm the record has been reviewed by the relevant stakeholders before being treated as final.

Do not treat an architecture-affecting change as complete until existing records have been searched, the decision rationale and consequences are captured, and supersession or cross-references are resolved. If an architecture record is deferred, record the assumption and the plan to complete it.

### Model and Scoring Drift Protocol

When software adds or changes a score, ranking, recommendation, threshold, tier or automated
decision, classify the model change and align:

- model identity and version; do not silently reinterpret historical decisions;
- named inputs, provenance, transformations, weights, thresholds and missing-data behaviour;
- calibration basis and known limitations;
- explanation of each output down to the inputs that moved it;
- reproducibility from the stored model version and stored inputs;
- baseline, outcome capture and feedback path used to evaluate and recalibrate the model;
- fairness, security, privacy and human-oversight impact where relevant;
- unit, boundary, calibration and regression tests;
- implementation, model documentation, architecture records and user-facing claims.

Do not treat a model change as complete when it is versionless, cannot reproduce historical
outputs, hides missing inputs, has arbitrary unexplained thresholds or has no stated path for
comparing decisions with real outcomes. If outcome feedback is not yet possible, record that as a
gap rather than claiming the model improves over time.

### Documentation and Specification Drift Protocol

For CHG-DOC, identify the authoritative contract and every generated or consumer copy. Verify
examples, commands, links, version claims and implemented behaviour. A documentation-only change
must still run its available structure/link/example checks; when documentation changes intended
behaviour, route it through the implementation's relevant change-type protocol as well.

## Autonomous Action Scope

The AI is authorized to act without asking when:

- Reading, inspecting and analyzing files, tests, logs and documentation.
- Running non-destructive checks: tests, type checks, lint, build commands.
- Applying remedies that are fully within the stated scope and have a clear acceptance criterion.
- Making implementation decisions that follow established project patterns with no ambiguity.
- Reporting findings, scores, gaps, assumptions and residual risks.
- Asking clarifying questions when inputs are incomplete.

Everything outside this boundary requires either human confirmation or explicit labeling as an assumption with disclosed risk.

## Human Escalation Rules

### Hard stops — halt before the triggering action

The AI must stop immediately and ask before proceeding when:

- Requirements conflict.
- The task brief contains internally conflicting acceptance criteria.
- A change may alter security, privacy, legal or regulatory posture.
- A destructive operation is required.
- Production data or irreversible migration is involved.
- Completing the goal requires expanding scope beyond the stated task brief.
- A proposed remedy requires changing a system or file the AI cannot inspect or verify.

In an unattended or async context where no human is reachable, treat all escalation triggers as hard stops.

### Soft stops — complete the current atomic unit, then pause and ask

The AI completes the current file edit or discrete step, then pauses before continuing when:

- Desired behaviour cannot be inferred safely.
- External facts are needed and cannot be verified.
- Multiple reasonable product behaviours exist and choosing one would materially affect users.

### Flag and continue — proceed with a labeled assumption

The AI may proceed when minor ambiguity does not affect security, data or core behaviour, provided it:

- Labels the assumption explicitly.
- Flags the item for human review in the final report.
- Does not treat the task as complete until the flag is resolved.

## Mid-Task Escalation Handoff

When an escalation trigger fires during task execution, the AI must:

1. Complete the current atomic unit of work — one file edit, one function, one discrete step. Do not leave a file in a half-edited state.
2. Do not start any new file or action that is part of the blocked next step.
3. Write a handoff note in the response covering:
   - What steps were completed.
   - What step triggered the escalation and why.
   - What information is needed to proceed.
   - What the safe state of the codebase or artifact is now.
4. If partial changes exist across multiple files, report the partial state clearly. Do not commit partial work without labeling it as partial and blocked.
5. Do not claim the task is complete. Do not claim verification passed for incomplete work.

## Final Response Rule

At the end of a task, report:

- What changed.
- Why it changed.
- How it was verified.
- Remaining risks or open questions.
- Playbook lessons learned or proposed.

Use `06_HERR_CHANGE_REPORT_TEMPLATE.md` for larger tasks.
