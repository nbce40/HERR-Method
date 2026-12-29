# HERR bundle changelog

The bundle follows semantic versioning. The 2.x history is kept in the maintaining repository's
archive.

## 3.4.1 — 2026-12-29

A patch release: replace `Project_Instructions/`, set the version line and copy
`skills/herr-cycles/SKILL.md` over the installed one (only its version line differs). Nothing else
changes for a 3.4.0 project.

- **Local first** (owner's decision, 2026-12-29): a system is built and verified in a local
  development environment and ported to a server when it goes into operation. Starting the local
  environment is not a deploy. Checklist F and the project template's deployment section say so.
- On Windows a gate that outlives its timeout is ended together with the processes it started;
  before, only its shell was ended and the run waited for the rest. The test suite now passes on
  Windows (run by hand there; CI runs Linux only), with one case left out because Windows does not
  allow a double quote in a file name.
- The published copy includes `scripts/mutation_check.py`, which its tests load.

## 3.4.0 — 2026-12-22

Twenty cycles since 3.3.0 (EVAL-0020 to EVAL-0039; EVAL-0036's rule was withdrawn). `UPGRADING.md`
says what a 3.3 project changes.

- **The size budget no longer counts this changelog** (owner's decision, 2026-12-22).
- A guessed value in a record or a ledger field is excused by `herr:allow` on its line, no longer by
  a marker word; a private key is never excused. A ledger row is read field by field, with its keys; a guessed
  value in an old row is excused by a correction whose note says `herr:allow`.
- **Gate table.** Refused: an `Order` that is neither sequential nor parallel, a row without its
  leading bar, a note in the third cell, a blank command, a Needs path with a wildcard or outside
  the project. A setting may be written with `=`. `register` records and says when the table
  differs from the previous cycle's; a needed path that differs between checkouts gets its own
  refusal at `close`. `improved` needs one of the project's own gates to have run: the secret scan
  alone does not count. `validate` reports a registered row without its gate fingerprint.
- **Secret scan.** It reads untracked files across the whole repository, files with non-ASCII
  names, files git calls binary and the working tree before the first commit; it fails when git
  cannot read the repository, and the gate run names the files it did not read.
- **`check`** reads the version line in any Markdown form and a template placeholder that spans or
  was rewrapped across lines; in `CLAUDE.md` and `AGENTS.md` a project's own text that holds
  `<path>` or `<command>` is not flagged.
- **`status`** names every open cycle and a `HANDOFF.md` left by a stopped session (core §4);
  `validate` no longer refuses several open cycles, which a merge makes. A stopped session commits
  its handoff note as `HANDOFF.md`; whoever resolves it deletes it.
- **One deploy rule** (core §2.5): an agent deploys unasked only to an environment the project file
  opens to it, and only the owner writes that yes; no table means no. The `CLAUDE.md` and
  `AGENTS.md` templates point at that table. A production fault's fix follows the same rule. "Deploy once per
  session" becomes "at most once". A production fault joins `WORK_QUEUE.md` as an item.
- **New or large work** starts with the owner: a design note and queue items, signed off before the
  first cycle (core §1); the project template names where design notes live.
- High-risk triggers add integrations, background jobs and prompts (checklist H); the project
  template asks what state lives outside the repository.
- The 3.0.0 to 3.3.0 entries below were shortened; the full text is in git history.

## 3.3.0 — 2026-12-22

Fourteen cycles since 3.2.0 (EVAL-0006 to EVAL-0019). `UPGRADING.md` lists what an existing project must change.

- **Gates run as written and say where they ran.** A piped command runs whole; a row without
  backticks or a repeated name is refused. An optional Needs column marks a gate that cannot run
  everywhere: it is recorded as not run, never as passed, and that column holds nothing else.
  `improved` needs a gate that ran. Gates time out and can run in sequence.
- **A cycle cannot quietly weaken its gates.** `close` refuses when the gate table changed since
  registration unless `--gates-changed` records why; core §2.2 forbids weakening a test or gate.
- **Parallel sessions merge.** Cycle IDs carry a random suffix and each cycle's ledger rows live in
  their own file under `HERR_Cycles/ledger/`. `register --claim` is removed.
- **The outcome agrees with the falsifier.** `improved` with the falsifier fired needs `--despite`.
- **Stuck states have a way out.** A cycle whose record was lost closes as blocked; `close --cycle`
  names the cycle when a merge left several open.
- **Gap-driven work can end.** A dimension may carry a Target; `status` says when the run ends.
- **Secrets in the change itself.** In a git checkout the gate run fails when the working tree
  adds a token shape; a line marked `herr:allow` is excused.
- **The record secret rule is retuned.** It catches env-style and JSON key names and more tokens;
  an assigned value is refused only at twelve characters with a digit, and not on a line that
  calls it a fixture, example, fake, dummy or placeholder.
- **`check` fails** when `HERR_PROJECT.md` names another bundle version, a template placeholder
  remains in a live file, or a Target is not 1 to 100. `status` prints "Next cycle number".

## 3.2.0 — 2026-12-20

The first five cycles the scorecard drove, one or more per dimension (EVAL-0001 to EVAL-0005).

- **Secrets stay out by tool:** credential-shaped values are refused in every ledger row and in the
  record at close; `validate` flags one written by hand.
- **`herr.py init`** sets a project up in one command and never overwrites.
- **`status` skips a gap** a cycle has taken since the latest round, so a run never takes it twice.
- **One fact, one place:** `CLAUDE.md.template` imports `HERR_CORE.md` instead of restating it.

## 3.1.0 — 2026-12-20

Brings back evaluate, remedy the largest gap, evaluate again; 3.0 had dropped scores and with them
the step that found the work.

- **Scorecard** (`HERR_SCORECARD.md`): declared dimensions scored 0 to 100 per round, a self-score
  then an independent challenge, the lower stands. Gaps and references are required;
  `SCORECARD.md` is generated and checked for staleness.
- **Gaps drive cycles** once `WORK_QUEUE.md` is empty; `herr.py status` names the next gap.

## 3.0.2 — 2026-12-20

- Cycle IDs are unique across branches.
- `gates` and `close` name untracked files, which git-listed checks do not read.

## 3.0.1 — 2026-12-20

- `UPGRADING.md`: projects may keep their own cycle tooling.

## 3.0.0 — 2026-12-20

A major release that makes the method lean. Safety rules are unchanged; process weight matches risk.

Why: the first production project on 2.x ran 1,356 cycles. A median cycle took 30 to 35 minutes
for a 40 to 150 line change, its commit touched twelve files, the scorecard and playbook passed
600,000 words and 92% of cycles recorded `improved`. 3.0.0 makes that project's owner amendments
of 2026-12-20 the default.

- **Two modes.** A light change is the default; a registered cycle is for queued or measured work.
- **Risk-triggered checklists.** Twelve always-loaded protocols became `HERR_CHECKLISTS.md`,
  opened only for a high-risk change.
- **One always-loaded page.** `HERR_CORE.md` replaces `01`, `02`, `04` and `06` as the standing
  instruction, at under 1,000 words.
- **The owner's queue drives cycles.** At most one cycle in five may be self-chosen upkeep. An empty
  queue ends the run.
- **One account per cycle:** a record file and an append-only ledger.
- **Lessons become checks.** Checks assert values or behaviour, never document wording.
- **`herr.py` is rewritten**, at about a third of the size, with three ledger row types and five
  outcome words.
- **Removed:** run leases, registries, the outcome and stop vocabularies, the schema JSON files
  and the brief and report templates.
