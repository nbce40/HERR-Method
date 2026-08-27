# HERR Improving Loop — multi-cycle protocol

Version: 2.3.3 · Standing project instruction · Ledger schema: 2

This is the reusable runner for requests such as `run eval 30 cycles`. It adds batching, atomic
claims, measurement and retained evidence around the core loop:

```text
Heuristic Evaluation → Remedy → Reflection
```

`01`–`06`, `15`, the adopting project's engineering controls and `HERR_GOAL.md` remain binding.
The live `HERR_IMPROVING_LOOP.md` supplies project terms, thresholds, gates, tripwires, limits and
paths. This static protocol contains no project objective or duplicated gate configuration.

## 1. Invocation and run semantics

`run eval N cycles`, `run N evaluation cycles`, `run N improving cycles` and `run N HERR cycles`
invoke this protocol. `show scorecard` adds scorecard mode after the run. The number is a maximum,
not an activity quota.

Trigger boundary: an explicit machine-learning evaluation, training-eval, benchmark or native
test-run context keeps its ordinary meaning. If both that meaning and HERR are materially plausible,
ask one concise question before starting a run.

Before cycle work:

1. Read `HERR_GOAL.md`, `HERR_IMPROVING_LOOP.md` and `LIVING_SCORECARD.md` in full.
2. Read the current run and open-cycle state from `HERR_Cycles/cycle-ledger.jsonl`; read earlier
   outcomes only as needed for parking and recurrence.
3. Read applicable `HERR_PLAYBOOK.md` rules and `15_HERR_DATA_HANDLING.md`.
4. Inspect repository status and preserve unrelated or concurrent work.
5. Run `python Project_Instructions/verify_herr_adoption.py`. Missing IDs, commands, limits,
   paths, locked applicability or placeholders are an `adoption-error`; do not invent values.
6. Evaluate every goal clause. If all hold, required gates have current evidence and no Critical or
   High gap is open, close a zero-cycle run as `goal-met`.

Otherwise start the run atomically:

```text
python Project_Instructions/herr.py start-run --actor <actor> --budget N
```

The returned `RUN-*` ID is authoritative. A second run cannot start while another is open.

## 2. Objective terms and stable identity

Every objective term has an immutable `TERM-*` ID and a live row containing meaning, unit,
baseline, current value, target, direction, minimum meaningful change, measurement uncertainty,
source and observation date. Descriptions and measurements may be revised with evidence; IDs may
not be reused for a different concept.

Gaps, gates and tripwires similarly use immutable `GAP-*`, `GATE-*` and `TRIP-*` IDs. Ledger events
refer to IDs, not mutable display names. When an item is replaced, retire the ID and create a new
one with an explicit relation.

A term without a valid measurement is an aspiration. Its first permissible lever is measurement.
Creating measurement does not prove improvement: close that cycle as `baseline-established` when
it establishes a valid baseline. `D`/disclosure-calibration is a useful term only when the adopter
gives it a `TERM-*` ID and an actual measurement; templates `07` and `09` therefore offer it as a
labelled example rather than a registered row. Never carry an example term into live state.

## 3. Applicability and scoring

The heuristic applicability set and denominator are locked in `HERR_IMPROVING_LOOP.md` and
`LIVING_SCORECARD.md`. Changing applicability requires an `APP-*` decision record with date,
owner, reason, old/new set and trend comparability. An agent may propose this change; only the
configured owner or governance rule may approve it. Never improve a composite by removing a weak
heuristic.

Scores are evidence-backed ordinal diagnostics:

- missing evidence is `unscored`, never zero;
- use the project's written anchors and normally five-point increments;
- re-score only affected heuristics;
- report composite with coverage and included set;
- the composite never overrides a term target, individual threshold, Critical/High gap, required
  gate, security/privacy control or tripwire.

## 4. Lever selection

Select exactly one primary term and one concrete lever per cycle.

1. Critical/High gaps outrank backlog items.
2. An overdue human decision is surfaced before discretionary work.
3. Establish measurement before changing an unmeasured term.
4. Park a lever after three `no-change` or `unmeasurable` outcomes attributable to that lever.
   `baseline-established` and `gap-closed` do not count toward exhaustion or parking: the first
   measures a term for the first time, the second closes a diagnosed gap. Counting either would
   stop a run that is working.
5. Reopening a parked lever requires new evidence recorded at registration.
6. Repeating an inspection is not a new lever. There is no quota for gaps, edits or lessons.

## 5. Atomic cycle claim and recovery

Cycle IDs are globally monotonic `EVAL-0001`, `EVAL-0002`, … and are allocated only by
`Project_Instructions/herr.py` while holding an exclusive ledger lock. Never derive or append an ID
manually when the helper is available.

Before the first remedy edit, create a reviewable checkpoint reference within the **Checkpoint
authorization** recorded in the live loop instance §8, and run:

