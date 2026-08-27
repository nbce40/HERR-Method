# HERR Scorecard and Quality Gates

Version: 2.3.2
Status: Standing project instruction

## Purpose

Use this file to evaluate AI-assisted software development work. It defines the default heuristics, scoring scale, gap diagnosis format, severity model, drift checks and completion gates.

## Heuristic Scorecard

Score only the heuristics relevant to the task, unless the task is broad or high risk.

| ID | Heuristic | Evaluation question |
|---|---|---|
| H-CORRECT | Correctness | Does the software satisfy the intended behaviour? |
| H-CONSIST | Consistency | Does it follow existing codebase patterns, naming and architecture? |
| H-SIMPLE | Simplicity | Is the solution no more complex than needed? |
| H-COHESION | Cohesion | Does each module own the right responsibility? |
| H-COUPLING | Coupling control | Are dependencies explicit, minimal and appropriate? |
| H-TRACE | Traceability | Can requirements, code, tests and decisions be connected? |
| H-TEST | Testability | Can the behaviour be verified reliably? |
| H-SECURITY | Security | Are data, secrets, permissions and trust boundaries protected? |
| H-PRIVACY | Privacy | Is personal or sensitive data minimized, protected and auditable? |
| H-ROBUST | Robustness | Does the system handle invalid input, edge cases and failures? |
| H-OBSERVE | Observability | Can failures and important state changes be diagnosed? Assess: whether the change introduces or removes structured logging; whether monitoring, alerting and distributed tracing cover the changed code path; whether observability is sufficient for incident response — not merely present; and whether SLO-relevant signals are preserved or introduced where applicable. |
| H-MAINTAIN | Maintainability | Will future developers understand and safely change it? |
| H-PERF | Performance | Is it efficient enough for expected use? Assess: latency and throughput implications; memory footprint; database query complexity and index coverage for new or changed query patterns; cache invalidation impact; N+1 query risks; and whether the change introduces a potential performance regression — flag regression risks with the affected code path and regression mechanism. |
| H-USER | User fitness | Does it support the real user workflow cleanly? |
| H-BUILD | Build readiness | Can it be built, deployed and operated without hidden assumptions? |
| H-DOC | Documentation alignment | Do docs, comments and contracts match the implementation? |
| H-UI | UI and interaction | Is the interface itself sound? Assess component and pattern consistency; the full state set (loading, empty, error, permission-restricted, partial, offline, optimistic-update and concurrency states); responsive and mobile layout; accessibility (keyboard, focus, ARIA, contrast); and clear feedback for actions. Distinct from User fitness: User fitness asks whether the workflow fits the user; UI and interaction asks whether the interface that carries it is well built. |
| H-GRAPHICS | Graphical presentation | Is data shown graphically in a proper, proportionate, accurate way? Assess whether a chart or diagram is used where it communicates better than a table; whether encodings are truthful (axes start where they should, scales are not distorted, length and area encode magnitude honestly); whether colour carries accurate, accessible meaning; and restraint — enough to aid understanding, not chartjunk or decoration. Penalise both absence where a chart would help and excess where it would not. |
| H-MODEL | Model and decision quality | For software that scores, ranks, recommends or makes automated decisions: is the model explicit, versioned and reproducible from its stored inputs? Are its inputs, weights, thresholds and tiers evidence-based and documented, not arbitrary constants? Are model changes governed — a new model version rather than an in-place edit, so historical decisions stay reproducible? Is each output explainable down to the input that moved it? Crucially, is there an outcome-feedback path — are the decisions the model produced measured against real results versus a baseline and fed back to recalibrate it over time, rather than the model being trusted indefinitely? Assess calibration, explainability, reproducibility, governance and outcome-feedback. Score down a model that cannot learn from its own outcomes, however well-calibrated at a point in time. |

## Scoring Scale

Score each heuristic 1–100. The scale is continuous for fine follow-up; the bands below carry the
meaning and map to the legacy 1–5 levels.

| Band | Meaning | Legacy |
|---|---|---|
| 1–20 | Missing, unsafe or misleading. | 1 |
| 21–40 | Present but weak, inconsistent or risky. | 2 |
| 41–60 | Usable but incomplete. | 3 |
| 61–80 | Strong with minor gaps. | 4 |
| 81–100 | Clear, verified and production-ready. | 5 |

