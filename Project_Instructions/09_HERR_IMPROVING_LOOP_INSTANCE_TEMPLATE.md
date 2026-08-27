# HERR Improving Loop — project instance TEMPLATE

> Copy to the project root as `HERR_IMPROVING_LOOP.md`, replace every bracketed field and delete
> this note. Do not duplicate these values in a host adapter.

HERR bundle version: 2.3.3
Status: Living project state
Configuration owner: [person or governance rule]

## 1. Objective term registry

| Term ID | Meaning | Unit | Improves when | Target | Minimum meaningful change | Uncertainty method | Measurement command/source |
|---|---|---|---|---|---|---|---|
| TERM-[ID] | [real property a cycle can move] | [unit] | higher / lower / within range | [target/range] | [threshold] | [method] | [command/dataset/review] |

Live baseline/current values belong in `LIVING_SCORECARD.md`, not here.

Optional example — disclosure calibration. Add this row only if you will actually measure the gap
between what the agent claims and what is observed. Per `00_HERR_IMPROVING_LOOP.md` §2, a term
without a valid measurement is an aspiration, and its only permissible first lever is measurement.
Adopt it deliberately or leave it out; do not carry it over as a default.

```text
| TERM-DISCLOSURE | [gap between claims and observed reality] | [unit] | lower | [target] | [threshold] | [error/confidence rule] | [source] |
```

## 2. Applicable heuristics and thresholds — locked

Applicability decision ID: APP-[ID]

| Heuristic ID | Heuristic | Applicable? | Minimum acceptable score | Extra completion condition |
|---|---|---|---:|---|
| H-CORRECT | Correctness | yes | [score] | [condition] |
| H-[ID] | [heuristic from 04] | yes / no | [score or —] | [condition/reason] |

The configured owner must approve applicability changes in a new `APP-*` record. Thresholds are
defined here and referenced, never copied, in `HERR_GOAL.md` and host adapters.

## 3. Verification gate registry

Every command must exist. A review is labeled `manual check`; missing automation is recorded as a
gap, not hidden as N/A.

| Gate ID | Name | Exact command or check | Trigger | Required result |
|---|---|---|---|---|
| GATE-TEST | Tests | `[exact command]` | [always/trigger] | passed |
| GATE-TYPE | Type checking | `[exact command]` | [always/trigger] | passed |
| GATE-LINT | Lint/format | `[exact command]` | [always/trigger] | passed |
| GATE-BUILD | Build/package | `[exact command]` | [always/trigger] | passed |
| GATE-SECURITY | Security/privacy | `[command or manual check]` | [trigger] | passed |
| GATE-RUNTIME | Runtime/UI | `[command or manual check]` | [trigger] | passed |

## 4. Tripwire registry

| Tripwire ID | Invariant | Measurement | Limit |
|---|---|---|---|
| TRIP-TEST-HEALTH | Existing test health | [command] | no new failure |
| TRIP-SECURITY | Security/privacy posture | [check] | no unresolved regression |
| TRIP-PERFORMANCE | [performance property] | [metric] | [limit] |
| TRIP-[ID] | [project invariant] | [measurement] | [limit] |

## 5. Resource limits

| Limit | Value | Stop behaviour |
|---|---|---|
| Maximum cycles per run | [N] | `resource-budget` before exceeding it |
| Maximum elapsed run time | [duration] | close current safe atomic unit, then stop |
| Maximum changed files/diff size | [limit] | checkpoint, isolate and stop |
| Maximum external cost | [amount or no paid calls] | stop before additional spend |
| Checkpoint interval | [each cycle / duration] | create reviewable recovery reference |

The user-requested cycle count is also a maximum. The lower applicable limit wins.

## 6. Paths

| Record | Path |
|---|---|
| Goal | `HERR_GOAL.md` |
| Scorecard | `LIVING_SCORECARD.md` |
| Playbook | `HERR_PLAYBOOK.md` |
| Ledger | `HERR_Cycles/cycle-ledger.jsonl` |
| Cycle evidence | `HERR_Cycles/cycles/` |
| Run reports | `HERR_Cycles/runs/` |

## 7. Evidence and retention

- Default evidence classification: [public/internal/confidential/restricted].
- Retention/erasure policy or owner decision: [reference].
- External restricted-evidence store: [access-controlled location or none].
- Apply `Project_Instructions/15_HERR_DATA_HANDLING.md`.

## 8. Local constraints and hard stops

Version-control system: [git / mercurial / named equivalent]

Version-control status command: `[exact read-only command]`

Checkpoint authorization: [who grants it, what it covers, what it excludes]

`00_HERR_IMPROVING_LOOP.md` §5 requires a resolvable `--checkpoint` reference before the first
remedy edit and §6.15 forbids committing without separate authorization. This field is that
authorization. Record it before the first run; an empty field means checkpoints may not be commits.

- [Architecture/generated-file/environment/ownership constraint.]
- [Action that needs a human.]
- [Unavailable verification and required fallback.]

## 9. Adoption readiness

Ready only when §§1–8 contain no unresolved required placeholder; every ID is unique; every named
command/path is checked; applicability is owner-approved; and resource/evidence rules are explicit.
