# HERR Core

Version: 3.4.1 · Always loaded · Keep under 1,000 words

HERR stands for **Heuristic Evaluation → Remedy → Reflection**. Look at the evidence, make the smallest
change that closes the gap, prove it with a check that ran and keep only the lessons a check can hold.
Normal engineering practice still applies: version control, tests, CI and review.

## 1. Pick a mode at the start and say which

| Mode | Use it for | What it takes |
|---|---|---|
| **Light change** (default) | Bug fixes, small features on existing surfaces, refactors, tests, tooling, documentation | The change with its tests, every gate green, one commit titled `Light: <what changed>`. No ledger row, no record file, no scores. |
| **HERR cycle** | Items from the owner's `WORK_QUEUE.md`, then the scorecard's largest gap; "run N cycles"; any change whose value must be measured | `HERR_CYCLE.md`: register a prediction, build, measure, record one account. |

Either mode can be high-risk. Section 3 adds a checklist; it does not turn a light change into a
cycle.

**New or large work,** such as a new subsystem or anything that will not fit one cycle, starts with
the owner: a short design note with acceptance criteria, kept where `HERR_PROJECT.md` says, and the
work split into `WORK_QUEUE.md` items. An agent may draft both; the owner signs them off before the
first cycle. Work starts only on items the owner approved.

## 2. Safety floor — every change, both modes

1. **Evidence first.** Read the code before you claim anything about it. Never invent files, APIs,
   packages, commands, test results or behaviour. Label every assumption as an assumption.
2. **Verified means executed now.** Report a check as passed only when it ran in this session and
   exited 0. Read a gate by its exit code, not by its last lines of output. Report failures and skipped
   checks as they are. Never skip, delete or weaken a test or a gate to get green; name any change
   to one in the report.
3. **Stay in scope.** Keep diffs small, make no unrelated edits and preserve work you did not create.
   Stage your own files by name; never `git add -A` in a shared checkout.
4. **Secrets and personal data stay out** of code, logs, fixtures, screenshots, commit messages,
   cycle records and prompts. Store a reference, not the value. `herr.py` refuses a
   credential-shaped value in any record or ledger row, and its gate run fails when the working
   tree adds a token (mark a look-alike line `herr:allow`).
5. **Nothing destructive or irreversible without the owner's explicit yes:** deleting data,
   force-pushing, rewriting history, production writes, irreversible migrations or spending money.
   Deploy unasked only where the owner's table in `HERR_PROJECT.md` says yes; no row means no.
6. **Disclose the remaining risk.** Anything you could not verify is named in the report.

## 3. High-risk changes: add the matching checklist

A change is high-risk when it touches any of these:

- authentication, authorization, roles or tenant isolation;
- personal or sensitive data, logging or audit trails;
- a database schema, migration or backfill;
- a public API or a contract that other code or teams consume;
- a new, upgraded or removed dependency;
- release, deployment, configuration, infrastructure or CI;
- a score, ranking, threshold or automated decision;
- a payment, webhook or other external integration, a background job or a model prompt.

For a high-risk change, open `HERR_CHECKLISTS.md` and apply **only the matching section**. Put a
three-line risk note in the commit or pull request: what could break, how you checked it and how to
roll back or fix forward.

## 4. Stop and ask

Stop before acting, and ask, when:

- requirements conflict, or the acceptance criteria are unclear in a way that changes behaviour;
- the change would alter security, privacy, legal or regulatory posture;
- the action is destructive or irreversible, or touches production data;
- finishing needs scope beyond what was asked;
- a remedy depends on a system you cannot inspect or verify.

Unattended, with no human to ask, treat every item above as a hard stop. Finish the current atomic
step and commit a handoff note as `HANDOFF.md`: what is done, what blocked and what is needed.
`herr.py status` shows it; whoever resolves it deletes it.

For minor ambiguity that touches none of the above, proceed with a labelled assumption and name it
in the report.

## 5. Keep it lean

Process weight accumulates one sensible rule at a time (`CHANGELOG.md` 3.0.0 has the numbers).
These rules keep it from coming back:

- **One fact, one place.** Generate copies from the source; never retype a number into several
  documents.
- **Checks assert values or behaviour,** never the wording of a document. A sentence worth
  watching is reported, not failed.
- **A lesson becomes a check** in the same change. If no check can hold it, write one line in the
  commit or cycle record. There is no playbook to grow.
- **Scores are judged, challenged and generated.** Each declared dimension scores 0 to 100 at every
  release and cycle run: a self-score, an independent challenge, the lower stands
  (`HERR_SCORECARD.md`). No narratives and no composite.
- **Read what the task needs.** Never read large files whole; search them.
- **Keep the gates fast.** When the full gate run passes about five minutes, speeding it up is the
  next queue item. Run independent gates in parallel.
- **Deploy at most once per session,** then verify live once for everything deployed. A production fault's
  fix does not wait for the session's end; §2.5 still decides who deploys it.
- **Annotate history, never rewrite it.** Correct a committed record with a new entry.
- **Project instructions stay short.** Prune `CLAUDE.md` or `AGENTS.md` before adding to them.

## 6. Report

Say what changed, how it was verified (the commands and their results) and what remains risky. Two
to six lines are enough for a light change.
