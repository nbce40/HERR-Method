# HERR bundle changelog

The bundle follows semantic versioning. Project state files record the bundle version from which
they were adopted; the static bundle is upgraded independently from live state.

## 2.3.4 — 2026-08-28

A patch release fixing a defect that **destroys evidence**. No schema change; every ledger written
under 2.0.0 through 2.3.3 stays valid. Upgrade before performing any ledger succession.

- `claim-cycle` refused nothing when the evidence record it was about to write already existed, so it
  overwrote it with a blank template and exited 0. The migration this guide has prescribed since
  2.0.0 — preserve the old ledger, start a successor, record the predecessor — triggers exactly that,
  because cycle numbering read only the successor and reissued `EVAL-0001` while `EVAL-0001.md` was
  still on disk. Measured: a 6,159-byte record became a 2,608-byte template, silently. `claim-cycle`
  now refuses to overwrite, and numbering consults the ledger named by `meta.predecessor`, so a
  successor continues past the IDs its history already used. An absent, moved or unreadable
  predecessor contributes nothing and never raises: it is history, not a dependency.

## 2.3.3 — 2026-08-28

A patch release with one behaviour change, made because an adopting project hit the defect in
practice. No schema change; every ledger written under 2.0.0 through 2.3.2 stays valid.

- a cycle abandoned before the first remedy edit can now be abandoned. `abandon-cycle` applied the
  completed-record check meant for closure, so the record `claim-cycle` leaves behind — its IDs
  stamped in, everything else a template — was rejected, and the command refused the case it exists
  to serve. An adopting project closed such a cycle as `no-change` instead, recording a measurement
  that was never taken. Abandoning now requires only that the record exists, is readable and names
  the run and the cycle. **Abandoning with `retained-with-justification` still requires the full
  completed record**, because something surviving in the tree unexplained is the state this method
  exists to prevent. Five abandonment shapes are asserted, and closure's own requirement is proven
  unchanged.

## 2.3.2 — 2026-08-28

A patch release with one behaviour change, made because it blocks an adopter's upgrade. No schema
change; every ledger written under 2.0.0 through 2.3.1 stays valid.

- a bracketed run opened directly after a word character or a closing bracket is read as a subscript
  rather than an unfilled template field. `fx["line"]["confluence_sources"]` quoted as evidence in a
  gap row was being reported as three unresolved fields, so completing an upgrade meant rewording
  measured evidence. Chained subscripts are covered: the second bracket follows `]`, not a word
  character. Detection reach over the shipped templates is unchanged at 205, and no bracketed field
  in any template is exempted — asserted per template by a test.

## 2.3.1 — 2026-08-28

Repairs three findings from an adversarial audit of the 2.3.0 mechanisms. No schema change; every
ledger written under 2.0.0 through 2.3.0 stays valid.

- `scope-complete` no longer describes a run that did not finish its work. Three further checked
  conditions: the `exhaustion` condition must not also hold; at least one outcome must be
  `improved`, `gap-closed` or `baseline-established`; and no cycle may be left `pending-owner`. The
  exhaustion computation is now shared between both stop conditions so they cannot drift apart;
- a malformed `acceptedTripwireCost` is reported instead of raising. An unreadable declaration
  declares nothing, so a typo can never suppress the guard the field exists to lift;
- `00` §6.10's `worsened` bullet and §7's `degradation` condition now carry the declared-cost
  qualification that 2.3.0 added to the `improved` bullet alone.

## 2.3.0 — 2026-08-27

Backward-compatible protocol release. Ledger schema 2 is unchanged and every ledger written under
2.0.0, 2.1.0 or 2.2.0 stays valid, including registrations that predate the new optional field.

- adds an optional `acceptedTripwireCost` to the `registered` event. A worsened tripwire still
  disqualifies a positive outcome, unless the registration named that tripwire before the first
  remedy edit, with a reason and a compensating `GAP-*`. The declaration must precede the remedy,
  which is the whole safeguard: a cost admitted before the result is a plan, the same words
  afterwards would be an excuse. It cannot cover every registered tripwire, never applies to a gate,
  and does not justify a `worsened` outcome on its own;
