# HERR project file

<!-- Copy to the project root as HERR_PROJECT.md and replace every <...> placeholder.
     `python Project_Instructions/herr.py check` refuses while a placeholder remains. -->

HERR bundle version: 3.4.1
Owner: <person who writes WORK_QUEUE.md and takes owner decisions>

## Objective

<One to three sentences: what the project must achieve. Cycles serve this.>

## Gates

`herr.py close` runs every command below from the project root in parallel and reads each exit code.
A gate passes only when its command exits 0. Keep the full run fast; `HERR_CORE.md` §5 says why.

- **Needs** (optional): a path the gate cannot run without, such as a file kept out of git. Where
  it is absent the gate is reported as not run, never as passed.
- Add a line `Order: sequential` here when gates share state, and `Timeout: N` to change the 900
  seconds after which a gate fails.

| Gate | Command | Needs |
|---|---|---|
| tests | `<exact test command>` | |
| lint | `<exact lint or type-check command>` | |
| build | `<exact build command>` | |

## Dimensions

The scorecard (`Project_Instructions/HERR_SCORECARD.md`) scores each dimension 0 to 100. Keep three
to nine that matter; delete the rest. Target is the score at which gap-driven cycles stop for that
dimension; leave it empty for 100.

| Dimension | What 100 means | Target |
|---|---|---|
| Correctness | Every acceptance criterion and edge case is covered by a check that passes. | |
| Security | Trust boundaries, secrets and permissions are protected and tested on the deny path. | |
| Robustness | Invalid input, failures and retries are handled and tested. | |
| Operability | A failure in production is noticed and diagnosed quickly. | 80 |
| Simplicity | No more code, process or documentation than the work needs. | 80 |

## Hard stops specific to this project

- <An action that always needs the owner, for example "running DDL against production".>

## Design notes

<Where design notes and decisions live, for example `docs/design/`. Write "none yet" if none.>

## State outside the repository

<Settings kept outside git and how each is exported or checked. Write "none" if there are none.>

## Deployment target

If the project is not deployed, replace the table with the words "Not deployed". Only the owner
writes yes in the last column. A yes covers the deploy command alone, not a migration or data change
beside it. A push that deploys counts as a deploy; "push when green" means the working branch.
A system is built and verified in the local development environment first; a server row is added
when it is ported into operation. Starting the local environment is not a deploy: it needs no row
and no yes, and the once-per-session limit does not count it.

| Environment | Branch | Deploy | Live check | Agent may deploy unasked |
|---|---|---|---|---|
| <name, or "not deployed"> | <branch whose push deploys here, or "manual"> | `<deploy command>` | `<live check command>` | <yes or no; production: no unless the owner says otherwise> |