```text
python Project_Instructions/herr.py claim-cycle \
  --run-id <RUN-ID> --actor <actor> --target-id <TERM-ID> --gap-id <GAP-ID> \
  --severity <level> --lever <change> --direction <increase|decrease|hold> \
  --magnitude <expected movement> --measure <measurement> --wrong-when <falsifier> \
  --minimum-meaningful-change <threshold> --uncertainty <error/confidence> \
  --gates <GATE-IDs> --tripwires <TRIP-IDs> --checkpoint <revision/diff reference> \
  [--accept-tripwire-cost <TRIP-ID> <GAP-ID> <reason>]
```

The command claims the ID, appends the schema-2 `registered` event and creates the cycle evidence
file under one recoverable transaction. If interrupted, run:

```text
python Project_Instructions/herr.py recover
```

An open registration has an actor and lease. Resume it with the same cycle ID, or append
`cycle-abandoned` with reason and change disposition. Do not register another cycle while one is
open. A stale lock may be cleared only through `recover --clear-stale-lock` after the helper proves
its age and owner process state.

## 6. Per-cycle contract

### Evaluate — before remedy

1. Inspect current evidence for the target term.
2. Diagnose one gap with stable ID, severity, impact and desired state.
3. Record baseline/current value, uncertainty, minimum meaningful change, falsifier, registered
   gates/tripwires, pre-cycle checkpoint and evidence classification. Write the falsifier so the
   clause testing the target term is identifiable; §6.10 judges the prediction against that clause
   alone, and secondary clauses are reported rather than disqualifying.
4. Atomically claim the cycle as in §5. Registration is immutable; corrections are appended events.

4a. **Declared tripwire cost.** Some levers cannot succeed without degrading an invariant the cycle
    also registers: a release that necessarily strands a downstream artefact, a migration that
    necessarily slows a query until an index lands. Where that is known in advance, name the
    tripwire in the registration as an accepted cost, with a reason and a `GAP-*` carrying the
    remaining work. A worsened tripwire declared this way does not disqualify a positive outcome; a
    worsened tripwire that was not declared still does, and is the case tripwires exist for.

    The declaration must precede the first remedy edit, when the cycle's success is still unknown.
    That is the whole safeguard: a cost admitted before the result is a plan, and the same words
    after the result would be an excuse. It also cannot cover every registered tripwire — at least
    one must stay a live guard — and it never applies to a gate. If a lever would degrade every
    invariant the cycle can name, that is a `blocked` cycle needing an owner decision, not a cost.

### Remedy and verify

5. Apply the smallest sufficient change.
6. Run every registered gate from the live loop instance. Record `passed`, `failed` or `not-run`
   with decisive evidence; an unrun gate never passes.
7. Where safe, prove a new guard is non-vacuous by observing failure on the target defect and
   success after restoration. Otherwise record the reason and alternative proof.
8. Measure the registered falsifier, target delta, uncertainty and every tripwire. Passing tests is
   not proof that the objective term moved.
9. Apply `15_HERR_DATA_HANDLING.md`: store sanitized decisive evidence or an access-controlled
   reference, not secrets, raw personal data, full logs or prompt transcripts.

### Reflect and dispose of the change

10. Classify from measured evidence:
    - `improved`: target movement exceeds the registered meaningful-change threshold in the
      predicted direction after uncertainty, gates pass and no tripwire worsens **that the
      registration did not declare as an accepted cost** (§6.4a);
    - `baseline-established`: a previously unmeasured term now has a valid measurement and
      baseline, without claiming improvement;
    - `gap-closed`: the registered `GAP-*` is closed with evidence by a lever that has no numeric
      target, and the target term did not move meaningfully. Requires the change to be retained and
      the gap to be recorded closed with dated evidence in `LIVING_SCORECARD.md` in the same cycle.
      A meaningful target movement is `improved`, not `gap-closed`; a gap that did not close is
      `no-change`. The tooling can check the first condition and not the second, so claiming
      `gap-closed` without closure evidence is a reporting failure, not a validation error;
    - `no-change`: valid measurement finds no meaningful movement;
    - `worsened`: the target degrades meaningfully, or a tripwire degrades that the registration
      did not declare as an accepted cost. A declared cost never justifies `worsened` on its own —
      it was the plan, not the damage;
    - `unmeasurable`: the registered measurement cannot produce a valid result;
    - `blocked`: a gate, hard stop or required human decision prevents completion.
    `predictionHeld` is judged against the **target term's** prediction, never against the
    registered falsifier as a whole. Every other rule in this step is scoped to the target term —
    `termDeltas` carries exactly one delta for it, and `improved` requires that delta to be
    meaningful — and `predictionHeld` is scoped the same way. A falsifier clause covering a
    secondary term is informative and never disqualifies the outcome on its own.

    That reading stays honest only while the shortfall stays visible. A fired secondary clause is
    recorded in the outcome `measurement`, on the cycle record's **Secondary falsifier clauses
    fired** line and as a `GAP-*` when it leaves work undone. Leaving it out is a reporting
    failure, and the cycle record cannot be closed while that line is unfilled. Register the
    falsifier so the clause testing the target term is identifiable, and keep secondary clauses out
    of the minimum-meaningful-change boundary.

