# HERR Project Instruction Bundle

Bundle version: 2.3.3 · Ledger schema: 2 · License: MIT

```text
HERR = Heuristic Evaluation → Remedy → Reflection
```

HERR governs how an agent evaluates, changes, verifies and learns. It complements version control,
tests, CI, review, architecture, security/privacy and release controls; it does not replace them.

## 1. Copy boundary

Copy the entire `Project_Instructions/` directory. Keep it static. Create live state beside it:

```text
project-root/
  Project_Instructions/                  versioned static bundle
  HERR_GOAL.md                           from 08; project-owned
  HERR_IMPROVING_LOOP.md                 from 09; project-owned configuration
  LIVING_SCORECARD.md                    from 07; current term/quality state
  HERR_PLAYBOOK.md                       from 05; project lessons
  HERR_Cycles/
    cycle-ledger.jsonl                   schema-2 append-only event ledger
    cycles/                              one evidence file per registered cycle
    runs/                                one report per run
```

Do not overwrite live state during a bundle upgrade. Follow `UPGRADING.md`.
The authoritative ledger path is `HERR_Cycles/cycle-ledger.jsonl`.

## 2. Adoption

1. Copy templates `08`, `09`, `07` and `05` to their live root names. Replace every required
   placeholder. Keep `HERR bundle version: 2.3.3` in each live file.
2. Give terms, gaps, gates and tripwires stable `TERM-*`, `GAP-*`, `GATE-*` and `TRIP-*` IDs.
   Define units, targets, minimum meaningful change and uncertainty.
3. Lock heuristic applicability in an owner-approved `APP-*` decision and define project scoring
   anchors. Thresholds exist only in `HERR_IMPROVING_LOOP.md`; other files reference them.
4. Define exact verification commands, resource limits, evidence classification/retention and
   version-control status command.
5. Initialize the ledger and required directories; do not copy the template meta row as live state:

   ```text
   python Project_Instructions/herr.py init-ledger
   ```

6. Decide and record how a cycle's checkpoint is authorized. `00_HERR_IMPROVING_LOOP.md` §6.15
   forbids committing without separate authorization, while §5 requires a `--checkpoint` reference
   before the first remedy edit. Both hold only once the owner has granted a standing authorization
   for that specific commit, so record it in `HERR_IMPROVING_LOOP.md` §8 under **Checkpoint
   authorization**. State who grants it, what it covers and what it excludes. Common choices:

   - *Local-only cycle commits.* The owner authorizes one commit per cycle on the working branch,
     never pushed. Branch, review and push stay separate authorizations.
   - *Cycle branch.* Each run works on its own branch; commits there are pre-authorized and the
     merge is the owner's decision.
   - *No commits.* Checkpoints are patches or archived change sets held outside version control.
     Name where they are stored, because `--checkpoint` still needs a resolvable reference.

   Without this record an adopter meets the conflict at the first `claim-cycle` and has to invent
   an answer under time pressure.
7. Install a host adapter using `16_HERR_HOST_ADAPTERS.md`. Codex uses root `AGENTS.md` plus
   `.agents/skills/herr-cycles/`; Claude Code uses root `CLAUDE.md` and its supported project skill
   directory. Adapters never contain duplicated gates or thresholds.
8. Make `01_HERR_AI_DEVELOPMENT_INSTRUCTIONS.md` reachable from the host's primary instruction.
9. Run:

   ```text
   python Project_Instructions/herr.py validate
   python Project_Instructions/verify_herr_adoption.py
   ```

Both must pass before the first multi-cycle run.

## 3. Adoption checklist

- [ ] Goal, non-goals, authority and hard stops are explicit.
- [ ] Term registry has IDs, units, targets, meaningful-change thresholds and uncertainty.
- [ ] Scorecard has current term state, stable gap IDs, locked applicability and anchors.
- [ ] Gate and tripwire IDs resolve to exact checks and limits.
- [ ] Resource, data classification, retention and recovery rules are explicit.
- [ ] Schema-2 ledger has a unique non-template ledger/event ID.
- [ ] Agent adapter routes to canonical live paths and has no duplicated configuration.
- [ ] Version control and a reviewable checkpoint path work, and `HERR_IMPROVING_LOOP.md` §8
      records who authorizes a cycle's checkpoint and what that authorization excludes.
- [ ] CI runs bundle verification, adoption validation for fixtures and negative ledger tests.

