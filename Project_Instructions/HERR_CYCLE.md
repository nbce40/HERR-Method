# HERR Cycle

Version: 3.2.0 · Load for cycle work only

A cycle makes one registered, falsifiable change and records what was measured, whatever the result.
Use it for "run N cycles" and for queued work whose value must be measured. "Eval cycles",
"evaluation cycles", "improving cycles" and "HERR cycles" all mean the same thing, in any word order.
An explicit machine-learning evaluation or benchmark keeps its ordinary meaning; if both readings fit,
ask one question first.

N is a maximum, not a quota. `HERR_CORE.md` still applies in full.

## 1. Start

1. Run `git status --short`. A file you did not create belongs to someone else: do not stage, revert
   or edit it.
2. Run `python Project_Instructions/herr.py status`. It shows any open cycle, the last outcomes, the
   next cycle ID and the top of the queue.
3. Read `WORK_QUEUE.md` and `HERR_PROJECT.md`. Read nothing else until the cycle in hand needs it.
4. If the project declares dimensions, open the run with a scoring round (`HERR_SCORECARD.md`),
   unless nothing has been committed since the latest one.

## 2. What to work on

- Take the top open item in `WORK_QUEUE.md`. The owner writes that list.
- When the queue is empty, take the gap of the lowest-scoring dimension (`herr.py status` names it)
  and register with `--dimension D`.
- At most one cycle in five may be self-chosen upkeep, such as tests, tooling or documentation.
- An empty queue with no gap left below 100, or no scorecard, ends the run. Never invent work to
  reach N.
- A cycle may close with no code change when the honest finding is that nothing could be moved.

## 3. The cycle

| Step | What | Command |
|---|---|---|
| 1. Register | Before the first edit: the target, the lever, the prediction and the falsifier (what result would prove the prediction wrong). When sessions work in parallel worktrees, add `--claim`: it commits the ledger alone, so no other branch reuses the cycle ID. | `herr.py register --target T --lever L --prediction P --falsifier F` |
| 2. Build | The smallest change that tests the prediction. A new check asserts a value or a behaviour. Break it once to see it fail. | |
| 3. Measure | The registered falsifier itself, not a proxy. | |
| 4. Record | Fill in the record file the register step created: the change, the measurement, the proof that the check can fail and one line of lesson. | |
| 5. Close | Runs every gate in `HERR_PROJECT.md`, reads each exit code and appends the outcome. It refuses while the record has unfilled fields, and refuses `improved` when a gate failed. | `herr.py close --outcome W --fired yes/no --measured M` |
| 6. Commit | `Cycle EVAL-NNNN: <what changed>`. Stage your own files by name. Push when the gates are green. | |

Gates read the working tree, but checks that list files through git skip untracked files; `gates` and
`close` name any such file, and the record notes the count. Stage what belongs to the change.

`herr.py` lives in `Project_Instructions/`; run it as `python Project_Instructions/herr.py`.

**Outcome words:** `improved`, `no-change`, `worsened`, `unmeasurable` or `blocked`. The word
describes the target. Record a negative outcome as it came; never reword it. A `worsened` change is
reverted unless the owner decides otherwise.

## 4. One account

- The record file `HERR_Cycles/EVAL-NNNN.md` is the account of the cycle.
- The ledger `HERR_Cycles/ledger.jsonl` holds fields only. It is append-only and written by
  `herr.py`. A wrong row is corrected with `herr.py correct`, never edited.
- There is no playbook or run-report file; the scorecard is generated (`HERR_SCORECARD.md`). A lesson that a check can hold becomes that
  check in the same cycle.

## 5. Stop

Stop and report when any of these holds:

- three cycles in a row are `no-change` or `unmeasurable`;
- a gate cannot be made green within scope;
- progress needs a decision only the owner can take;
- the target got worse;
- the queue is empty;
- N cycles are done.

Stopping early is a successful run.

## 6. Run report

Close the run with a scoring round when the project declares dimensions. Then give the report in the
conversation, not in a file: each cycle with its outcome, the measured movement, each dimension's
score before and after, the checks added, the stop reason and what the next run should take up.