11. Decide the remedy disposition:
    - `accepted`: retained because the measured outcome or independent requirement justifies it;
    - `reverted`: restored to the pre-cycle checkpoint and reverified;
    - `retained-with-justification`: no proven target benefit, but a named independent benefit or
      recovery constraint justifies retention;
    - `pending-owner`: isolated and not presented as accepted pending an owner decision.
12. A `worsened` cycle must restore the safe checkpoint when feasible. If restoration is unsafe or
    impossible, isolate the change, use `pending-owner`, stop as `degradation` and disclose risk.
    For `no-change`, `unmeasurable` or `blocked`, revert experimental changes unless the recorded
    disposition reason independently justifies retention.
13. Complete the evidence file and a schema-2 outcome JSON payload, then close atomically. Closing
    rejects a record that still reads as a template or leaves a `[bracketed]` field unfilled;
    bracketed text containing no letter — an array index, a numeric range, a date — is read as
    evidence and never as a placeholder, so measured results are never reworded to satisfy the
    check. The
    payload's exact field names are declared in `13_HERR_LEDGER_SCHEMA.json` and enforced key by
    key: read it before writing the payload rather than after a rejection. Note the two identifier
    keys — `termDeltas[].termId` and `scoreDeltas[].heuristicId`, the latter also accepted as
    `heuristic` for ledgers written under bundle 2.3.3:

```text
python Project_Instructions/herr.py close-cycle \
  --run-id <RUN-ID> --cycle-id <EVAL-ID> --actor <actor> --result <outcome.json>
```

14. Update the term state and affected heuristic rows in `LIVING_SCORECARD.md`. Update the
    playbook only for a reusable executable lesson and the goal only when actual state changed.
15. Leave an isolated, reviewable change set. Commit only within the standing authorization
    recorded as **Checkpoint authorization** in the live loop instance §8, and never beyond it. An
    empty field authorizes no commit; ask the owner instead of inferring one.

## 7. Resource limits and stop conditions

The live instance defines maximum elapsed run time, cycle count, changed-file/diff size, external
cost, checkpoint interval and any project limits. Stop before exceeding one.

Evaluate stop conditions before cycle 1 and after every terminal event:

- `goal-met`: all goal clauses hold and no Critical/High gap is open;
- `scope-complete`: the run finished the work it registered. Every condition is checked at closure:
  below the cycle budget; at least one cycle registered; no abandoned cycle; no `worsened`,
  `blocked` or `unmeasurable` outcome; at least one `improved`, `gap-closed` or
  `baseline-established` outcome; the `exhaustion` condition does not also hold; and no cycle left
  `pending-owner`. It describes the run, not the project: a run may be scope-complete while the goal
  is far off. A run that consumed its budget is `budget-exhausted`, one that ran out of evidence is
  `exhaustion`, and one waiting on a human is `owner-gate`. The conditions are deliberately
  overlapping-free, so exactly one label fits a given history;
- `exhaustion`: three consecutive `no-change`/`unmeasurable` outcomes; `baseline-established` and
  `gap-closed` cycles do not count;
- `all-levers-parked`: no evidence-backed permitted lever remains;
- `gate-wall`: a required gate cannot be made green within scope;
- `owner-gate`: progress needs a human-only decision or reaches a hard stop;
- `degradation`: the target worsened, or an undeclared tripwire did, and safe continuation is not
  justified. A declared cost is not a degradation;
- `resource-budget`: an elapsed-time, diff-size, cost or other resource limit is reached;
- `budget-exhausted`: the requested maximum number of registered cycles is reached.

Early stop is successful protocol execution. Close the run with `herr.py close-run`, including a
report from template `11`. A run may close with zero cycles.

## 8. Required records and lifecycle invariants

| Record | Required property |
|---|---|
| `HERR_GOAL.md` | objective, definition of done, authority and hard stops |
| `HERR_IMPROVING_LOOP.md` | stable term/gate/tripwire IDs, thresholds, applicability and limits |
| `LIVING_SCORECARD.md` | term state, locked applicability, scores, gaps and goal state |
| `HERR_PLAYBOOK.md` | reusable enforced lessons, not a task log |
| `HERR_Cycles/cycle-ledger.jsonl` | schema-2 append-only event state machine |
| `HERR_Cycles/cycles/<cycle-id>.md` | sanitized evidence and disposition per cycle |
| `HERR_Cycles/runs/<run-id>.md` | run summary, term deltas and stop evidence |

The ledger must have exactly one meta event; one `run-started` and at most one `run-closed` per run;
one `registered` and exactly one terminal `outcome` or `cycle-abandoned` per closed cycle; unique
event/run/cycle IDs; valid ordering; matching IDs; complete registered gate/tripwire results; and
counts consistent with run closure. `herr.py validate` enforces these invariants.

## 9. Run report and scorecard mode

At stop, report requested budgets, resource use, cycles registered/completed/abandoned, outcome
counts, term values and meaningful deltas, composite/coverage, gate/tripwire results, change
dispositions, parked levers, pending owners, residual risk and next action.

When asked to show the scorecard, render current state only from `LIVING_SCORECARD.md`: term state,
each applicable heuristic, composite/coverage/comparability, gaps by severity, goal clauses and all
applicable `unscored` heuristics. Never reconstruct current state from memory or successful cycles.
