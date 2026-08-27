# HERR Task Brief Template

Version: 2.3.3

Use this template when asking an AI to perform software development work under the HERR Method.

## Full Task Brief

```text
Use the HERR Method and the project instruction files.

Goal:
  [What outcome should be achieved?]

Context:
  [Relevant product, technical or business background.]

Scope:
  [Files, modules, behaviours, screens, APIs or documents in scope.]

Non-goals:
  [What should not be changed?]

Constraints:
  [Frameworks, style, performance, security, privacy, regulatory or business rules.]

Acceptance criteria:
  [Observable conditions that prove the task is complete.]

Verification:
  [Tests, type checks, lint checks, builds, runtime checks, browser checks or manual inspections to run.]

Risk tolerance:
  [Low, medium or high. Explain what uncertainty is acceptable.]

Human escalation:
  [Decisions the AI must not make without asking.]

Expected output:
  [Code changes, tests, docs, report, PR summary or other deliverables.]
```

## Compact Task Brief

Use this for small tasks:

```text
Use the HERR Method.

Goal:
  [Goal]

Scope:
  [Scope]

Acceptance criteria:
  [Criteria]

Verification:
  [Checks to run]
```

## Bug Fix Brief

```text
Use the HERR Method to fix this bug.

Bug:
  [Observed incorrect behaviour.]

Expected behaviour:
  [What should happen instead.]

Evidence:
  [Error message, failing test, log, screenshot, reproduction steps or file reference.]

Scope:
  [Likely affected area.]

Non-goals:
  [What should not be changed.]

Acceptance criteria:
  - The bug is fixed.
  - A regression test is added or an existing test proves the fix.
  - Relevant tests/checks pass.
  - Residual risk is reported.
```

## Feature Brief

```text
Use the HERR Method to implement this feature.

Feature:
  [User-visible or system capability.]

User/workflow need:
  [Who needs it and why.]

Scope:
  [UI, API, data, backend, docs and tests in scope.]

Non-goals:
  [What is explicitly out of scope.]

Acceptance criteria:
  - [Criterion 1]
  - [Criterion 2]
  - [Criterion 3]

Engineering controls:
  - Version-control awareness.
  - Tests.
  - CI-equivalent checks where available.
  - Documentation/contract alignment.
  - Security/privacy impact assessment.
  - Release impact assessment.
```

## Refactoring Brief

```text
Use the HERR Method for a scoped refactor.

Goal:
  [Why this refactor is needed.]

Scope:
  [Exact modules/files/patterns to change.]

Non-goals:
  - Do not change user-visible behaviour.
  - Do not change public APIs unless explicitly listed.
  - Do not introduce new dependencies unless justified.

Acceptance criteria:
  - Behaviour remains equivalent.
  - Relevant tests pass.
  - Diff is reviewable.
  - Any residual risk is reported.
```

## Security-Sensitive Brief

```text
Use the HERR Method with security review.

Goal:
  [Security-sensitive change.]

Trust boundary:
  [Authentication, authorization, tenant isolation, personal data, secrets, file handling or external integration.]

Scope:
  [Affected files/modules.]

Acceptance criteria:
  - Correct behaviour is implemented.
  - Abuse cases are considered.
  - Authorization/isolation tests are added or run where practical.
  - Secrets and sensitive data are not logged or exposed.
  - Residual security risk is reported.
```

## Authorization and Tenant-Isolation Brief

```text
Use the HERR Method for an authorization or tenant-isolation change.

Boundary:
  [Role, permission, policy, tenant/workspace/org boundary, admin access or support-access workflow.]

Change classification:
  [Authentication/session, authorization/policy, tenant isolation, admin/impersonation, support access, break-glass.]

Protected resources:
  [Data, APIs, UI actions, exports, background jobs, queues, caches, search indexes or audit records.]

Scope:
  [Policy definitions, API handlers, query scopes, UI states, jobs, docs and tests in scope.]

Acceptance criteria:
  - Role/permission matrix is updated or confirmed unaffected.
  - Allow paths and deny paths are tested or residual risk is stated.
  - Cross-tenant or cross-workspace access attempts are tested where relevant.
  - Admin/support/break-glass behaviour is audited where relevant.
  - Logs and audit events do not expose secrets or unnecessary sensitive data.
```

## Privacy, Logging and Audit Brief