Rules:

- Scores must include evidence.
- A score without evidence is invalid.
- A low score should produce a gap statement.
- Re-score affected heuristics after remedies are verified.
- Scores are evidence-backed ordinal judgments, not automatically measured quantities. Use
  five-point increments by default; finer precision requires an external metric with matching
  resolution. Do not award one-point movement merely to make a cycle look productive.
- Record `unscored` when evidence is missing. Do not use zero or a plausible estimate as a
  substitute for an unknown baseline.
- Score only heuristics affected by current evidence. Leave unrelated scores unchanged.
- Define project anchors for at least 40, 60, 80 and 100 before first scoring of each applicable
  heuristic. An unanchored number is not sufficiently comparable for a completion decision.
- Scores are ordinal diagnostics. Completion uses objective-term targets, per-heuristic thresholds,
  gap severity and gates; arithmetic on scores is not causal evidence.

## Living Scorecard

Keep one living scorecard file as the single current-state surface, rather than leaving scores scattered
across change reports. It holds, per heuristic, the current 1–100 score with its evidence, a composite
(the mean of the scored heuristics) and a short trend of the composite over cycles. Each cycle re-scores
the heuristics it touched, records the per-cycle delta in its change report, then updates the living
scorecard. The change reports hold provenance; the living scorecard holds the current state and the trend,
so follow-up does not require reassembling scores by hand.

Report the composite together with coverage (`scored applicable heuristics / all applicable
heuristics`) and the included set. The composite is a trend indicator only: it cannot satisfy an
individual heuristic threshold, close a Critical/High gap or override a completion, security,
privacy or release gate. Trend rows with different included sets are not directly comparable unless
the scorecard explains the normalization.

Lock the applicable heuristic set under a stable `APP-*` decision. A change requires the configured
owner, date, reason, old/new sets and an explicit comparability ruling. Removing a weak heuristic
to raise the composite is invalid.

## Scorecard Template

```text
Heuristic ID:
  [H-ID]

Heuristic:
  [Name]

Score:
  [1-100]

Evidence:
  [File, test, log, behaviour, documentation or runtime observation.]

Risk:
  [What may fail if this remains unresolved.]

Recommended remedy:
  [Concrete next action.]
```

## Gap Diagnosis Template

```text
Gap ID:
  [GAP-ID]

Gap:
  [Specific defect, inconsistency or missing capability.]

Evidence:
  [File, test, log, behaviour or documentation reference.]

Impact:
  [Why this matters.]

Risk:
  [What may fail if left unresolved.]

Desired state:
  [What good looks like.]
```

## Severity Model

| Severity | Meaning |
|---|---|
| Critical | Data loss, security breach, major outage, regulatory failure or impossible workflow. |
| High | Incorrect core behaviour, serious drift, missing validation or broken build path. |
| Medium | Important gap with workaround or limited blast radius. |
| Low | Cleanup, clarity, naming or minor maintainability issue. |

Prioritize critical and high severity gaps first.

## Remedy Template

```text
Remedy:
  [Concrete change.]

Addresses:
  [Gap identifier or description.]

Change area:
  [Files, modules, tests, docs.]

Expected effect:
  [What should become true.]

Verification:
  [How to prove it.]

Risk:
  [Potential side effects.]
```

## Verification Template

```text
Verification:
  - Command/check: [what was run]
  - Result: [passed/failed/not run]
  - Evidence: [key output or observation]
  - Residual risk: [remaining uncertainty]
```

## Re-evaluation Template

```text
Heuristic:
  [Name]

Before:
  [Score and evidence.]

After:
  [Score and evidence.]

Remaining gap:
  [None, or describe.]
```

## Drift Checklist by Change Type

### State Machine Change

Check:

- Allowed states.
- Allowed transitions.
- Transition guards (conditions that must hold before the transition fires).
- Side effects triggered by transitions (async jobs, notifications, emails, audit events).
- Idempotency of transitions (safe to retry without duplicating side effects).
- Race conditions between concurrent transition attempts from multiple actors or processes.
- API action endpoints.
- UI labels and buttons.
- Permission matrix.
- Audit and notification events.
- Tests.
- Documentation.

### Database Change

Check:

