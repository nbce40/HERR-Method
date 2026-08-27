# HERR Project Playbook — starter template

HERR bundle version: 2.3.4
Status: Copy to `HERR_PLAYBOOK.md`; then maintain as project-specific living state

## Purpose

This playbook stores reusable rules learned in the adopting project. It is not a task log, a copy
of the engineering controls or a library of anecdotes from other projects.

Add a rule only when it will change future behaviour. Prefer a short enforceable rule over a long
story. When a lesson is already fully covered by `01`–`04`, link to that control instead of
duplicating it.

## Update rule

A cycle may add or revise a playbook rule when all are true:

1. Current project evidence exposed a recurring failure, hidden coupling or important convention.
2. The lesson applies beyond the current change.
3. The rule has a clear trigger.
4. A check can enforce it, or the entry explains why enforcement cannot be automated.
5. The source cycle is named.

There is no lesson quota. “No playbook update” is the correct result when nothing reusable was
learned. Archive obsolete or superseded detail so this file remains readable.

## Rule template

```text
Rule ID and name:
  [PROJECT-RULE-NNN — short name]

Instruction:
  [What future work must do.]

Applies when:
  [Observable trigger.]

Reason:
  [Failure this prevents.]

Required checks:
  [Executable check, review step or reason no automated check is possible.]

Source:
  [Cycle ID, issue, PR or dated incident.]

Status:
  active / superseded by [rule] / retired with [reason]
```

## Starter rules

These rules are intentionally few and project-neutral. The adopting project should extend them
from its own evidence.

### START-001 — Repository evidence outranks the brief

Instruction:
  Inspect relevant files before relying on claims about paths, APIs, dependencies, tests or current
  behaviour. Treat a task brief and prior handoff as hypotheses until reconciled with the repository.

Applies when:
  Any task makes a concrete claim about the existing project.

Reason:
  Both model memory and written handoffs can be stale.

Required checks:
  Cite inspected files or command output for implementation claims and report material discrepancies.

Source:
  HERR core anti-hallucination rule.

Status:
  active

### START-002 — Verify the intended outcome, not only a proxy

Instruction:
  Verification must exercise the behaviour or property named by the acceptance criterion. A green
  build, an HTTP status or a file's existence is insufficient when the intended outcome is a user
  workflow, rendered layout, authorization boundary or measured performance change.

Applies when:
  A convenient technical check is weaker than the claimed result.

Reason:
  Proxy checks can pass while the observable outcome remains broken.

Required checks:
  Name the claim, the direct check and any remaining boundary that could not be exercised. Show new
  automated guards can fail where safe and practical.

Source:
  HERR verification and registration rules.

Status:
  active

### START-003 — Drift is an in-scope defect

Instruction:
  When behaviour changes, inspect all affected contracts and consumers—code, tests, schema, API,
  UI, configuration, documentation, monitoring and release artifacts—and align or explicitly mark
  each as unaffected.

Applies when:
  A change crosses or alters an artifact boundary.

Reason:
  Updating only the obvious artifact produces internally contradictory systems.

Required checks:
  Use the applicable drift checklist in `Project_Instructions/04_HERR_SCORECARD_AND_QUALITY_GATES.md`.

Source:
  HERR core anti-drift rule.

Status:
  active

### START-004 — Protect unrelated and concurrent work

Instruction:
  Inspect repository state before editing, preserve changes not created by the current task and keep
  the cycle's change set isolated. Never use broad staging or destructive version-control commands
  to make the working tree look clean.

Applies when:
  Work occurs in a shared or already-dirty repository.

Reason:
  Another user's or agent's in-flight work is project data, not noise.

Required checks:
  Inspect status before and after; report overlapping paths; stage or commit only explicitly
  authorized paths.

Source:
  HERR version-control control.

Status:
  active

## Project-specific rules

[Add rules here using the template. Remove this placeholder after the first justified addition.]