- adds the `scope-complete` stop condition for a run that finished the work it registered, below its
  cycle budget, with no abandoned cycle and no `worsened`, `blocked` or `unmeasurable` outcome. All
  four conditions are checked at closure. It describes the run, not the project, so a run may be
  `scope-complete` while the goal is far off;
- separates optional from required event fields, so a future additive field no longer invalidates
  history. Before this release every allowed field was required by construction;
- republishes both long-form DOCX guides with the release substance.

## 2.2.0 — 2026-08-27

Backward-compatible protocol release implementing two owner decisions on the outcome vocabulary.
Ledger schema 2 is unchanged and ledgers written under 2.0.0 or 2.1.0 stay valid.

- adds the `gap-closed` outcome for a cycle whose registered `GAP-*` closed on evidence through a
  lever with no numeric target, while the target term did not move meaningfully. It is excluded
  from exhaustion accounting and lever parking, exactly as `baseline-established` already is, and
  is rejected for a meaningful target delta, a reverted or owner-pending change, a failed or
  confounded prediction, a failed gate or a worsened tripwire. The validator cannot confirm the
  closure itself, so `00` §6.10 requires the gap to be recorded closed with dated evidence in
  `LIVING_SCORECARD.md` in the same cycle;
- states in `00` §6.10 that `predictionHeld` is judged against the **target term's** prediction and
  never against the registered falsifier as a whole, matching every other rule in that step, and
  requires a fired secondary clause to be recorded rather than dropped;
- adds a **Secondary falsifier clauses fired** line to cycle template `10`, whose unfilled
  placeholder blocks `close-cycle`, so that disclosure is a condition of closing rather than a
  matter of author diligence;
- republishes both long-form DOCX guides, which had fallen two releases behind the Markdown.

The `partly-held` value discussed during the decision was not added; the target-scoped reading
resolves the same case without extending the `predictionHeld` enum.

## 2.1.0 — 2026-08-27

Backward-compatible protocol and tooling release, answering findings raised while the method was
in use on an adopting project. Ledger schema 2 is unchanged; ledgers written under 2.0.0 stay valid.

- validates `bundleVersion` on `meta` and `run-started` against a readable-version set instead of
  the current version alone, so moving the bundle version no longer invalidates existing history;
- accepts `scoreDeltas[].heuristicId` alongside `heuristic`, symmetric with `termDeltas[].termId`,
  and rejects an entry carrying both;
- names the unexpected and the missing keys when a `gateResults`, `tripwireResults`, `termDeltas` or
  `scoreDeltas` entry is malformed, instead of reporting the object wholesale;
- treats bracketed text containing no letter — an array index, a numeric range, a date — as evidence
  rather than as an unfilled placeholder, so measured results need no rewording, and gives the
  adoption checker and the lifecycle helper one shared implementation;
- **requires** `Checkpoint authorization` in `HERR_IMPROVING_LOOP.md` §8 and adds the adoption step
  that records it, closing the conflict between §6.15's commit prohibition and §5's required
  `--checkpoint` reference;
- presents the disclosure-calibration term in templates `07` and `09` as a labelled optional example
  rather than a pre-filled registry row;
- corrects the root README's adoption path, which produced a failing adoption, and its
  bundle-contents table, and adds checks for both.

## 2.0.0 — 2026-07-22

Breaking protocol release:

- replaces ledger schema 1 with an enforced schema-2 event state machine;
- adds atomic run/cycle claims, leases, stale-lock recovery and explicit run closure;
- gives terms, gaps, gates and tripwires stable IDs and measurable term state;
- separates `baseline-established` from `no-change` and exhaustion accounting;
- requires minimum meaningful change, uncertainty and per-term deltas;
- requires a disposition for every remedy (`accepted`, `reverted`,
  `retained-with-justification` or `pending-owner`);
- locks heuristic applicability and makes denominator changes governed events;
- adds resource limits, evidence-data rules, host adapters, CI and negative conformance tests;
- introduces a versioned change-type registry and cross-layer coverage checks.

## 1.1.0 — 2026-07-21

- introduced the reusable multi-cycle protocol, live goal/loop/scorecard state and the
  `run eval 30 cycles` trigger contract;
- added per-cycle and per-run evidence templates and a JSONL ledger seed.

## 1.0.0 — 2026-06-13

- initial reusable HERR development method and engineering-control bundle.