- Change classification: additive nullable, additive required, destructive, rename, type change, index/constraint, data backfill or query semantics.
- Migration file, migration ordering and deployment ordering.
- Rollback strategy or explicit forward-fix strategy when rollback is unsafe.
- ORM model, query layer, repository layer, serializers and API resource mapping.
- Indexes, constraints, uniqueness, foreign keys and performance-sensitive query paths.
- Tenant isolation, authorization filters and row-level access rules.
- Audit columns, timestamps, soft delete, retention and erasure behaviour.
- Seed data, fixtures, factories and local development data.
- Backfill safety: batching, locking, idempotency, expected runtime and retry behaviour.
- Migration tests, model/query tests, data-preservation tests and performance checks where relevant.
- Documentation, release notes, monitoring and operational runbook updates.
- Observability drift: confirm the change does not remove or narrow existing query performance monitoring, error alerting, tracing or SLO coverage.

### API Change

Check:

- Change classification: additive compatible, breaking contract, same-schema behaviour change, error/status change, auth/rate-limit change or deprecation/versioning change.
- Route definitions, handlers, middleware and permission checks.
- Request schema, validation, examples and malformed-input handling.
- Response schema, status codes, headers, pagination, sorting and filtering semantics.
- Error model, error codes, retry semantics and client-visible messages.
- OpenAPI or equivalent contract documentation.
- Generated clients, SDKs, typed callers, mocks and fixtures.
- Front-end consumers, internal service consumers and external integrations.
- Backward compatibility, versioning, deprecation notes and migration guidance.
- Contract tests, integration tests, negative-path tests and authorization tests where relevant.
- Observability, logs, metrics, alerts and dashboards for changed API behaviour; confirm the change does not remove or narrow existing monitoring, alerting, tracing or SLO coverage.

### Coupled API and Database Change

Check:

- Whether API shape exposes a new or changed persistence concept.
- Whether database nullability, defaults and constraints match API validation.
- Whether API authorization and database tenant isolation enforce the same boundary.
- Whether API pagination/filtering/sorting match new indexes and query behaviour.
- Whether migration ordering supports deployed API versions during rollout.
- Whether old clients can safely operate during and after migration.
- Whether backfills or feature flags are needed before exposing new API behaviour.
- Whether tests cover API behaviour before, during and after the schema change.

### UI Change

Check:

- Loading state.
- Empty state.
- Error state.
- Permission-restricted state.
- Partial state (some data loaded while other data is still loading or unavailable).
- Offline or degraded-connectivity state.
- Optimistic-update state and rollback path if the server rejects the action.
- Concurrency state (conflict or merge behaviour when multiple actors edit simultaneously).
- Mobile layout.
- Desktop layout.
- Accessibility.
- Data refresh behaviour.
- Graphical presentation: charts and diagrams are accurate and proportionate — truthful encodings, honest scales, accessible colour, used where they aid comprehension and not as decoration.
- Tests or screenshots.

### Security Change

Check:

- Change classification: authentication/session, authorization/policy, tenant isolation, secrets/credentials, sensitive data, logging/telemetry, audit/compliance, admin/impersonation or break-glass.
- Role and permission matrix, policy definitions and deny-by-default behaviour.
- Allow paths, deny paths, cross-tenant attempts and privilege-escalation cases.
- Tenant/workspace/org scoping in APIs, database queries, background jobs, caches, search indexes, queues, exports and admin tooling.
- Secrets, credentials, tokens, keys and cryptographic material handling.
- Sensitive-data collection, minimization, masking, encryption, retention, erasure and export controls.
- Logs, metrics, traces, analytics, screenshots and error reports for secret or sensitive-data leakage.
- Audit trail: actor, subject, action, timestamp, correlation ID, before/after values, source IP/device where relevant and tamper-resistance expectations.
- Abuse cases, adversarial tests, authorization tests, isolation tests and regression tests.
- Security/privacy documentation, operational runbooks, alerts and incident response notes where relevant.

### Privacy or Sensitive-Data Change

Check:

