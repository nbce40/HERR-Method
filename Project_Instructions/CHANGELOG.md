# HERR bundle changelog

The bundle follows semantic versioning. The 2.x history is kept in the maintaining repository's
archive.

## 3.2.0 — 2026-12-20

The first five cycles the scorecard drove, one or more per dimension (EVAL-0001 to EVAL-0005).

- **Secrets stay out by tool:** credential-shaped values are refused in every ledger row and in the
  record at close; `validate` flags one written by hand.
- **`herr.py init`** sets a project up in one command and never overwrites; `UPGRADING.md` covers
  3.0 and 3.1 projects.
- **`status` skips a gap** a cycle has taken since the latest round, so a run never takes it twice.
- **One fact, one place:** `CLAUDE.md.template` imports `HERR_CORE.md` instead of restating it;
  bundle prose fell from 5,841 to 5,271 words.

## 3.1.0 — 2026-12-20

Brings back evaluate, remedy the largest gap, evaluate again; 3.0 had dropped scores and with them
the step that found the work.

- **Scorecard** (`HERR_SCORECARD.md`): declared dimensions scored 0 to 100 per round, a self-score
  then an independent challenge, the lower stands. Gaps and references are required;
  `SCORECARD.md` is generated and checked for staleness. `herr.py score`, `challenge`, `scorecard`.
- **Gaps drive cycles** once `WORK_QUEUE.md` is empty; `herr.py status` names the next gap.

## 3.0.2 — 2026-12-20

- Cycle IDs are unique across branches; `register --claim` commits the ledger alone.
- `gates` and `close` name untracked files, which git-listed checks do not read.

## 3.0.1 — 2026-12-20

- `UPGRADING.md`: projects may keep their own cycle tooling (`## Cycle tool`), and files that checks
  read stay in place when upgrading.

## 3.0.0 — 2026-12-20

A major release that makes the method lean. Its safety rules are unchanged; its process weight is
cut to match the risk of the work.

Why: the first production project to adopt bundle 2.x ran it for 1,356 cycles. A median cycle took 30 to 35 minutes from
registration to verification for a 40 to 150 line change, its commit touched twelve files and the
scorecard and playbook grew past 600,000 words. Over 2.x, 92% of cycles recorded `improved`, so the
scoring told the owner little. That project's owner amendments of 2026-12-20 already lightened the
method there; 3.0.0 makes those amendments the default for every project.

- **Two modes.** A light change (change, tests, gates, one commit) is the default. A registered
  cycle is used only for queued work and work whose value must be measured.
- **Risk-triggered checklists.** The twelve drift protocols that were always loaded are now
  `HERR_CHECKLISTS.md`, one copy, opened only for a high-risk change.
- **One always-loaded page.** `HERR_CORE.md` replaces `01`, `02`, `04` and `06` as the standing
  instruction, at under 1,000 words.
- **The owner's queue drives cycles.** At most one cycle in five may be self-chosen upkeep. An empty
  queue ends the run.
- **One account per cycle.** A record file and an append-only ledger of fields. No living
  scorecard, playbook, goal file, run reports or numeric scores.
- **Lessons become checks.** Checks assert values or behaviour, never document wording.
- **`herr.py` is rewritten**, at about a third of the size: `check`, `status`, `register`, `gates`
  (parallel, by exit code), `close`, `correct` and `validate`. The ledger has three row types and
  five outcome words.
- **Removed:** run leases, tripwire registries, applicability records, term registries, the
  7-way outcome and 9-way stop vocabularies, the change-type registry JSON, the ledger schema JSON
  and the task brief and change report templates.

See `UPGRADING.md` to move a 2.x project.
