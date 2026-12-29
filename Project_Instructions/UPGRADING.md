# Upgrading HERR

## From 3.4.0

Replace `Project_Instructions/`, set the `HERR bundle version:` line in `HERR_PROJECT.md` and copy
`skills/herr-cycles/SKILL.md` over the installed one. Starting a local development environment is
not a deploy and needs no row in the deployment table.

## From 3.3

Replace `Project_Instructions/`, set the `HERR bundle version:` line in `HERR_PROJECT.md` and copy
the skill file, as below. Then:

- Copy `## Design notes`, `## State outside the repository` and the `## Deployment target` table
  from `templates/HERR_PROJECT.md` and answer each; `check` does not ask an existing project for
  them. Until the owner's table exists, an agent deploys nowhere unasked. Replace the deployment
  section of your `CLAUDE.md` with the template's pointer, so the table is the only place. Replace a "Deploy once per session" line in your `CLAUDE.md` or
  `AGENTS.md` with the template's wording.
- Run `herr.py gates`. The gate table is read more strictly: a row needs its leading bar, a third
  cell holds only a needed path inside the project, and `Order` is sequential or parallel.
- A cycle closes as improved only when one of the project's own gates ran; the secret scan alone
  does not count. `close` asks for `--gates-changed` when the table or a needed path differs from
  the one registered.
- A look-alike secret in a record is excused by `herr:allow` on its line; the marker words
  (fixture, example and the like) no longer excuse it. Run `herr.py validate`: for a ledger row
  that relied on a marker word, follow the `correct` command it prints.
- Several open cycles are valid after a merge; `status` names each, and `close --cycle` picks one.

## From 3.0, 3.1 or 3.2

The steps under "From 3.3" apply as well.

Replace `Project_Instructions/` with the current bundle, then set the `HERR bundle version:` line
in `HERR_PROJECT.md` to it; `herr.py check` fails until the two agree and no template placeholder
is left in a live file. Copy `skills/herr-cycles/SKILL.md` over the installed one. Records stay.
`HERR_Cycles/ledger.jsonl` is read first and never written again: every new row goes to one file
per cycle under `HERR_Cycles/ledger/`, and new IDs carry a suffix, so a script that reads the
ledger must read both. In the gate table every command is in backticks and now runs whole, pipes
included, so run `herr.py gates` and expect a piped gate's result to change; no name repeats and a
third column holds only a needed path in backticks. `register --claim` is gone. In a git checkout
the gate run adds an `added secrets` gate; mark a look-alike line with `herr:allow`.
To use the scorecard, copy the `## Dimensions` table from `templates/HERR_PROJECT.md` into
`HERR_PROJECT.md`, keep three to nine dimensions and score a first round (`HERR_SCORECARD.md`).
`herr.py init` adds any live file that is missing and leaves the others alone.

## From 2.x

3.0 does not read a schema-2 ledger, and it does not need to. History stays where it is, frozen
and readable; new cycles start a new ledger.

1. **Close any open run** under the 2.x tooling first (`herr.py close-run`, or `recover` and then
   abandon the open cycle). Do not swap the bundle under a live run, or while another session has
   uncommitted work in the checkout: upgrade in a separate worktree, or wait.
2. **Freeze the old state.** Leave `HERR_Cycles/cycle-ledger.jsonl`, the cycle and run records, the
   living scorecard, the playbook and the goal file in place, or move them to an archive folder.
   Never edit them; annotate if needed.
3. **Replace `Project_Instructions/`** with the 3.0 bundle. First search the project's checks and
   scripts for each 2.x file name (`git grep -l <name>`): a file that a check reads stays where it
   is, frozen, and the 3.0 files go beside it. Keep the old bundle in the archive if the frozen
   records cite its sections.
4. **Create the new live files** from `templates/`: `HERR_PROJECT.md` (copy the gate commands from
   the old `HERR_IMPROVING_LOOP.md` §3 and the project hard stops from §8) and `WORK_QUEUE.md`.
5. **Shorten `CLAUDE.md` or `AGENTS.md`** to the new template. Keep project non-negotiables; drop
   method text that now lives in `HERR_CORE.md`. Search the checks for the file name first and keep
   every value they assert in it.
6. **Run `python Project_Instructions/herr.py check`.** The first `register` creates
   `HERR_Cycles/ledger/`, one file per cycle, beside the frozen ledger. Cycle numbering restarts at
   `EVAL-0001`; if that would collide with old record names, move the old records to the archive
   first.

## Projects with their own cycle tooling

A project that built its own register, close and status commands may keep them instead of
`herr.py`. Its ledger and cycle numbering then continue; step 6's new ledger does not apply. The
project tool must keep what `herr.py` enforces: registration before the first edit, gates read by
exit code, an append-only ledger and no `improved` while a gate failed. Name its commands under a
`## Cycle tool` heading in `HERR_PROJECT.md` and in `CLAUDE.md`. `herr.py check` still validates the
setup; `herr.py status` and `register` cannot see that ledger, so do not run them.

Rules the project tool enforces beyond 3.0, such as extra documents each cycle must touch, are the
owner's call: keep, drop or queue each one. Removing one weakens an automated check, so report it.

## Mapping from 2.x

| 2.x | 3.0 |
|---|---|
| `01`, `02`, `04`, `06` | `HERR_CORE.md` |
| Drift protocols in `01` and `04`, briefs in `03` | `HERR_CHECKLISTS.md` |
| `00_HERR_IMPROVING_LOOP.md` | `HERR_CYCLE.md` |
| `HERR_GOAL.md`, `HERR_IMPROVING_LOOP.md` | `HERR_PROJECT.md` |
| Backlog in the goal file | `WORK_QUEUE.md`, written by the owner |
| `LIVING_SCORECARD.md`, numeric scores | `SCORECARD.md`, generated from judged and challenged rounds (`HERR_SCORECARD.md`) |
| `HERR_PLAYBOOK.md` | None. A lesson becomes a check, or one line in the record |
| Run reports in `HERR_Cycles/runs/` | Run report in the conversation |
| `verify_herr_adoption.py` | `herr.py check` |
| Outcomes `baseline-established`, `gap-closed` | `improved`, with the measurement saying what moved |