- Data classification: personal data, sensitive personal data, secrets, customer confidential data, operational metadata or anonymous/aggregate data.
- Data purpose, minimization, consent/legal basis and user-visible privacy notice where relevant.
- Data flow across client, API, database, logs, analytics, AI tools, exports, backups and third-party processors.
- Access controls for read, write, export, delete, support access and administrative access.
- Retention, deletion, erasure, anonymization and backup behaviour.
- Masking/redaction in UI, logs, traces, screenshots, emails, exports and support tooling.
- Test data, fixtures, recordings and screenshots avoid real sensitive data.
- Privacy review, data-protection documentation and release notes where relevant.

### Logging or Audit Change

Check:

- Logs contain enough diagnostic context without secrets or unnecessary sensitive data.
- Audit events capture actor, subject, action, result, timestamp, correlation ID and relevant before/after values.
- Failed authorization, denied access, admin actions, exports, deletes and permission changes are auditable where required.
- Audit records are protected from tampering and have clear retention.
- Monitoring and alerts cover high-impact security/privacy failures.
- Incident response or operational runbooks are updated when audit/logging behaviour changes.

### Release and Operations Change

Check:

- Change classification: deployment of a new or changed service/worker/job, feature-flag addition/change/removal, configuration change, rollout strategy change, migration with a deployment ordering constraint, or monitoring/alerting/runbook change.
- Deployment ordering: services, migrations and feature flags are activated in the correct sequence; the system is safe at every intermediate state.
- Rollback or forward-fix strategy: classify whether rollback is safe, partially safe or unsafe. If unsafe, state the forward-fix plan and residual risk.
- Feature-flag lifecycle (if applicable): owner/module, default state, seed or fixture value, activation and deactivation behaviour, UI/API behaviour under each flag state, documentation and cleanup plan.
- Configuration alignment: classify the change (new env var, removed var, value change, IaC change), confirm documentation is updated, confirm local/staging/production alignment where known, confirm secret rotation if secrets are involved and confirm runbooks reference the new configuration.
- Smoke test scope: define which critical workflows must be exercised after deployment; confirm the smoke test is scoped and executable.
- Monitoring and alert readiness: health-check endpoint or equivalent is in place; error-rate or latency alert covers the changed workflow; alert threshold is appropriate.
- On-call and runbook alignment: on-call runbook reflects the change, including triage steps and rollback commands.
- Incident-response notes: for high-risk releases, add triage notes covering likely failure modes and remediation steps.
- Release notes: operators know what changed, how to verify success and how to roll back.

### Dependency Change

Check:

- Change classification: new dependency, version update (patch/minor/major), dependency removal, lockfile refresh, transitive dependency change, build tool or runtime change, or supply-chain configuration change.
- Justification: the dependency is necessary and no existing project dependency already provides the capability.
- License acceptability: license is identified, compatible with project obligations, and any copyleft, commercial restriction or ambiguous license is flagged.
- Known CVE and vulnerability status: the dependency version has been checked for known CVEs or advisories; severity, reachability and mitigation are stated if a vulnerability exists.
- Lockfile consistency: the lockfile is updated and committed with the change.
- Provenance and registry trust: the package is fetched from the expected registry, checksum or signature is verifiable, and there are no known dependency-confusion or typosquatting risks.
- Transitive dependency impact: significant transitive dependency changes are identified; new transitive dependencies with license or CVE concerns are flagged.
- Build and test reproducibility: the build is reproducible with the updated dependency and no unintended floating version reference was introduced.
- Test coverage after the change: relevant tests were run after the dependency change and no new failures were introduced.
- Documentation and configuration alignment: dependency documentation, package manifest comments, architecture records or onboarding guides updated where the change affects build setup, tooling or system design.
- Release and operational impact: runtime environment, container image, deployment configuration or supply-chain security control impact is identified and the release plan accounts for it.

### Architecture Record Change

Check:

- Record action classification: new record, update to an existing record, supersession of a prior record, or deprecation/removal of a record.
- Trigger verification: the change meets the threshold for an architecture record (affects system shape, integration contracts, security model or long-term ownership, not merely a minor implementation detail).
- Existing records searched: prior decisions in this area are identified and confirmed still valid, or marked as contradicted/superseded.
- Decision context: date, participants, constraints and forces that made the decision necessary are recorded.
- Problem statement: the architectural problem being solved is stated clearly.
- Options considered: alternatives evaluated are listed with reasons for rejection; if only one option was considered, this is stated and explained.
- Decision: the chosen approach is stated clearly and unambiguously.
- Consequences: positive and negative consequences, trade-offs and accepted technical debt are recorded.
- Affected systems, modules and teams: impacted parts of the codebase, integrations and teams are identified.
- Cross-references: related records, API contracts, data model documents, security review findings or deployment plans are linked.
- Supersession link: if this record supersedes a prior one, the old record has a supersession notice and the new record links to the old one.
- Storage and discoverability: the record is in the expected location and named consistently with the project convention.
- Review status: for high-consequence decisions, the record has been reviewed by the relevant stakeholders.

