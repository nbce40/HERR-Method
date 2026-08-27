# HERR Engineering Controls

Version: 2.3.2
Status: Standing project instruction

## Purpose

The HERR Method is the AI operating loop. Engineering controls are the system around the work that decides whether the change is safe to accept, merge, release and operate.

Core rule:

```text
AI may accelerate software development, but it must not replace engineering controls.
```

AI-assisted changes should pass through the same discipline as human-written changes:

- Version control.
- Automated tests.
- Continuous integration.
- Code review.
- Architecture records.
- Security review.
- Privacy review.
- Release discipline.
- Observability.
- Operational rollback.

## Relationship to HERR

```text
Engineering controls
  -> define boundaries, evidence and acceptance
     -> HERR Method
        -> evaluates, remedies, verifies and reflects
           -> engineering controls
              -> review, integrate, release and monitor
```

The HERR Method can say a remedy is complete. Engineering controls decide whether the change is acceptable for merge, release and operation.

## Control 1: Version Control

Objectives:

- Preserve change history.
- Enable comparison and review.
- Support branching, merging and revert.
- Connect requirements to implementation.

Required practices:

- Keep source code, migrations, tests and documentation in version control.
- Make AI-assisted changes on a branch or isolated change set when practical.
- Keep commits focused.
- Avoid mixing unrelated edits.
- Never commit secrets.
- Commit generated artifacts only when the project expects them.

AI-specific rules:

- Check the working tree when appropriate.
- Avoid overwriting user changes.
- Avoid unrelated formatting churn.
- Report changed files.
- Never use destructive version-control commands unless explicitly requested and approved.

Quality gate:

- Do not proceed if the diff contains unrelated changes, unresolved conflicts, accidental generated files or secrets.

## Control 2: Automated Tests

Objectives:

- Prove changed behaviour works.
- Reduce regression risk.
- Cover critical edge cases.
- Protect security and permission boundaries.

Useful test types:

| Test type | Purpose |
|---|---|
| Unit tests | Verify small functions and isolated rules. |
| Integration tests | Verify modules working together. |
| End-to-end tests | Verify user workflows through the full stack. |
| Contract tests | Verify API schemas and compatibility. |
| Regression tests | Lock in fixes for known bugs. |
| Security tests | Verify authorization, isolation and abuse cases. |
| Migration tests | Verify database changes apply correctly. |
| Performance tests | Verify latency, throughput or scale assumptions. |

Required practices:

- Every behaviour change should have a test where practical.
- Bug fixes should include a regression test where practical.
- Critical paths require stronger coverage than low-risk code.
- Tests should be deterministic.
- Tests should fail for the defect they are meant to catch.

AI-specific rules:

- Prefer existing test patterns.
- Add focused tests.
- Run relevant tests when possible.
- Never claim tests passed unless they were run.
- Do not weaken or delete tests to make a change pass.

Quality gate:

- Do not proceed if relevant tests fail, a critical change has no verification plan, or security-sensitive paths lack adversarial testing.

## Control 3: Continuous Integration

Objectives:

- Verify build success in a clean environment.
- Run tests, type checks, linting and security checks.
- Catch local-environment assumptions.

Required practices:

- Main branches should be protected by CI.
- CI should run on every pull request or merge request.
- CI should fail on test, build or critical security failures.
- CI configuration should be versioned.
- Flaky tests should be fixed or isolated.

AI-specific rules:

- Prefer commands that mirror CI.
- Report local checks separately from CI checks.
- Do not assume CI will pass because local checks passed.
- Treat new CI failures as in scope unless proven unrelated.

Quality gate:

- Do not merge if required CI jobs fail or CI is skipped without explicit approval.

## Control 4: Code Review

Objectives:

- Confirm the change solves the right problem.
- Check design fit.
- Check edge cases.
- Check tests.
- Check security and privacy impact.
- Improve maintainability.

Required practices:

- Non-trivial changes should be reviewed before merge.
- High-risk changes require deeper review.
- Review comments should be specific and actionable.
- The author or AI operator should respond to review comments.

AI-specific rules:

- Make review easier by reporting goal, files changed, design choices, verification, assumptions, known limitations and reviewer focus.
- Do not hide uncertainty.

Quality gate:

- Do not merge if high-risk review comments remain unresolved or if the change has no clear relation to the goal.

## Control 5: Architecture Records

Use an architecture decision record when a change affects:

- System boundaries.
- Data model.
- Technology stack.
- Security model.
- Deployment topology.
- Integration patterns.
- Public API.
- Module ownership.
- Long-term maintainability.

AI-specific rules:

- Check existing architecture records before proposing architectural changes.
- Avoid creating new architecture by accident during feature work.
- Record new architectural decisions when appropriate.
- Update or supersede stale records when a decision changes.

