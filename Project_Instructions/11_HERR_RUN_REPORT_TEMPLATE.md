# HERR Eval Run Report — TEMPLATE

HERR bundle version: 2.3.2
Run ID: [RUN-ID]
Actor: [actor]
Requested cycle budget: [N]
Effective resource limits: [cycle/time/diff/cost]
Elapsed/resource use: [values]
Cycles registered/completed/abandoned: [N]/[N]/[N]
Stop condition: goal-met / scope-complete / exhaustion / all-levers-parked / gate-wall / owner-gate / degradation / resource-budget / budget-exhausted / adoption-error / abandoned

## Outcome summary

| Outcome | Count |
|---|---:|
| improved | [N] |
| baseline-established | [N] |
| gap-closed | [N] |
| no-change | [N] |
| worsened | [N] |
| unmeasurable | [N] |
| blocked | [N] |
| abandoned | [N] |

| Cycle | Target term | Gap | Lever | Outcome | Disposition | Evidence |
|---|---|---|---|---|---|---|
| [EVAL-NNNN] | [TERM-ID] | [GAP-ID] | [lever] | [outcome] | [disposition] | [path] |

## Objective term movement

| Term ID | Before | After | Delta | Unit | Meaningful? | Target state | Evidence |
|---|---|---|---|---|---|---|---|
| [TERM-ID] | [value] | [value] | [delta] | [unit] | yes / no | met / not-met / unmeasured | [source] |

Baseline-only and gap-closed cycles are reported separately and excluded from exhaustion accounting.

## Scorecard movement

Composite/coverage before → after: [value/set] → [value/set]

| Heuristic ID | Before | After | Delta | Evidence |
|---|---:|---:|---:|---|
| H-[ID] | [score] | [score] | [delta] | [source] |

Applicability decision and comparability: [APP-ID; unchanged or governed change]

## Gates, tripwires and dispositions

- Passed/failed/not-run gates: [IDs and evidence]
- Tripwires: [IDs and result]
- Reverted changes and restoration proof: [list]
- Retained without target improvement: [justification]
- Pending-owner isolated changes: [owner/decide-by]
- Residual risk: [result]

## Decisions and learning

- Newly parked/reopened levers: [evidence]
- Pending owner decisions: [owner and decide-by]
- Executable playbook lessons: [rule and enforcement, or none]
- Data handling/retention exceptions: [none or decision]

## Next action

[Next evidence-backed target and reason, or explicit reason no next cycle is justified.]
