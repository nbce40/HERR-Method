---
name: herr-cycles
description: Run this adopted project's HERR improvement cycles or show its living HERR scorecard. Use for “run eval N cycles”, “run N evaluation/improving/HERR cycles”, “run eval 30 cycles” and “show scorecard”. Do not use when eval explicitly means machine-learning evaluation, training evaluation, a benchmark or a native test run, or for one ad-hoc change outside a cycle run. If HERR and ML-eval meanings are both materially plausible, ask one concise clarifying question.
---

# HERR cycles — project adapter

HERR bundle version: 2.3.2

This adapter contains no project gates, thresholds or state. The authoritative protocol is
`Project_Instructions/00_HERR_IMPROVING_LOOP.md`; live configuration is
`HERR_IMPROVING_LOOP.md`.

## Run mode

1. Read in full `Project_Instructions/00_HERR_IMPROVING_LOOP.md`, `HERR_GOAL.md`,
   `HERR_IMPROVING_LOOP.md` and `LIVING_SCORECARD.md`.
2. Read current ledger state and applicable `HERR_PLAYBOOK.md` rules. Inspect repository status and
   preserve unrelated work.
3. Run `python Project_Instructions/verify_herr_adoption.py`. Stop as `adoption-error` if it fails.
4. Treat N as a maximum and apply the lower project resource limit. A satisfied goal closes a
   zero-cycle run.
5. Start the run with `herr.py start-run`. For each cycle, use `herr.py claim-cycle` before remedy
   edits, run the exact registered `GATE-*` and `TRIP-*` entries from the live instance, measure the
   registered falsifier and close with `herr.py close-cycle`.
6. `baseline-established` and `gap-closed` are distinct from `no-change` and do not count toward
   exhaustion. Use `gap-closed` when the registered gap closed but the target term did not move.
7. Record a disposition for every remedy. Restore or isolate worsened/blocked/null experimental
   changes as required by the protocol.
8. Evaluate stop conditions after every terminal event. Do not invent work to reach N.
9. Write the run report from template `11`, close the run with `herr.py close-run`, then run
   `herr.py validate`.
10. Commit only with separate authority.

If a transaction or lease is interrupted, use `herr.py recover`; do not append a competing cycle.

## Hard rules

- Stable `TERM-*`, `GAP-*`, `GATE-*`, `TRIP-*`, run, cycle and event IDs are mandatory.
- Gates and thresholds come only from `HERR_IMPROVING_LOOP.md`.
- Missing evidence is `unscored`/`unmeasured`, never a plausible value.
- Passing gates is not proof that an objective term moved.
- The locked applicability denominator changes only through an owner-approved `APP-*` decision.
- Do not edit ledger history. Append a correction or abandonment event.
- Apply `Project_Instructions/15_HERR_DATA_HANDLING.md`; never persist secrets or unnecessary raw
  personal data in HERR records.

## Scorecard mode

Render only from `LIVING_SCORECARD.md`: term values/targets/uncertainty, heuristic score/band/date,
composite with coverage and applicability decision, gaps, goal clauses and every applicable
unscored item. Never reconstruct current state from prose, memory or successful cycles alone.
