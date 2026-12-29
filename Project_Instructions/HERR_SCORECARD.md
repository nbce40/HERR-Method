# HERR Scorecard

Version: 3.4.1 · Load for a scoring round only

The scorecard closes the HERR loop: **evaluate** each dimension against fresh evidence, **remedy** the
largest gap, **reflect** by scoring again. Each dimension scores 0 to 100. The score says where the
project stands; the gap says what to do next; the reference says which change moved it.

## 1. Dimensions

`HERR_PROJECT.md` declares them in a `## Dimensions` table: the name, what a score of 100 means
and, optionally, a **Target**: the score at which the owner wants no more gap-driven cycles (100
when left empty).
Keep three to nine dimensions that matter to the owner. A dimension nobody would act on is deleted.

## 2. A scoring round

A round scores every dimension once. Its label is the release it scores (`3.1.0`) or the run it
opens or closes (`run-2026-12-20-open`).

1. **Self-score.** For each dimension, read the evidence the dimension needs and run what can be
   run. Then: `herr.py score --round R --dimension D --score N --evidence E --gap G`.
   - **Evidence** cites what was run or read: a command and its result, a file, a test.
   - **Gap** names, in one line, what keeps the dimension from 100. It is required below 100.
   - **Reference** names the commit, cycle or release that raised the score. It is required when
     the score is above the previous round's.
2. **Challenge.** A separate agent, started fresh and given only the dimensions, the self-scores and
   where the evidence lives, checks each one and scores it independently:
   `herr.py --actor <challenger> challenge --round R --dimension D --score N --evidence E --gap G`.
   The challenger must be a different actor. **The lower score stands**, with its gap.
3. **Publish.** `herr.py scorecard` writes `SCORECARD.md`. It is generated: never edit it by hand.
   `herr.py scorecard --check` fails when it is out of date.

All scores are appended to `HERR_Cycles/scores.jsonl`. A wrong score is not edited; the next round
corrects it.

## 3. When to score

- **At every release.** The round label is the version. A project may hold the release until the
  scorecard is current (`herr.py scorecard --check` as a release gate).
- **At the start and end of a cycle run**, so every run shows what moved. The latest round can serve
  as the opening round when nothing has been committed since it.
- **When the owner asks.**

## 4. Gaps drive cycles

Cycles take the owner's `WORK_QUEUE.md` first. When the queue is empty, the next cycle takes the gap
of the lowest-scoring dimension (`herr.py status` names it) and registers with `--dimension D`.
`status` skips a dimension that a cycle has taken since the latest round; when every gap is taken,
the next step is a new round. A gap the owner would not want closed goes back to the owner as a
question, not into a cycle.

## 5. Keep it small

No narratives, no composite score and no per-cycle rescoring. A fall is recorded as it came.
