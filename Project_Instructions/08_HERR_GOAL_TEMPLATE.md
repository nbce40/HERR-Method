# HERR Goal — TEMPLATE

> Copy to the project root as `HERR_GOAL.md`, replace every bracketed field and delete this note.

HERR bundle version: 2.3.4
Status: Living project state
Owner: [person or role authorized for hard stops and applicability decisions]

## Objective

[Observable product or engineering outcome.]

## Scope

[Repositories, products, users and environments governed by this goal.]

## Non-goals

- [Outcome the loop must not optimize.]
- [Area the loop must not change without a new task or owner decision.]

## Definition of done

Threshold values are defined once in `HERR_IMPROVING_LOOP.md`; this file references their stable
IDs instead of copying numbers.

| Clause ID | Required state |
|---|---|
| DONE-[ID] | [observable acceptance clause] |
| DONE-TERMS | Every required `TERM-*` target in `HERR_IMPROVING_LOOP.md` is met with current evidence. |
| DONE-HEURISTICS | Every applicable heuristic meets its threshold in `HERR_IMPROVING_LOOP.md`. |
| DONE-GAPS | No open Critical or High `GAP-*` remains. |
| DONE-GATES | Every required `GATE-*` has current passing evidence. |
| DONE-[ID] | [release, operations, security, privacy or user-outcome clause] |

## Decision rule

1. Address an evidence-backed Critical/High gap first.
2. Otherwise select the highest-value unparked lever tied to a not-met clause.
3. Establish measurement before changing an unmeasured term.
4. If every clause holds, gates are current and no Critical/High gap is open, declare `goal-met`.

## Hard stops and human decisions

Pause before destructive/irreversible action; production/release/external communication/purchases
without separate authority; a security, privacy, legal or regulatory posture change; scope
expansion; materially different product behaviour; or [project-specific human-only decision].

## Current state

State: unverified

Evidence: Baseline pending. Current term values, scores and gaps live only in
`LIVING_SCORECARD.md`.

## Changelog

- [DATE]: Goal adopted from HERR bundle 2.3.4; baseline pending.