```text
Use the HERR Method for a privacy, logging or audit change.

Data/audit change:
  [Sensitive data, personal data, logs, metrics, traces, analytics, exports, retention, deletion or audit events.]

Data classification:
  [Personal data, sensitive personal data, secret, customer confidential data, operational metadata, anonymous/aggregate data.]

Data flow:
  [Client, API, database, logs, analytics, AI tools, exports, backups, third-party processors.]

Scope:
  [Code, config, docs, runbooks, tests and release notes in scope.]

Acceptance criteria:
  - Data purpose, minimization, retention and erasure behaviour are clear.
  - Logs/traces/metrics/screenshots do not expose secrets or unnecessary sensitive data.
  - Audit events include actor, subject, action, result, timestamp and correlation ID where relevant.
  - Test data, fixtures and recordings do not use real sensitive data.
  - Privacy/security review needs and residual risks are reported.
```

## API Change Brief

```text
Use the HERR Method for an API change.

API change:
  [Route, operation, contract or behaviour to change.]

Change classification:
  [Additive compatible, breaking contract, same-schema behaviour change, error/status change, auth/rate-limit change, deprecation/versioning change.]

Consumers:
  [Front-end, internal service, external integration, generated client or unknown.]

Scope:
  [Routes, handlers, schemas, clients, docs and tests in scope.]

Non-goals:
  [What API behaviour must remain unchanged.]

Acceptance criteria:
  - Request schema, response schema and error model are aligned.
  - OpenAPI or equivalent docs are updated or confirmed unaffected.
  - Generated clients/mocks/typed callers are updated or confirmed unaffected.
  - Consumer impact is checked or residual risk is stated.
  - Contract/integration/negative-path tests are added or run where practical.
```

## Coupled API and Database Change Brief

```text
Use the HERR Method for a coupled API and database change.

Contract and data change:
  [API operation plus schema/persistence change and why they must ship together.]

Compatibility matrix:
  [Old/new API consumers × old/new schema/deployment states.]

Migration and rollout:
  [Expand/backfill/contract order, flags, dual read/write and expected duration.]

Rollback or forward-fix:
  [Safe states, irreversible steps and recovery owner.]

Acceptance criteria:
  - API and database drift checklists both pass.
  - Every intermediate deployment state is compatible or explicitly gated.
  - Contract, migration, data-preservation and negative-path tests pass.
  - Consumer, generated-client, observability and release artifacts are aligned.
```

## UI Change Brief

```text
Use the HERR Method for a UI change.

UI change:
  [Screen, workflow, route, component or interaction to change.]

Change classification:
  [New screen, updated workflow, data-loading change, error-handling change, permission-restricted change,
   offline behaviour change, optimistic-update change or concurrency/conflict-handling change.]

States in scope:
  [Which of the following apply: loading, empty, error, permission-restricted, partial, offline/degraded,
   optimistic-update, concurrency. List expected behaviour for each applicable state.]

Layout targets:
  [Mobile, desktop or both.]

Scope:
  [Components, routes, data hooks, API calls, tests and docs in scope.]

Non-goals:
  [What must not change.]

Acceptance criteria:
  - Loading state renders correctly while data is fetching.
  - Empty state renders correctly when no data is available.
  - Error state renders and recovers correctly when the data source returns an error.
  - Permission-restricted state renders correctly when the user lacks permission.
  - Partial state renders correctly when some data is loaded and other data is still loading or unavailable.
  - Offline or degraded-connectivity state renders correctly, including messaging and retry behaviour.
  - Optimistic-update is applied correctly and the rollback path is handled if the server rejects the action.
  - Concurrency conflicts are handled correctly when multiple actors edit the same resource.
  - Layout is correct at mobile and desktop viewport sizes.
  - Accessibility is not broken (keyboard navigation, screen-reader labels, contrast).
  - Data refresh does not leave the UI in an inconsistent state.
  - Changed states are covered by automated tests or captured screenshots.
```

## State Machine Change Brief

