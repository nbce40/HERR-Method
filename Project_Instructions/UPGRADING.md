# Upgrade guide

Static bundle files and live project state have different ownership. Replace static files from a
new release; migrate live state deliberately. Never overwrite `HERR_GOAL.md`,
`HERR_IMPROVING_LOOP.md`, `LIVING_SCORECARD.md`, `HERR_PLAYBOOK.md` or `HERR_Cycles/` with a
template during upgrade.

## Upgrade 2.3.3 → 2.3.4

A patch release. Replace `Project_Instructions/` and change `HERR bundle version: 2.3.3` to `2.3.4`
in `HERR_GOAL.md`, `HERR_IMPROVING_LOOP.md` and `LIVING_SCORECARD.md`. Nothing else migrates.

**If you are upgrading from 2.3.2, the whole path is those three version lines and nothing more** —
2.3.3 required no migration either, so you do not need to read that section as well.

**Take this release before performing a ledger succession.** Until 2.3.4, following the "Upgrade
1.x → 2.0.0" step 5 procedure on this page would overwrite your existing cycle records with blank
templates, silently and with a success exit code. If you already ran it, check
`HERR_Cycles/cycles/` for records whose first line reads `# HERR Eval Cycle — TEMPLATE` and recover
them from version control.

## Upgrade 2.3.2 → 2.3.3

A patch release. Replace `Project_Instructions/` and change `HERR bundle version: 2.3.2` to `2.3.3`
in `HERR_GOAL.md`, `HERR_IMPROVING_LOOP.md` and `LIVING_SCORECARD.md`. Nothing else migrates.

One behaviour widens rather than narrows: `abandon-cycle` no longer demands a completed record when
nothing was retained. If a cycle in your ledger was closed with a real outcome only because
abandonment refused it, that outcome records work that did not happen. It cannot be edited — the
ledger is append-only — so append a `correction` event against it saying so.

## Upgrade 2.3.1 → 2.3.2

A patch release. Replace `Project_Instructions/` and change `HERR bundle version: 2.3.1` to `2.3.2`
in `HERR_GOAL.md`, `HERR_IMPROVING_LOOP.md` and `LIVING_SCORECARD.md`. Nothing else migrates.

One behaviour widens rather than narrows: adoption verification and cycle-record closure no longer
report a subscript expression as an unfilled field. If a previous upgrade attempt asked you to
reword evidence containing something like `fx["key"]`, that request was wrong and is now withdrawn —
restore the original wording.

## Upgrade 2.3.0 → 2.3.1

A patch release. Replace `Project_Instructions/` and change `HERR bundle version: 2.3.0` to `2.3.1`
in `HERR_GOAL.md`, `HERR_IMPROVING_LOOP.md` and `LIVING_SCORECARD.md`. Nothing else migrates.

One behaviour narrows: `scope-complete` now rejects a run that also meets the `exhaustion`
condition, a run with no progress outcome or a run leaving a cycle `pending-owner`. If a closed run
used `scope-complete` for one of those, the label was wrong and the run should be reported under the
condition that fits. No ledger is rewritten to achieve that; append a `correction` event on the
report field instead.

## Upgrade 2.2.0 → 2.3.0

Ledger schema 2 is unchanged, no ledger is rewritten and nothing in this release is breaking. One
step is required.

1. Replace `Project_Instructions/` with the 2.3.0 release, then change
   `HERR bundle version: 2.2.0` to `2.3.0` in `HERR_GOAL.md`, `HERR_IMPROVING_LOOP.md` and
   `LIVING_SCORECARD.md`. Adoption verification names each file that still declares the old version.

Nothing else needs migrating. `acceptedTripwireCost` is optional, so registrations written before
this release stay valid and no past cycle is reclassified. Existing stop conditions are unchanged;
`scope-complete` is available from this release onward.

Read `00` §6.4a before the next run. It is the one place where a registration can now change how an
outcome may be labelled: if a lever is known in advance to degrade a tripwire the cycle also
registers, name that tripwire as an accepted cost at `claim-cycle` time with
`--accept-tripwire-cost TRIP-ID GAP-ID "reason"`. Declaring it afterwards is not possible, which is
deliberate.

