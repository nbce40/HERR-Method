# Living Scorecard — TEMPLATE

> Copy to the project root as `LIVING_SCORECARD.md`, replace every bracketed field and delete this
> note. This is the single current-state surface; cycle files retain provenance.

HERR bundle version: 2.3.4
Status: Living project state
Project: [PROJECT]
Created: [DATE]
Last updated: [DATE]

## Objective term state

IDs are immutable. `Baseline` may be `unmeasured`; `Current` must include an observation date and
source. Minimum meaningful change and uncertainty are required before a term can be classified as
improved or worsened.

| Term ID | Name/meaning | Unit | Baseline | Current | Target | Improves when | Minimum meaningful change | Uncertainty | Source | Observed |
|---|---|---|---|---|---|---|---|---|---|---|
| TERM-[ID] | [real property] | [unit] | [value] | [value] | [target/range] | higher / lower / within range | [threshold] | [method/error] | [source] | [date] |

A term appears here only once `HERR_IMPROVING_LOOP.md` §1 registers it. The optional
`TERM-DISCLOSURE` example described there is adopted deliberately or left out; a row carrying an ID
and no measurement is an aspiration, not state.

## Applicability registry — locked denominator

Applicability decision: APP-[ID]
Approved by: [owner/governance rule]
Approved at: [DATE]
Included heuristic IDs: [stable set]

| Heuristic ID | Heuristic | Applicable? | Reason | Minimum score | Scoring anchors |
|---|---|---|---|---:|---|
| H-CORRECT | Correctness | yes | [reason] | [threshold] | [what 40, 60, 80 and 100 mean here] |
| H-[ID] | [name] | yes / no | [specific reason] | [score or —] | [project-specific evidence anchors] |

Changing this table requires a new `APP-*` decision with owner, reason, old/new sets and a statement
of whether prior composite trend remains comparable. Never remove a weak heuristic to raise the
composite.

## Current heuristic scores

| Heuristic ID | Score | Band | Dated evidence | Last cycle |
|---|---:|---|---|---|
| H-CORRECT | unscored | — | — | — |
| H-[ID] | unscored | — | — | — |

Composite: [mean of scored applicable heuristics, or not yet computed]

Coverage: [scored applicable / all applicable]

Included set: [heuristic IDs]

The composite is diagnostic only. It cannot satisfy a term target, individual threshold, goal
clause, Critical/High gap, gate or tripwire.

## Open and closed gaps

Gap IDs are never reused. Close a row with evidence; do not erase it.

| Gap ID | Term/heuristic ID | Gap | Severity | Evidence | Owner | State |
|---|---|---|---|---|---|---|
| GAP-[ID] | [TERM/H-ID] | [specific gap] | Critical / High / Medium / Low | [dated source] | [owner] | open / closed [date] |

## Composite trend

| Date | Composite | Coverage | Applicability decision | Comparable? | Note |
|---|---:|---:|---|---|---|
| [DATE] | — | 0/[applicable] | APP-[ID] | baseline | No heuristic baseline yet. |

## Goal state

Against `HERR_GOAL.md`:

| Clause ID | Clause | State | Current evidence |
|---|---|---|---|
| DONE-[ID] | [exact clause] | met / not-met / unverified | [dated source] |

## Applicability change log

| Decision ID | Date | Owner | Old set | New set | Reason | Trend impact |
|---|---|---|---|---|---|---|
| APP-[ID] | [DATE] | [owner] | — | [IDs] | adoption | baseline |
