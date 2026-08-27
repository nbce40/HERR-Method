# HERR Change Report Template

Version: 2.3.3

Use this template at the end of an AI-assisted development cycle, or adapt it as a pull request description.

## Final Report

```text
Outcome:
  [What was accomplished.]

HERR identity and disposition:
  Run/cycle: [RUN-ID / EVAL-ID or not a cycle]
  Term/gap: [TERM-ID / GAP-ID]
  Outcome: [improved / baseline-established / gap-closed / no-change / worsened / unmeasurable / blocked]
  Change disposition: [accepted / reverted / retained-with-justification / pending-owner]
  Disposition reason: [evidence-backed reason]

Objective term movement:
  [Before → after, delta, unit, minimum meaningful change and uncertainty.]

Goal:
  [Original goal.]

Scope:
  [What was in scope.]

Changes:
  [Files or components changed and why.]

Heuristic evaluation:
  [Relevant heuristics, before/after scores and evidence.]

Engineering controls applied:
  [Version control, tests, CI-equivalent checks, review needs, architecture record, security review, release checks.]

Verification:
  [Commands/checks run and results.]

Security/privacy impact:
  [None, or describe.]

Documentation/release impact:
  [None, or describe.]

Residual risks:
  [Known limitations, skipped verification or unresolved assumptions.]

AI participation:
  [When required by project policy, contract or applicable regulation: AI system used, scope of
  involvement and human review performed. Otherwise write "Not required for this change".]

Playbook lessons:
  [Reusable rules learned or proposed.]

Reviewer focus:
  [Where a human reviewer should pay attention.]
```

## Compact Final Report

Use this for small tasks:

```text
Done:
  [What changed.]

Verification:
  [What was run and result.]

Residual risk:
  [None, or describe.]
```

## Pull Request Description

```markdown
## Summary

- [What changed]
- [Why it changed]

## HERR Evaluation

| Heuristic | Before | After | Evidence |
|---|---:|---:|---|
| Correctness | [score] | [score] | [evidence] |
| Testability | [score] | [score] | [evidence] |
| Documentation alignment | [score] | [score] | [evidence] |

## Verification

- [ ] Tests run: `[command]`
- [ ] Type/lint/build checks run: `[command]`
- [ ] Runtime/manual checks completed
- [ ] Residual risk documented

## Engineering Controls

- [ ] Diff is scoped to the goal
- [ ] Relevant tests were added or run
- [ ] CI-equivalent checks were run locally where practical
- [ ] Documentation/contracts were updated or confirmed unaffected
- [ ] Security/privacy impact was considered
- [ ] Release impact was considered
- [ ] Reviewer focus is stated

## Security and Privacy

[Describe impact or write "No security/privacy impact identified."]

## Release Notes

[Describe migration, configuration, feature flag, rollout, monitoring or rollback considerations.]

## Reviewer Focus

- [Area 1]
- [Area 2]
```

## Review Checklist

Before accepting an AI-assisted change, check:

- The goal is clear.
- The diff is scoped to the goal.
- The AI inspected real project files.
- Assumptions are stated.
- Relevant tests or checks were run.
- Test failures are explained.
- Security impact was considered.
- Privacy impact was considered.
- Documentation impact was considered.
- Release impact was considered.
- The change can be reviewed.
- The change can be reverted or repaired.
- AI participation disclosure requirements were checked against project policy, contract and
  applicable regulation.
