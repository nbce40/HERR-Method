# The HERR Method

**Heuristic Evaluation → Remedy → Reflection.** A lean operating discipline for AI-assisted software
development: evidence first, the smallest change that closes the gap, a check that actually ran and
lessons kept as checks. Normal engineering controls still decide what merges and ships.

**This repository maintains the method. `Project_Instructions/` is the bundle you copy into a
project.** Start with [`Project_Instructions/README.md`](Project_Instructions/README.md).

## Adopt it in a new project

1. Copy `Project_Instructions/` into the project root.
2. Copy `Project_Instructions/templates/HERR_PROJECT.md` and `WORK_QUEUE.md` to the project root
   and fill them in.
3. Copy `CLAUDE.md.template` to `CLAUDE.md` (and `AGENTS.md.template` to `AGENTS.md` for other
   agents) and fill it in.
4. Run `python Project_Instructions/herr.py check`.

## How it works

| Mode | When | Cost |
|---|---|---|
| Light change | Default: fixes, small features, refactors, tests, tooling, documentation | Change, tests, gates, one commit |
| HERR cycle | The owner's queued work and "run N cycles" | Register a prediction, build, measure, close with `herr.py` |
| High-risk add-on | Auth, personal data, schema, public API, dependency, release, automated decisions | The matching checklist and a three-line risk note |

The safety floor in `HERR_CORE.md` §2 applies to every change, in every mode.

## Why 3.0 is lean

Bundle 2.x was secure but too heavy. In the first production project to adopt it, a median cycle took 30 to 35 minutes for a 40
to 150 line change, and the scorecard and playbook grew past 600,000 words. Version 3.0.0 keeps every
safety rule and drops the process weight around them. `Project_Instructions/CHANGELOG.md` lists
what changed.

## Maintaining this repository

- `python scripts/verify_project_instruction_bundle.py` checks the bundle: manifest, links,
  version, placeholders and size budgets.
- `python scripts/mutation_check.py` removes each refusal in `herr.py` in turn and fails unless a
  test then fails. It takes a few minutes; run it at each scoring round.
- `python scripts/refusal_coverage.py` runs the bundle and `herr.py` tests, and fails when any refusal
  or validation in `herr.py` runs under no test.
- `python scripts/publish_public_bundle.py --check` verifies the public copy before publishing.
- The method evolves through its own loop: `SCORECARD.md` scores four dimensions at every release
  (self-score, independent challenge, the lower stands), and cycles take the owner's `WORK_QUEUE.md`
  first, then the lowest dimension's gap. Evidence from projects that use the method comes first.
- `archive/` holds the 2.x bundle, its evolution history and the long-form DOCX guides, frozen.

## Method repository versus project instance

A published copy carries the bundle, its tests and the verification scripts only. The archive and
any notes about the maintainer's own infrastructure stay in the maintaining repository.

---

*Loud Division AB · Nils-Bertil Carlson Estrada*