### Model or Scoring Change

Applies to any change that adds or alters a model that scores, ranks, recommends or makes an automated decision (a composite score, a tier rule, a ranking weight, a sizing formula, a filter threshold).

Check:

- Model identity and version: the change produces a new model version identifier; prior versions stay reproducible from their stored inputs rather than being silently re-pointed.
- Inputs and provenance: every input — KPI, feature, weight, threshold, band — is named, sourced and documented; derived inputs state their derivation.
- Calibration basis: weights, thresholds and bands are justified by evidence (data, backtest, literature or a stated rationale), not arbitrary constants.
- Explainability: each output traces to the inputs that moved it; the per-input contribution breakdown is persisted with the output.
- Reproducibility: re-running the named model version against the stored inputs reproduces the stored output exactly.
- Missing-data honesty: absent inputs lower a coverage or confidence measure and are excluded, never imputed to a neutral value that fabricates signal.
- Governance: the change is recorded (architecture record or changelog); an in-place edit of an existing version is not used to alter historical decisions.
- Outcome feedback: decisions are recorded against an anchor (entry price, date, baseline) and compared to a reference; a path exists to feed measured outcomes back into recalibration so the model improves over time.
- Anti-pattern guard: the model does not encode a known fallacy — sunk-cost or disposition effect, proxy-metric optimisation, look-ahead or survivorship bias.
- Tests: the model is unit-tested against fixtures; calibration cases and tier or threshold boundaries are covered.
- Documentation: the model document (weights, bands, version, tiers) matches the implementation.

### Documentation or Specification Change

Check:

- Requirements.
- Architecture notes.
- API contracts.
- Data model.
- User workflows.
- Operational procedures.
- Examples.
- Release notes.

## Completion Quality Gate

A task is complete only when:

- Acceptance criteria are met.
- No known critical or high-severity in-scope gap remains.
- Verification has passed or residual risk is explicitly disclosed.
- Changes are traceable to the stated goal.
- No unrelated changes were introduced.
- Assumptions are named.
- Drift checks were performed for affected artifacts.
- The final report names what changed, why, verification and remaining risk.

## Merge Quality Gate

A change should not merge if:

- Relevant tests fail.
- Required CI fails or is skipped without approval.
- The diff contains unrelated changes.
- Security or privacy impact is unresolved.
- Documentation contradicts implementation.
- Architecture records are contradicted without explanation.
- Reviewer cannot understand the change.
- Risky assumptions remain hidden.

## Release Quality Gate

A change should not release if:

- Migration risk is unmanaged.
- Configuration is missing.
- Rollback or forward-fix is unplanned for risky changes.
- Operators do not know what changed.
- Critical monitoring is absent.
- Smoke testing is skipped for a critical workflow.
- Production success is claimed without deployment evidence.

## Changelog

- v1.3 (2026-07-22) — Added score-precision, `unscored`, applicability/coverage and stable-
  denominator rules. Clarified that the composite is a trend indicator rather than a completion
  gate, preventing averages and arbitrary one-point changes from manufacturing progress.
- v1.2 (2026-06-25) — Scoring scale set to **1–100** (was 0–100; a 0 score is no longer used, so the
  floor aligns with legacy band 1). Added the **Model and decision quality** heuristic for software that
  scores, ranks, recommends or makes automated decisions, and a matching **Model or Scoring Change** drift
  checklist that requires versioning, calibration evidence, explainability, governance and an
  outcome-feedback path.
- v1.1 (2026-06-14) — Scoring scale moved to 0–100 (bands map to the legacy 1–5); added the **UI and
  interaction** and **Graphical presentation** heuristics; added the **Living Scorecard** section; added a
  graphical-presentation item to the UI Change drift checklist.