```text
Use the HERR Method for a state machine change.

State machine:
  [Name or identifier of the state machine being changed.]

Change classification:
  [New state, removed state, new transition, removed transition, changed guard, changed side effects,
   changed idempotency, changed permission model, changed audit or notification events.]

States:
  [List all states, marking which are new, changed or removed.]

Transitions:
  [List all transitions affected, with source state and target state.]

Guards:
  [Conditions that must hold before each affected transition may fire.]

Side effects:
  [Async jobs, notifications, emails, webhooks and audit events triggered by affected transitions.]

Idempotency:
  [Which transitions are safe to retry and which are not. For non-idempotent transitions, state the guard or lock.]

Concurrency:
  [How the system handles concurrent transition attempts (locking, optimistic concurrency, conflict resolution).]

Scope:
  [State machine code, API endpoints, UI labels and buttons, permission matrix, audit events, tests and docs in scope.]

Non-goals:
  [What state machine behaviour must remain unchanged.]

Acceptance criteria:
  - The full state set is updated in code, documentation and any state-machine definition artifact.
  - Transition guards are explicit, tested and documented.
  - Side effects of transitions are identified, updated and tested.
  - Transitions are idempotent or explicitly documented as non-idempotent with a guard.
  - Concurrent transition attempts are handled without race conditions or explicit conflict resolution is documented.
  - API action endpoints match the updated transition set.
  - UI labels and buttons reflect the updated transitions and states.
  - The permission matrix is updated for changed transitions.
  - Audit and notification events are correct and complete.
  - Tests cover changed transitions, guards, side effects, idempotency and concurrency behaviour.
  - Documentation and release notes reflect the state machine change.
```

## Database Change Brief

```text
Use the HERR Method for a database change.

Database change:
  [Schema, migration, query behaviour, persistence lifecycle or data movement to change.]

Change classification:
  [Additive nullable, additive required, destructive, rename, type change, index/constraint, data backfill, query semantics.]

Data risk:
  [Data preservation, tenant isolation, rollback, backfill, locking or performance concerns.]

Scope:
  [Migration, model, query layer, seeds, API/UI consumers, docs and tests in scope.]

Non-goals:
  [What data or behaviour must not change.]

Acceptance criteria:
  - Migration ordering and deployment ordering are clear.
  - Rollback or forward-fix strategy is stated.
  - ORM/query layer, seeds and fixtures are aligned.
  - Tenant isolation, audit, retention and deletion effects are checked.
  - Migration/model/data-preservation tests are added or run where practical.
  - Release notes, monitoring or runbook updates are made when needed.
```

## Release and Operations Brief

```text
Use the HERR Method for a release or operations change.

Release/operations change:
  [Deployment, feature-flag activation or removal, configuration change, rollout strategy, monitoring change or runbook update.]

Change classification:
  [New/changed service or job, feature-flag addition/change/removal, configuration change, rollout strategy change,
   migration with deployment ordering constraint, monitoring/alerting change.]

Release risk:
  [Deployment ordering constraints, rollback safety, data or configuration migration, canary or staged rollout.]

Scope:
  [Services, jobs, flags, configuration, deployment scripts, IaC, runbooks, monitoring, tests and release notes in scope.]

Non-goals:
  [What must not change during this release.]

Acceptance criteria:
  - Deployment ordering is clear and the system is safe at every intermediate state.
  - Rollback or forward-fix strategy is stated; if rollback is unsafe, the forward-fix plan is recorded.
  - Feature-flag lifecycle is documented if a flag is involved (default, seed, activation, deactivation, cleanup).
  - Configuration changes are classified and documented; secret rotation is addressed if secrets are involved.
  - Smoke test scope is defined for critical workflows.
  - Monitoring and alert readiness is confirmed (health check, error-rate or latency alert in place).
  - On-call runbook reflects the change (triage steps, rollback commands).
  - Release notes are complete: operators know what changed, how to verify success and how to roll back.
```

## Dependency Change Brief

```text
Use the HERR Method for a dependency change.

Dependency change:
  [Package, library, service, SDK, build tool, container base image, infrastructure module or transitive dependency to add, update, remove or audit.]

Change classification:
  [New dependency, version update (patch/minor/major), dependency removal, lockfile refresh, transitive dependency change,
   build tool or runtime change, or supply-chain configuration change.]

Justification:
  [Why this dependency is needed (or why the version must change). State whether any existing project dependency already provides the capability.]

License and CVE:
  [License identifier and compatibility assessment. Known CVE or advisory status; severity, reachability and mitigation if a vulnerability exists.]

Provenance:
  [Registry and package name. Any dependency-confusion or typosquatting risk for this name.]

Transitive impact:
  [Significant transitive dependency changes introduced. Any transitive CVE or license concerns.]

Scope:
  [Package manifest, lockfile, build scripts, container images, deployment configuration, architecture records, tests and docs in scope.]

Non-goals:
  [What must not change as part of this dependency update.]

Acceptance criteria:
  - Dependency is justified and no existing project dependency already provides the capability.
  - License is acceptable and documented.
  - Known CVE status is checked; any vulnerability is assessed and a mitigation or deferral decision is recorded.
  - Lockfile is updated and committed with the change.
  - Provenance is verified (registry, checksum or signature).
  - Transitive dependency impact is identified; any new CVE or license concern is flagged.
  - Build is reproducible with the updated dependency and no unintended floating version reference was introduced.
  - Relevant tests were run after the change and no new failures were introduced.
  - Documentation, onboarding guides or architecture records updated where the change affects build setup, tooling or system design.
  - Release and operational impact is identified and the release plan accounts for it.
```