## 4. `run eval 30 cycles` contract

These invoke the same HERR protocol: `run eval 30 cycles`, `run 30 eval cycles`,
`run 30 evaluation cycles`, `run 30 improving cycles`, `run 30 HERR cycles` and
`run eval 30 cycles, show scorecard`. An explicit ML evaluation, benchmark or native test-run
context keeps its native meaning; clarify only a material collision.

Thirty is the maximum, further bounded by project resource limits. A run may stop at zero or any
earlier cycle. Lifecycle commands are:

```text
python Project_Instructions/herr.py start-run --actor <actor> --budget 30
python Project_Instructions/herr.py claim-cycle <registration arguments>
python Project_Instructions/herr.py close-cycle --result <outcome.json> <identity arguments>
python Project_Instructions/herr.py close-run <stop arguments>
python Project_Instructions/herr.py validate
```

Every cycle claims one ID atomically before remedy edits, measures one `TERM-*` falsifier, records
all registered gates/tripwires and ends in exactly one outcome or abandonment. Outcomes are
`improved`, `baseline-established`, `gap-closed`, `no-change`, `worsened`, `unmeasurable` and
`blocked`. `gap-closed` reports a diagnosed gap closed by a lever with no numeric target, and
requires the change to be retained and the closure recorded in `LIVING_SCORECARD.md`. Neither
baseline establishment nor gap closure is improvement, and neither counts toward exhaustion.

Every remedy also ends in `accepted`, `reverted`, `retained-with-justification` or `pending-owner`.
Worsened changes are restored to the safe checkpoint when feasible; otherwise they are isolated and
the run stops. Interrupted claims are recovered with `herr.py recover`, never by editing history.

The run stops on goal met, scope complete, three consecutive no-change/unmeasurable outcomes, all
levers parked, a gate wall, owner gate, degradation, resource limit or requested cycle budget.
`scope-complete` is for a run that finished its registered work below budget with nothing
unresolved; it is checked, not asserted.

## 5. Evidence and scoring

- Missing measurement is `unmeasured`; missing heuristic evidence is `unscored`.
- Improvement requires movement beyond the registered threshold after uncertainty.
- Scores use project anchors and normally five-point increments. The composite is diagnostic only
  and is always reported with coverage and the locked included set.
- A passing test proves its assertions passed, not that an objective term moved.
- New guards should demonstrate failure-before/success-after where safe.
- Apply `15_HERR_DATA_HANDLING.md`: keep decisive sanitized evidence or a controlled reference, not
  secrets, raw personal data, full logs or prompt transcripts.

## 6. Release and compatibility

`HERR_BUNDLE.json` is the machine-readable release manifest. `CHANGELOG.md` describes changes and
`UPGRADING.md` describes live-state migration. Schema-1 ledger history is preserved as a predecessor,
not rewritten into schema 2. The bundle requires Python 3.10+ for its validator/lifecycle helper.

The MIT license permits copying and modification; retain the copyright and permission notice.
Confirm the license remains appropriate under the adopting organization's policy.

## 7. File roles

| File | Role |
|---|---|
| `00_HERR_IMPROVING_LOOP.md` | authoritative cycle/run protocol and state invariants |
| `01`–`06` | standing development rules, controls, briefs, scoring and reporting |
| `07`–`12` | live-state, cycle/run and seed templates |
| `13_HERR_LEDGER_SCHEMA.json` | declarative schema-2 event shapes |
| `14_HERR_CHANGE_TYPE_REGISTRY.json` | versioned cross-layer change-type registry |
| `15_HERR_DATA_HANDLING.md` | evidence classification, minimization and retention |
| `16_HERR_HOST_ADAPTERS.md` | Codex, Claude and generic host installation |
| `AGENTS.md.template`, `CLAUDE.md.template` | concise primary-instruction adapters |
| `skills/herr-cycles/SKILL.md` | trigger adapter with ML-eval collision boundary |
| `herr.py` | atomic lifecycle, recovery and strict state-machine validation |
| `verify_herr_adoption.py` | live configuration and version/adoption verification |
| `HERR_BUNDLE.json`, `CHANGELOG.md`, `UPGRADING.md`, `LICENSE` | release governance |

## 8. Default multi-cycle prompt

```text
run eval 30 cycles, show scorecard
```

Goal, gates, thresholds, IDs and limits belong in live state, not in the prompt.
