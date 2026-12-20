# HERR project file

<!-- Copy to the project root as HERR_PROJECT.md and replace every <...> placeholder.
     `python Project_Instructions/herr.py check` refuses while a placeholder remains. -->

HERR bundle version: 3.2.0
Owner: <person who writes WORK_QUEUE.md and takes owner decisions>

## Objective

<One to three sentences: what the project must achieve. Cycles serve this.>

## Gates

`herr.py close` runs every command below from the project root in parallel and reads each exit code.
A gate passes only when its command exits 0. Keep the full run fast; `HERR_CORE.md` §5 says why.

| Gate | Command |
|---|---|
| tests | `<exact test command>` |
| lint | `<exact lint or type-check command>` |
| build | `<exact build command>` |

## Dimensions

The scorecard (`Project_Instructions/HERR_SCORECARD.md`) scores each dimension 0 to 100. Keep three
to nine that matter; delete the rest.

| Dimension | What 100 means |
|---|---|
| Correctness | Every acceptance criterion and edge case is covered by a check that passes. |
| Security | Trust boundaries, secrets and permissions are protected and tested on the deny path. |
| Robustness | Invalid input, failures and retries are handled and tested. |
| Operability | A failure in production is noticed and diagnosed quickly. |
| Simplicity | No more code, process or documentation than the work needs. |

## Hard stops specific to this project

- <An action that always needs the owner, for example "running DDL against production".>

## Deployment target

<Host, container or service; deploy command; live check. Write "not deployed" if none.>