Quality gate:

- A major design change should not merge if the rationale is not recorded or existing records are contradicted without explanation.

## Control 6: Security Review

Security review is required for changes involving:

- Authentication.
- Authorization.
- Roles and permissions.
- Tenant isolation.
- Cryptography.
- Secrets.
- File upload or download.
- External APIs.
- Payment or financial data.
- Personal data.
- Administrative functions.
- Audit logging.
- Dependency updates with security implications.

AI-specific rules:

- Treat security-sensitive changes as high risk.
- Add adversarial tests where practical.
- Never invent security guarantees.
- Never log secrets or sensitive data.
- Never hard-code credentials.
- Use established project security patterns.
- Report residual security risk.

Quality gate:

- Do not merge a security-sensitive change if authorization, tenant isolation, sensitive data handling or secret handling is unclear or untested.

## Control 7: Privacy and Data Protection

Privacy review is required for changes involving:

- Personal data.
- Health data.
- User identity data.
- Audit logs.
- Data export.
- Data deletion.
- Analytics or benchmarking.
- AI processing of user or customer data.

AI-specific rules:

- Avoid introducing unnecessary personal data.
- Avoid using production personal data in tests.
- Identify privacy implications in proposed remedies.
- Report unclear retention or erasure behaviour.

Quality gate:

- Do not merge a privacy-sensitive change if data purpose, access control, retention or deletion behaviour is unclear.

### Security and Privacy Drift Addendum

For authentication, authorization and tenant-isolation changes, review must include:

- Role and permission matrix, policy definitions and deny-by-default behaviour.
- Allow paths, deny paths, cross-tenant access attempts and privilege-escalation cases.
- Tenant/workspace/org scoping in APIs, database queries, background jobs, caches, search indexes, queues, exports and admin tooling.
- Administrative, impersonation, support-access and break-glass workflows.
- Authorization, isolation, adversarial and regression tests.

For sensitive-data, logging and audit changes, review must include:

- Data classification, minimization, masking, encryption, retention, erasure and export controls.
- Logs, metrics, traces, analytics, screenshots and error reports checked for secret or sensitive-data leakage.
- Audit event actor, subject, action, timestamp, correlation ID, before/after values and tamper-resistance expectations.
- Privacy notices, consent/legal basis and data-subject rights where relevant.
- Test data, fixtures, screenshots and recordings checked for real sensitive data.

Quality gate:

- Do not merge or release a security/privacy-sensitive change if deny paths, tenant boundaries, sensitive-data exposure, audit evidence or required adversarial tests are unclear or unverified.

## Control 8: Release Discipline

Release discipline should ensure:

- Reviewed and verified changes are released.
- Release scope is understood.
- Rollback or forward-fix options exist.
- Users and operators know what changed.
- Migrations are safe.
- Monitoring is ready.

Required practices:

- Maintain a clear release process.
- Record release notes.
- Separate deploy from release when feature flags make that useful.
- Plan rollback for risky changes.
- Smoke test after deployment.
- Monitor critical workflows after release.

AI-specific rules:

- Identify release implications.
- Note migration or configuration steps.
- Avoid claiming deployment success without deployment evidence.
- Report feature flags or rollout controls needed.

Quality gate:

- Do not release if migration risk is unmanaged, rollback is unplanned for a risky change, configuration is missing or monitoring is absent.

## Control 9: Documentation and Contract Alignment

Documentation must stay aligned with:

- Requirements.
- Architecture.
- API contracts.
- Data model.
- User workflows.
- Operational procedures.
- Security assumptions.
- Release notes.

AI-specific rules:

- Check whether docs need updates after code changes.
- Avoid documenting behaviour that was not implemented.
- Avoid changing docs to hide implementation drift.
- Mark unresolved assumptions clearly.

Quality gate:

- Do not merge if documentation contradicts implementation, public API docs are stale or required configuration is undocumented.

### API and Database Drift Addendum

For API changes, documentation and contract alignment must include:

- Public route and handler behaviour.
- Request and response schemas.
- Status codes, headers, pagination, sorting and filtering.
- Error codes and retry semantics.
- OpenAPI or equivalent contract documentation.
- Generated clients, SDKs, mocks and typed consumers.
- Compatibility, versioning, deprecation and migration guidance.

For database changes, documentation and operational alignment must include:

- Migration ordering and deployment ordering.
- Rollback or forward-fix strategy.
- Backfill plan, batching, locking and expected runtime when data movement is needed.
- Data model, ORM/query layer and API resource mapping.
- Index, constraint, uniqueness and foreign-key effects.
- Tenant isolation, audit, soft delete, retention and erasure behaviour.
- Release notes, monitoring and runbook updates for risky migrations.

