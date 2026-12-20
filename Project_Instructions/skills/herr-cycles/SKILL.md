---
name: herr-cycles
description: Run this project's HERR cycles. Use for "run N cycles", "run eval N cycles", "run N evaluation, improving or HERR cycles" in any word order (they all mean the same) and for "show HERR status". Do not use when eval means a machine-learning evaluation, a benchmark or a native test run, or for a single light change. If both meanings fit, ask one short question.
---

# HERR cycles

HERR bundle version: 3.2.0

1. Follow `Project_Instructions/HERR_CYCLE.md`. `Project_Instructions/HERR_CORE.md` applies
   throughout.
2. Start with `git status --short` and `python Project_Instructions/herr.py status`, then read
   `WORK_QUEUE.md` and `HERR_PROJECT.md` only.
3. N is a maximum. Take items from the top of `WORK_QUEUE.md`, then the lowest dimension's gap;
   open and close the run with a scoring round (`HERR_SCORECARD.md`).
4. Per cycle: `herr.py register` before the first edit, build, measure the falsifier, fill in the
   record file, `herr.py close`, commit.
5. Stop on the conditions in `HERR_CYCLE.md` §5 and give the run report in the conversation.

For "show HERR status", run `python Project_Instructions/herr.py status` and report what it prints.
For "show the scorecard", show `SCORECARD.md` after `herr.py scorecard --check`; for "score" or
"evaluate", run a round as `Project_Instructions/HERR_SCORECARD.md` says.
