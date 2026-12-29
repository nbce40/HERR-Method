# HERR bundle 3.4.0

HERR (**Heuristic Evaluation → Remedy → Reflection**) is a lean operating discipline for AI-assisted
software development. It keeps the agent evidence-driven, scoped and verified, and it costs almost
nothing on small work.

## What is in the bundle

| File | Role | Loaded |
|---|---|---|
| `HERR_CORE.md` | Modes, safety floor, high-risk triggers, hard stops, lean rules, report | Always |
| `HERR_CHECKLISTS.md` | One checklist per high-risk change type, plus the review lens | Only when a change triggers it |
| `HERR_CYCLE.md` | The registered cycle: queue, register, build, measure, close | Only for cycle work |
| `HERR_SCORECARD.md` | Dimensions scored 0 to 100: self-score, challenge, generated `SCORECARD.md` | Only for a scoring round |
| `herr.py` | `init`, `check`, `status`, `register`, `gates`, `close`, `correct`, `validate`, `score`, `challenge`, `scorecard` | Run as a command |
| `templates/HERR_PROJECT.md` | Objective, gate commands, project hard stops, deployment target | Copy to project root |
| `templates/WORK_QUEUE.md` | The owner's ordered list of work | Copy to project root |
| `CLAUDE.md.template`, `AGENTS.md.template` | Short project instructions for Claude Code and other agents | Copy to project root |
| `skills/herr-cycles/SKILL.md` | Optional trigger for "run N cycles" | Copy to `.claude/skills/herr-cycles/` |
| `HERR_BUNDLE.json` | Machine-readable manifest | |
| `CHANGELOG.md`, `UPGRADING.md`, `LICENSE` | Release history, migration from 2.x, MIT licence | |

## Adopt it in a new project

1. Copy this folder into the project root as `Project_Instructions/`.
2. Copy the live files into place. `init` writes `HERR_PROJECT.md`, `WORK_QUEUE.md`, `CLAUDE.md` and
   the `herr-cycles` skill, adds `AGENTS.md` with `--agents`, and never overwrites a file:

   ```text
   python Project_Instructions/herr.py init
   ```

3. Fill in every `<...>` placeholder. Keep `CLAUDE.md` to one screen and three to nine dimensions.
4. Check the setup. It refuses while any template placeholder remains in a live file:

   ```text
   python Project_Instructions/herr.py check
   ```

That is the whole setup. Light changes need nothing more. The first cycle creates
`HERR_Cycles/` and its ledger.

`HERR_CORE.md` §1 says how work runs. The bundle keeps a size budget (core under 1,000 words, all
under 6,000, the changelog not counted), enforced by the repository's tests: when something is added, something weaker goes.

Requires Python 3.10 or later, standard library only.