## Architecture Record Change Brief

```text
Use the HERR Method for an architecture record change.

Architecture record change:
  [Decision area: system boundaries, data model, technology stack, security model, deployment topology,
   integration patterns, public API, module ownership or long-term maintainability.]

Record action:
  [New record, update to an existing record, supersession of a prior record, or deprecation/removal of a record.]

Trigger:
  [What change to the codebase, system or environment makes this architecture record necessary now.]

Existing records:
  [Prior decisions in this area. State whether they remain valid, are contradicted or are superseded by this change.]

Problem statement:
  [The architectural problem being solved.]

Options considered:
  [Alternatives evaluated and reasons for rejection. If only one option was considered, state that and explain why alternatives were not explored.]

Decision:
  [The chosen approach, stated clearly and unambiguously.]

Consequences:
  [Positive and negative consequences. Trade-offs, accepted technical debt and risks.]

Affected systems, modules and teams:
  [Impacted parts of the codebase, integrations, APIs, deployment targets and teams.]

Scope:
  [Architecture record file, superseded record (if any), cross-referenced documents, tests and release notes in scope.]

Non-goals:
  [Design decisions this record does not address.]

Acceptance criteria:
  - Trigger threshold is met (the change affects system shape, integration contracts, security model or long-term ownership).
  - Existing records in this area are searched and referenced.
  - Decision context, problem statement, options, decision and consequences are captured.
  - Affected systems and teams are identified.
  - Cross-references to related records and artifacts are present.
  - If this record supersedes a prior one, the old record has a supersession notice and the new record links to the old one.
  - The record is stored in the expected location and named consistently with the project convention.
  - For high-consequence decisions, the record has been reviewed by relevant stakeholders.
```

## Model or Scoring Change Brief

```text
Use the HERR Method for a model, scoring, ranking or automated-decision change.

Decision capability:
  [Score, rank, recommendation, threshold, tier or automated decision being changed.]

Model identity and version:
  [Current version and new version. State how historical outputs remain reproducible.]

Inputs and provenance:
  [Every input, source, transformation and missing-data rule.]

Calibration basis:
  [Data, backtest, literature or explicit rationale for weights, thresholds and bands.]

Baseline and outcome feedback:
  [Reference baseline; real outcomes captured; comparison and recalibration path.]

Explainability:
  [How each output traces to the inputs that moved it.]

Risk and oversight:
  [Fairness, security, privacy, high-impact decisions and required human review.]

Scope:
  [Implementation, model spec, stored decision records, tests, docs and UI in scope.]

Acceptance criteria:
  - A new model version is explicit and prior decisions remain reproducible.
  - Inputs, provenance, transformations, weights, thresholds and missing-data behaviour are documented.
  - Calibration evidence and limitations are stated.
  - Outputs are explainable from stored inputs.
  - Unit, boundary, calibration and regression tests pass.
  - Real outcomes can be compared with a baseline, or the missing feedback path is recorded as a gap.
  - Implementation, documentation, architecture records and user-facing claims agree.
```

## Documentation or Specification Change Brief

```text
Use the HERR Method for a documentation or specification change.

Authority and audience:
  [Canonical source, generated copies, consumers and intended reader action.]

Claim or contract changed:
  [Exact behaviour, command, schema, workflow or decision being documented.]

Implementation impact:
  [None with evidence, or the related change-type briefs that also apply.]

Acceptance criteria:
  - Claims and examples match observed implementation or an approved future specification.
  - Commands/examples, links, structure and generated copies are verified where tooling exists.
  - Version and migration impact are explicit.
  - No sensitive evidence, stale paths or contradictory source remains.
```