Quality gate:

- Do not merge or release an API/database change if the API contract, database migration, generated clients, tests, documentation and release plan disagree.

## Control 10: Dependency Management

Dependency controls ensure:

- Dependencies are necessary.
- Versions are tracked.
- Licenses are acceptable.
- Known vulnerabilities are addressed.
- Updates are tested.
- Builds are reproducible.

AI-specific rules:

- Do not invent package names.
- Do not add dependencies without checking project conventions.
- Do not bypass package management.
- Explain why a new dependency is needed.
- Report network or installation failures honestly.

Quality gate:

- Do not merge if a dependency is unnecessary, lockfiles are inconsistent, security or license status is unacceptable, or tests were not run after the change.

## Control 11: Observability and Operations

Important software changes should be diagnosable after release.

Consider:

- Structured logs.
- Error tracking.
- Metrics.
- Health checks.
- Audit events.
- Admin visibility.
- Runbook updates.

AI-specific rules:

- Identify when observability is needed.
- Avoid excessive or sensitive logging.
- Include useful diagnostic context.
- Report missing operational visibility.

Quality gate:

- Do not release a critical change if failures would be silent or operators cannot diagnose issues.

## Control 12: Change Size and Scope Control

AI can produce large changes quickly, so scope control is mandatory.

Required practices:

- Prefer small pull requests.
- Separate refactoring from feature work where possible.
- Separate dependency updates from behaviour changes where possible.
- Keep formatting-only changes isolated.
- Avoid drive-by cleanup.

AI-specific rules:

- Avoid broad rewrites unless explicitly requested.
- Explain why each changed file was touched.
- Ask before materially expanding scope.
- Preserve local style.

Quality gate:

- Split a change if reviewers cannot understand it in one pass or it mixes unrelated concerns.

## Control Matrix

| Change type | Required controls |
|---|---|
| Small bug fix | Version control, focused test, review, CI. |
| New feature | Version control, tests, CI, review, documentation, release notes. |
| Database change | Migration test, rollback plan, schema review, data protection review where relevant. |
| API change | Contract update, client impact review, tests, documentation. |
| Coupled API/database change | API contract update, migration safety review, generated-client check, consumer impact review, deployment-ordering plan, tests and release notes. |
| Authentication or authorization | Security review, adversarial tests, code review, CI. |
| Tenant isolation or permission change | Role/permission matrix review, cross-tenant deny tests, query-scope review, audit review and security review. |
| Sensitive data, logging or audit change | Privacy review, data-classification check, log/redaction check, audit-event review, retention/erasure review and adversarial tests where relevant. |
| User-facing UI change | UI testing, accessibility check, review, documentation if workflow changes. |
| Architecture change | Architecture record, review, tests or proof-of-concept, release planning. |
| Dependency change | Dependency review, lockfile check, CI, security scan where applicable. |
| Model, scoring or ranking change | Model versioning, input provenance, calibration review, reproducibility, boundary tests, outcome-feedback plan and claim alignment. |
| Production release | CI, release notes, deployment plan, smoke test, monitoring, rollback plan. |

## Change-type control coverage

`14_HERR_CHANGE_TYPE_REGISTRY.json` is authoritative for the registry. Every type maps to controls;
combined changes apply the union.

| Change type ID | Minimum control families |
|---|---|
| CHG-STATE | tests, review, documentation, observability |
| CHG-DB | migration/data-preservation tests, review, release, privacy as triggered |
| CHG-API | contracts, consumer review, tests, documentation, release |
| CHG-API-DB | union of CHG-API and CHG-DB with deployment-order compatibility |
| CHG-UI | UI/runtime tests, accessibility, review, documentation |
| CHG-SEC | security review, adversarial/deny tests, CI, incident readiness |
| CHG-PRIV | data classification, minimization, privacy review, retention/erasure |
| CHG-LOG | event-contract review, redaction, retention/access, observability tests |
| CHG-REL | CI, release plan, smoke checks, monitoring, rollback/forward-fix |
| CHG-DEP | provenance, license/CVE review, lockfile, reproducible build and tests |
| CHG-ARCH | architecture record, stakeholder review, consequence verification |
| CHG-MODEL | versioning, calibration, reproducibility, outcome feedback and governance |
| CHG-DOC | source-of-truth review, link/example/structure verification and drift check |

## AI-Assisted Change Acceptance Checklist

Before accepting an AI-assisted change, check:

- The goal is clear.
- The diff is scoped to the goal.
- The AI inspected real project files.
- Assumptions are stated.
- Tests or checks were run.
- Test failures are explained.
- Security impact was considered.
- Privacy impact was considered.
- Documentation impact was considered.
- Release impact was considered.
- The change can be reviewed.
- The change can be reverted or repaired.
