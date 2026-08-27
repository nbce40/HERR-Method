# HERR Eval Cycle — TEMPLATE

HERR bundle version: 2.3.3
Run ID: [RUN-ID]
Cycle ID: [EVAL-NNNN]
Status: registered / improved / baseline-established / gap-closed / no-change / worsened / unmeasurable / blocked / abandoned
Actor: [actor]
Lease until: [ISO-8601 timestamp]
Started: [ISO-8601 timestamp]
Closed: [ISO-8601 timestamp or open]

## Evaluate — immutable registration facts

Target term: [TERM-ID] — [name]

Gap: [GAP-ID] — [specific gap; Critical/High/Medium/Low]

Baseline/current observation: [value, unit, date, source and uncertainty]

Evidence classification/redaction: [class and treatment]

Lever: [one concrete change]

Prediction: [direction and rough magnitude]

Minimum meaningful change: [threshold]

Falsifier: [measurement and result that would show the prediction wrong]

Applicable gates: [GATE-IDs]

Applicable tripwires: [TRIP-IDs]

Declared tripwire cost: [none, or each TRIP-ID with its reason and compensating GAP-ID]

Pre-cycle checkpoint: [revision, patch or isolated change-set reference]

## Remedy

Change: [file/component and reason]

Scope deviations: [none, or authorization]

## Verification and measurement

| ID/check | Result | Sanitized decisive evidence |
|---|---|---|
| GATE-[ID] | passed / failed / not-run | [source/output excerpt] |
| Registered falsifier | [result] | [source] |
| TRIP-[ID] | improved / unchanged / worsened / unmeasurable | [source] |

Non-vacuity proof: [failure-before/success-after, alternative proof or infeasibility reason]

## Term deltas

| Term ID | Before | After | Delta | Unit | Meaningful? | Uncertainty |
|---|---|---|---|---|---|---|
| [TERM-ID] | [value] | [value] | [delta] | [unit] | yes / no | [method/error] |

## Reflect and dispose

Outcome: improved / baseline-established / gap-closed / no-change / worsened / unmeasurable / blocked

Prediction held: yes / no / confounded / not-applicable — [evidence]

Judged against the target term's prediction only, per `00_HERR_IMPROVING_LOOP.md` §6.10.

Secondary falsifier clauses fired: [none, or each clause with its shortfall and GAP-ID]

Change disposition: accepted / reverted / retained-with-justification / pending-owner

Disposition reason and restoration evidence: [reason; for revert include post-restore verification]

| Heuristic ID | Before | After | Dated evidence |
|---|---:|---:|---|
| H-[ID] | [score/unscored] | [score/unscored] | [source] |

Reusable executable lesson: [rule plus enforcement, or none]

Residual risk/owner decision: [none, or owner and decide-by]

Change-set reference: [commit/PR/diff/isolated uncommitted set/none]
