# HERR Checklists

Version: 3.4.1 · Load on demand · Apply only the section a change triggers

`HERR_CORE.md` §3 says when a change is high-risk. Each section below lists what to check for that
kind of change. Combined changes apply each matching section. A section is a prompt for judgement,
not a form to fill in: record only what you found and what you checked, in the three-line risk note.

## A. Authentication, authorization and tenant isolation

- Deny by default. Test the deny path, a cross-tenant attempt and a privilege escalation, not only
  the allowed path.
- Check scoping everywhere the data travels: API handlers, queries, background jobs, caches, search
  indexes, exports and admin tools.
- Session, token and key lifecycles: issue, expiry, rotation and revocation.
- Admin, impersonation and support access are audited.
- Update the role and permission matrix when it changes.

## B. Personal data, logging and audit

- Collect the minimum. Name the purpose, retention and erasure path for any new personal field.
- No secret or personal value in logs, metrics, traces, error reports, fixtures or screenshots.
- An audit event records actor, subject, action, result, time and correlation ID. A log line alone is
  not an audit control.
- Update the dashboards, alerts and queries that consume a changed event.

## C. Database schema and migrations

- Classify it: additive; destructive or rename; constraint or index; backfill; or a change to query
  semantics.
- Migrations run in order and are tested against realistic data. Data is preserved.
- Name the rollback, or the forward-fix plan when rollback is unsafe.
- Large backfills are batched; know the locking behaviour and the expected runtime.
- Tenant filters, audit columns, soft delete and retention still hold.
- Update models, seeds and fixtures in the same change.

## D. Public APIs and contracts

- Classify it: additive; breaking; behaviour change with the same schema; error-model change; or an
  auth or rate-limit change.
- Find every consumer: generated clients, front ends, other services and external integrations.
  When a consumer cannot be inspected, say so in the risk note.
- Update the contract (OpenAPI or equivalent), examples and contract tests together.
- Breaking changes carry a deprecation path or a version.
- **API and schema together:** the system must work at every intermediate deployment state, with
  old and new consumers side by side.

## E. Dependencies and supply chain

- Justify it: does an existing dependency already do this?
- Check the licence against the project's obligations; flag copyleft or unclear terms.
- Check known vulnerabilities for the exact version and whether they are reachable.
- Commit the lockfile with the change; introduce no floating versions by accident.
- Confirm the registry and the package name, to rule out typosquatting and dependency confusion.
- Run the full test suite after the change.

## F. Release, deployment, configuration and infrastructure

- Local first: build and verify in the local development environment; starting it is not a deploy.
  A port to a server must change configuration only: write down any other difference between the
  two, and rehearse the port before operation depends on it.
- Deployment order: services, migrations and feature flags must be safe at every step.
- Rollback: safe, partly safe or unsafe. If unsafe, write the forward-fix plan.
- Configuration: document new or removed variables, keep environments aligned and rotate any
  secret involved.
- Feature flags: default state, owner and removal plan.
- Name the smoke check for the critical workflows, and confirm that monitoring covers the changed
  path.

## G. Scores, rankings and automated decisions

- The model has a version. Historical outputs stay reproducible from stored inputs and that version.
- Inputs, weights and thresholds are documented and justified, not arbitrary constants.
- Missing data is handled explicitly and visibly.
- Each output can be explained down to the inputs that moved it.
- There is a path to compare decisions with real outcomes. If none exists yet, record that gap
  rather than claiming the model improves.

## H. Integrations, background jobs and prompts

- The state lives outside git: export or record it as `HERR_PROJECT.md` says.
- A call may arrive twice, late or never: check retries and duplicates.
- Test against the provider's sandbox, never a live account.
- A prompt change is a behaviour change: compare outputs on saved cases before and after.

## Other change types (use when helpful; not high-risk on their own)

- **UI:** loading, empty, error and permission-restricted states; mobile and desktop layout; keyboard
  navigation, labels and contrast.
- **State machine:** allowed states and transitions, guards, side effects, idempotency on retry and
  concurrent transitions.
- **Architecture decision:** search existing decision records first; record the context, options,
  decision and consequences; mark a superseded record as superseded.
- **Documentation:** commands, links and examples still work; the document matches the code.

## R. Review lens

Use this for a high-risk change or when the owner asks for an assessment. Mark each relevant item
**ok**, **concern** or **fail**, with one line of evidence. Never assign a mark without evidence. There
is no composite. Scores per dimension are a separate round: `HERR_SCORECARD.md`.

| Lens | Question |
|---|---|
| Correctness | Does it do what was asked, including the edge cases? |
| Security | Are trust boundaries, secrets and permissions protected? |
| Privacy | Is personal data minimized, protected and retained only as needed? |
| Robustness | Does it handle invalid input, failures and retries? |
| Testability | Is the new behaviour covered by a check that can fail? |
| Simplicity | Is it no more complex than needed, following existing patterns? |
| Operability | Can a failure be noticed and diagnosed in production? |
| Performance | Does it add a slow query, an N+1 pattern or a hot-path cost? |
| Documentation | Do contracts and documents match the code? |