Then run `python Project_Instructions/herr.py validate` and
`python Project_Instructions/verify_herr_adoption.py`.

## Upgrade 2.1.0 → 2.2.0

Ledger schema 2 is unchanged, no ledger is rewritten and nothing in this release is breaking. One
step is required.

1. Replace `Project_Instructions/` with the 2.2.0 release, then change
   `HERR bundle version: 2.1.0` to `2.2.0` in `HERR_GOAL.md`, `HERR_IMPROVING_LOOP.md` and
   `LIVING_SCORECARD.md`. Adoption verification names each file that still declares the old version.

Nothing else needs migrating. Existing outcomes keep their meaning; `gap-closed` is available from
this release onward and no past cycle is reclassified. Cycle records already closed keep their
shape — the new **Secondary falsifier clauses fired** line appears only in records generated from
template `10` after the upgrade, and the completeness check only inspects the record being closed.

Read `00` §6.10 before the next run. Two rules changed how an outcome is chosen: `predictionHeld`
is judged against the target term's prediction alone, and a cycle that closes a diagnosed gap
without moving its target now closes `gap-closed` rather than `no-change`.

Then run `python Project_Instructions/herr.py validate` and
`python Project_Instructions/verify_herr_adoption.py`.

## Upgrade 2.0.0 → 2.1.0

Ledger schema 2 is unchanged and no ledger is rewritten. Two steps are required; the rest is
already handled by replacing the static bundle.

1. Replace `Project_Instructions/` with the 2.1.0 release, then change
   `HERR bundle version: 2.0.0` to `2.1.0` in `HERR_GOAL.md`, `HERR_IMPROVING_LOOP.md` and
   `LIVING_SCORECARD.md`. Adoption verification checks live state by equality and will name each
   file that still declares the old version.
2. Add a **Checkpoint authorization** line to `HERR_IMPROVING_LOOP.md` §8, below the version-control
   status command. Record who authorizes a cycle's checkpoint, what it covers and what it excludes;
   template `09` shows the field and `README.md` §2 step 6 lists three common conventions. Adoption
   verification fails with `HERR_IMPROVING_LOOP.md is missing 'Checkpoint authorization'` until it
   is present. This is the only breaking check in 2.1.0.

Nothing else needs migrating. Your ledger's meta row keeps `bundleVersion: 2.0.0` — that is correct
and must not be edited, because the row records the bundle that created the ledger. New events are
written with `2.1.0`. `scoreDeltas` entries already written with `heuristic` stay valid; new entries
may use either key, and `heuristicId` is preferred.

Then run `python Project_Instructions/herr.py validate` and
`python Project_Instructions/verify_herr_adoption.py`.

## Upgrade 1.x → 2.0.0

1. Make a reviewable checkpoint and copy the new `Project_Instructions/` directory.
2. Add `HERR bundle version: 2.0.0` to each live state file.
3. Replace free-form term/gap/gate/tripwire names with stable IDs:
   `TERM-*`, `GAP-*`, `GATE-*` and `TRIP-*`. IDs are immutable; descriptions may change.
4. Add the term-state and applicability-governance tables from templates `07` and `09`.
5. Close every schema-1 open cycle before migration. Preserve the old ledger as
   `HERR_Cycles/cycle-ledger.v1.jsonl` and start a schema-2 ledger from template `12`. Record its
   predecessor path in the new meta row. Do not silently rewrite schema-1 history.
6. Install the host adapter described in `16_HERR_HOST_ADAPTERS.md`. The skill now reads gates
   from the live loop instance; it contains no project gate placeholder.
7. Run `python Project_Instructions/herr.py validate`, then
   `python Project_Instructions/verify_herr_adoption.py`.
8. Run the repository CI/conformance tests. A 2.0.0 adoption is incomplete until malformed ledger
   fixtures are rejected.

If an old open cycle cannot be completed, migrate it as a schema-2 `cycle-abandoned` event with a
reason and change disposition. A migration must not reclassify historical evidence.
