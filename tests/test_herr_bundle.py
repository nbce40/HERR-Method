from __future__ import annotations

import copy
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
HERR_PATH = ROOT / "Project_Instructions" / "herr.py"
SPEC = importlib.util.spec_from_file_location("herr_under_test", HERR_PATH)
assert SPEC and SPEC.loader
herr = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(herr)

VERIFIER_PATH = ROOT / "scripts" / "verify_project_instruction_bundle.py"
VERIFIER_SPEC = importlib.util.spec_from_file_location("bundle_verifier_under_test", VERIFIER_PATH)
assert VERIFIER_SPEC and VERIFIER_SPEC.loader
verifier = importlib.util.module_from_spec(VERIFIER_SPEC)
VERIFIER_SPEC.loader.exec_module(verifier)

PUBLISH_PATH = ROOT / "scripts" / "publish_public_bundle.py"
PUBLISH_SPEC = importlib.util.spec_from_file_location("publisher_under_test", PUBLISH_PATH)
assert PUBLISH_SPEC and PUBLISH_SPEC.loader
publisher = importlib.util.module_from_spec(PUBLISH_SPEC)
PUBLISH_SPEC.loader.exec_module(publisher)


def evt(number: int) -> str:
    return f"EVT-{number:032x}"


RUN = "RUN-20260722T120000Z-abcdef12"


def valid_rows(outcome: str = "no-change", *, meaningful: bool = False, before=10, after=10, delta=0):
    rows = [
        {"type":"meta","schemaVersion":2,"eventId":evt(1),"at":"2026-07-22T12:00:00Z","bundleVersion":"2.3.4","ledgerId":"LEDGER-test","createdAt":"2026-07-22","predecessor":None},
        {"type":"run-started","schemaVersion":2,"eventId":evt(2),"at":"2026-07-22T12:00:01Z","runId":RUN,"actor":"test","requestedBudget":1,"leaseSeconds":3600,"bundleVersion":"2.3.4","baseRevision":"abc123"},
        {"type":"registered","schemaVersion":2,"eventId":evt(3),"at":"2026-07-22T12:00:02Z","runId":RUN,"cycleId":"EVAL-0001","actor":"test","leaseUntil":"2026-07-22T13:00:02Z","targetId":"TERM-QUALITY","gapId":"GAP-QUALITY","severity":"Medium","lever":"focused change","prediction":{"direction":"increase","magnitude":"five units"},"falsifier":{"measure":"quality metric","wrongWhen":"does not increase","minimumMeaningfulChange":"5 units","uncertainty":"±1 unit"},"gates":["GATE-TEST"],"tripwires":["TRIP-SAFETY"],"evidence":"HERR_Cycles/cycles/EVAL-0001.md","checkpoint":"abc123+clean"},
        {"type":"outcome","schemaVersion":2,"eventId":evt(4),"at":"2026-07-22T12:00:03Z","runId":RUN,"cycleId":"EVAL-0001","actor":"test","outcome":outcome,"measurement":"quality metric observed","predictionHeld":"no" if outcome == "no-change" else "yes","gateResults":[{"gateId":"GATE-TEST","result":"passed","evidence":"test pass"}],"tripwireResults":[{"tripwireId":"TRIP-SAFETY","result":"unchanged","evidence":"safety check"}],"termDeltas":[{"termId":"TERM-QUALITY","before":before,"after":after,"delta":delta,"unit":"points","meaningful":meaningful,"uncertainty":"±1"}],"scoreDeltas":[],"changeDisposition":"accepted","dispositionReason":"test fixture","evidence":"HERR_Cycles/cycles/EVAL-0001.md","changeSet":"none"},
        {"type":"run-closed","schemaVersion":2,"eventId":evt(5),"at":"2026-07-22T12:00:04Z","runId":RUN,"actor":"test","stopCondition":"budget-exhausted","cyclesRegistered":1,"cyclesCompleted":1,"report":f"HERR_Cycles/runs/{RUN}.md"},
    ]
    return rows


class LedgerStateMachineTests(unittest.TestCase):
    def assert_invalid(self, rows, phrase: str):
        errors = herr.validate_rows(rows, check_stale=False)
        self.assertTrue(any(phrase.lower() in item.lower() for item in errors), errors)

    def test_valid_complete_run(self):
        self.assertEqual([], herr.validate_rows(valid_rows(), check_stale=False))

    def test_ledger_written_under_an_earlier_readable_bundle_stays_valid(self):
        """A version move must not invalidate history written under the previous bundle."""
        self.assertIn("2.0.0", herr.READABLE_BUNDLE_VERSIONS)
        rows = valid_rows()
        for row in rows:
            if "bundleVersion" in row:
                row["bundleVersion"] = "2.0.0"
        self.assertEqual([], herr.validate_rows(rows, check_stale=False))

    def test_unknown_bundle_version_is_still_rejected(self):
        rows = valid_rows()
        rows[0]["bundleVersion"] = "9.9.9"
        self.assert_invalid(rows, "is not readable by bundle")

    def test_new_events_are_written_with_the_current_bundle_version(self):
        self.assertEqual("2.3.4", herr.BUNDLE_VERSION)
        self.assertIn(herr.BUNDLE_VERSION, herr.READABLE_BUNDLE_VERSIONS)

    def test_missing_required_field_is_rejected(self):
        rows = valid_rows()
        del rows[2]["falsifier"]
        self.assert_invalid(rows, "missing fields")

    def test_unknown_field_is_rejected(self):
        rows = valid_rows()
        rows[2]["surprise"] = True
        self.assert_invalid(rows, "unknown fields")

    def score_delta_rows(self, *entries):
        rows = valid_rows()
        rows[3]["scoreDeltas"] = list(entries)
        return rows

    def test_score_delta_accepts_either_identifier_key(self):
        for key in ("heuristicId", "heuristic"):
            with self.subTest(key=key):
                rows = self.score_delta_rows({key: "Correctness", "before": 40, "after": 50, "evidence": "cycle record"})
                self.assertEqual([], herr.validate_rows(rows, check_stale=False))

    def test_score_delta_rejects_both_identifier_keys(self):
        rows = self.score_delta_rows({"heuristicId": "Correctness", "heuristic": "Correctness", "before": 40, "after": 50, "evidence": "cycle record"})
        self.assert_invalid(rows, "exactly one of heuristicId or heuristic")

    def test_score_delta_duplicate_is_detected_across_the_alias(self):
        entry = {"heuristicId": "Correctness", "before": 40, "after": 50, "evidence": "cycle record"}
        self.assert_invalid(self.score_delta_rows(entry, dict(entry)), "is duplicated")

    def test_malformed_result_objects_name_the_offending_key(self):
        cases = (
            ("gateResults", {"gateID": "GATE-TEST", "result": "passed", "evidence": "e"}, "unexpected gateID; missing gateId"),
            ("tripwireResults", {"tripwire": "TRIP-SAFETY", "result": "unchanged", "evidence": "e"}, "unexpected tripwire; missing tripwireId"),
            ("termDeltas", {"term": "TERM-QUALITY", "before": 1, "after": 1, "delta": 0, "unit": "points", "meaningful": False, "uncertainty": "±1"}, "unexpected term; missing termId"),
            ("scoreDeltas", {"heuristicID": "Correctness", "before": 40, "after": 50, "evidence": "e"}, "unexpected heuristicID; missing heuristicId"),
        )
        for field, entry, expected in cases:
            with self.subTest(field=field):
                rows = valid_rows()
                rows[3][field] = [entry]
                self.assert_invalid(rows, expected)

    def scope_rows(self, *, budget=5, outcome="improved", abandoned=False):
        """A one-cycle run closing below budget, claiming scope-complete."""
        rows = valid_rows(outcome=outcome, meaningful=(outcome == "improved"),
                          before=10, after=18 if outcome == "improved" else 10,
                          delta=8 if outcome == "improved" else 0)
        rows[1]["requestedBudget"] = budget
        if abandoned:
            rows[3] = {"type": "cycle-abandoned", "schemaVersion": 2, "eventId": rows[3]["eventId"],
                       "at": rows[3]["at"], "runId": RUN, "cycleId": "EVAL-0001", "actor": "test",
                       "reason": "superseded", "changeDisposition": "reverted"}
            rows[4]["cyclesCompleted"] = 0
        elif outcome != "improved":
            rows[3]["changeDisposition"] = "reverted"
        rows[-1]["stopCondition"] = "scope-complete"
        return rows

    def test_scope_complete_accepts_a_finished_run_below_budget(self):
        self.assertIn("scope-complete", herr.STOP_CONDITIONS)
        self.assertEqual([], herr.validate_rows(self.scope_rows(), check_stale=False))

    def test_scope_complete_rejects_a_run_that_consumed_its_budget(self):
        self.assert_invalid(self.scope_rows(budget=1), "that is budget-exhausted")

    def test_scope_complete_rejects_a_zero_cycle_run(self):
        rows = [r for r in self.scope_rows() if r["type"] not in {"registered", "outcome"}]
        rows[-1]["cyclesRegistered"] = 0
        rows[-1]["cyclesCompleted"] = 0
        self.assert_invalid(rows, "registered no cycle")

    def test_scope_complete_rejects_an_abandoned_cycle(self):
        self.assert_invalid(self.scope_rows(abandoned=True), "with abandoned cycles")

    def test_scope_complete_rejects_unresolved_outcomes(self):
        for outcome in ("worsened", "blocked", "unmeasurable"):
            with self.subTest(outcome=outcome):
                self.assert_invalid(self.scope_rows(outcome=outcome), "with unresolved cycles")

    def multi_cycle_rows(self, outcomes, *, budget=9, stop="scope-complete"):
        """A run of len(outcomes) cycles, needed because valid_rows() builds only one."""
        rows = valid_rows()[:2]
        rows[1]["requestedBudget"] = budget
        for index, outcome in enumerate(outcomes, start=1):
            name, base = f"EVAL-{index:04d}", 10 + index * 2
            registration = copy.deepcopy(valid_rows()[2])
            outcome_row = copy.deepcopy(valid_rows()[3])
            for row, offset in ((registration, 0), (outcome_row, 1)):
                row["eventId"] = evt(base + offset)
                row["at"] = f"2026-07-22T12:{base + offset:02d}:00Z"
                row["cycleId"] = name
                row["evidence"] = f"HERR_Cycles/cycles/{name}.md"
            registration["leaseUntil"] = f"2026-07-22T12:{base + 1:02d}:00Z"
            registration["gapId"] = f"GAP-{index:04d}"
            outcome_row["outcome"] = outcome
            progress = outcome in herr.PROGRESS_OUTCOMES
            outcome_row["predictionHeld"] = "yes" if progress else "no"
            outcome_row["termDeltas"][0].update(
                meaningful=(outcome == "improved"), after=18 if outcome == "improved" else 10,
                delta=8 if outcome == "improved" else 0)
            rows.extend((registration, outcome_row))
        closing = copy.deepcopy(valid_rows()[4])
        closing.update(eventId=evt(200), at="2026-07-22T13:00:00Z", stopCondition=stop,
                       cyclesRegistered=len(outcomes), cyclesCompleted=len(outcomes))
        rows.append(closing)
        return rows

    def test_scope_complete_rejects_an_exhausted_run(self):
        """A run that ran out of evidence did not finish its work, whatever it calls itself."""
        rows = self.multi_cycle_rows(["no-change"] * 3)
        self.assert_invalid(rows, "meets the exhaustion condition")
        # The same history must still be accepted under the label that does describe it.
        rows[-1]["stopCondition"] = "exhaustion"
        self.assertEqual([], herr.validate_rows(rows, check_stale=False))

    def test_scope_complete_requires_a_progress_outcome(self):
        rows = self.multi_cycle_rows(["no-change"])
        self.assert_invalid(rows, "without a single improved, gap-closed or baseline-established")

    def test_scope_complete_rejects_a_run_awaiting_an_owner(self):
        rows = self.scope_rows(budget=9)
        rows[3]["changeDisposition"] = "pending-owner"
        self.assert_invalid(rows, "await an owner decision")

    def test_scope_complete_still_accepts_a_mixed_finished_run(self):
        """One no-change among progress outcomes is ordinary, not incomplete."""
        rows = self.scope_rows(budget=9)
        self.assertEqual([], herr.validate_rows(rows, check_stale=False))

    def test_duplicate_event_id_is_rejected(self):
        rows = valid_rows()
        rows[3]["eventId"] = rows[2]["eventId"]
        self.assert_invalid(rows, "duplicates line")

    def test_outcome_before_registration_is_rejected(self):
        rows = valid_rows()
        rows[2], rows[3] = rows[3], rows[2]
        self.assert_invalid(rows, "before registration")

    def test_duplicate_terminal_is_rejected(self):
        rows = valid_rows()
        duplicate = copy.deepcopy(rows[3])
        duplicate["eventId"] = evt(9)
        duplicate["at"] = "2026-07-22T12:00:03Z"
        rows.insert(4, duplicate)
        rows[-1]["eventId"] = evt(10)
        self.assert_invalid(rows, "more than one terminal")

    def test_run_id_mismatch_is_rejected(self):
        rows = valid_rows()
        rows[3]["runId"] = "RUN-20260722T120100Z-deadbeef"
        self.assert_invalid(rows, "before run-started")

    def test_gate_result_must_match_registration(self):
        rows = valid_rows()
        rows[3]["gateResults"][0]["gateId"] = "GATE-OTHER"
        self.assert_invalid(rows, "exactly the registered gates")

    def test_no_change_cannot_have_meaningful_delta(self):
        rows = valid_rows(meaningful=True)
        self.assert_invalid(rows, "non-meaningful")

    def gap_closed_rows(self, **overrides):
        rows = valid_rows()
        outcome = rows[3]
        outcome["outcome"] = "gap-closed"
        outcome["predictionHeld"] = "yes"
        outcome["changeDisposition"] = "accepted"
        outcome.update({k: v for k, v in overrides.items() if k not in {"meaningful", "delta", "tripwire"}})
        if "meaningful" in overrides:
            outcome["termDeltas"][0]["meaningful"] = overrides["meaningful"]
        if "delta" in overrides:
            outcome["termDeltas"][0]["delta"] = overrides["delta"]
            outcome["termDeltas"][0]["after"] = 10 + overrides["delta"]
        if "tripwire" in overrides:
            outcome["tripwireResults"][0]["result"] = overrides["tripwire"]
        return rows

    def test_gap_closed_is_accepted_without_a_meaningful_delta(self):
        self.assertEqual([], herr.validate_rows(self.gap_closed_rows(), check_stale=False))

    def test_gap_closed_accepts_sub_threshold_movement(self):
        self.assertEqual([], herr.validate_rows(self.gap_closed_rows(delta=2), check_stale=False))

    def test_gap_closed_rejects_a_meaningful_delta(self):
        self.assert_invalid(self.gap_closed_rows(meaningful=True, delta=8), "a meaningful movement is improved")

    def test_gap_closed_rejects_a_reverted_change(self):
        self.assert_invalid(self.gap_closed_rows(changeDisposition="reverted"), "requires the change to be retained")

    def test_gap_closed_rejects_a_failed_prediction(self):
        self.assert_invalid(self.gap_closed_rows(predictionHeld="no"), "requires predictionHeld=yes or not-applicable")

    def test_gap_closed_rejects_a_worsened_tripwire(self):
        self.assert_invalid(self.gap_closed_rows(tripwire="worsened"), "cannot report gap-closed with a worsened tripwire")

    def test_gap_closed_does_not_count_toward_exhaustion(self):
        """Three gap-closing cycles are a working run, not an exhausted one."""
        self.assertIn("gap-closed", herr.NON_EXHAUSTING_OUTCOMES)
        rows = self.gap_closed_rows()
        rows[-1]["stopCondition"] = "exhaustion"
        self.assert_invalid(rows, "exhaustion without three qualifying outcomes")

    def cost_rows(self, *, accepted=True, worsened=("TRIP-DOCS",), outcome="improved", entry=None):
        """A cycle registering two tripwires, one of which degrades."""
        rows = valid_rows(outcome=outcome, meaningful=True, before=10, after=18, delta=8)
        rows[2]["tripwires"] = ["TRIP-SAFETY", "TRIP-DOCS"]
        if accepted:
            rows[2]["acceptedTripwireCost"] = [entry or {
                "tripwireId": "TRIP-DOCS", "reason": "republished at run end", "compensatingGapId": "GAP-DOCS"}]
        rows[3]["outcome"] = outcome
        rows[3]["predictionHeld"] = "yes"
        rows[3]["tripwireResults"] = [
            {"tripwireId": t, "result": "worsened" if t in worsened else "unchanged", "evidence": "measured"}
            for t in ("TRIP-SAFETY", "TRIP-DOCS")]
        return rows

    def test_declared_tripwire_cost_permits_a_positive_outcome(self):
        self.assertEqual([], herr.validate_rows(self.cost_rows(), check_stale=False))

    def test_undeclared_worsened_tripwire_still_blocks_a_positive_outcome(self):
        self.assert_invalid(self.cost_rows(accepted=False), "did not declare as an accepted cost")

    def test_declared_cost_cannot_cover_every_registered_tripwire(self):
        rows = self.cost_rows()
        rows[2]["acceptedTripwireCost"].append(
            {"tripwireId": "TRIP-SAFETY", "reason": "also expected", "compensatingGapId": "GAP-SAFETY"})
        self.assert_invalid(rows, "at least one must stay a live guard")

    def test_declared_cost_requires_a_compensating_gap(self):
        self.assert_invalid(
            self.cost_rows(entry={"tripwireId": "TRIP-DOCS", "reason": "because"}),
            "missing compensatingGapId")

    def test_declared_cost_must_name_a_registered_tripwire(self):
        self.assert_invalid(
            self.cost_rows(entry={"tripwireId": "TRIP-GHOST", "reason": "x", "compensatingGapId": "GAP-DOCS"}),
            "is not a registered tripwire of this cycle")

    def test_malformed_declared_cost_is_reported_not_raised(self):
        """A validator whose job is to report malformed input must never traceback on it."""
        for label, value in (("integer", 1), ("float", 1.5), ("boolean", True), ("string", "TRIP-DOCS"),
                             ("object", {"tripwireId": "TRIP-DOCS"}), ("list of strings", ["TRIP-DOCS"])):
            with self.subTest(shape=label):
                rows = self.cost_rows()
                rows[2]["acceptedTripwireCost"] = value
                errors = herr.validate_rows(rows, check_stale=False)
                self.assertTrue(any("acceptedTripwireCost" in e for e in errors), errors)

    def test_malformed_declared_cost_declares_nothing(self):
        """An unreadable declaration must not suppress the guard it would otherwise lift."""
        rows = self.cost_rows()
        rows[2]["acceptedTripwireCost"] = 1
        self.assertEqual(set(), herr.accepted_cost_ids(rows[2]))
        self.assert_invalid(rows, "did not declare as an accepted cost")

    def test_declared_cost_is_optional(self):
        """Every registration written before the field existed must stay valid."""
        self.assertNotIn("acceptedTripwireCost", herr.REQUIRED_FIELDS["registered"])
        self.assertEqual([], herr.validate_rows(valid_rows(), check_stale=False))

    def test_declared_cost_does_not_justify_a_worsened_outcome(self):
        rows = self.cost_rows(outcome="worsened")
        rows[3]["termDeltas"][0]["meaningful"] = False
        rows[3]["termDeltas"][0]["delta"] = 0
        rows[3]["termDeltas"][0]["after"] = 10
        rows[3]["changeDisposition"] = "reverted"
        self.assert_invalid(rows, "a cost declared at registration is not one")

    def test_improved_requires_meaningful_delta(self):
        rows = valid_rows(outcome="improved", meaningful=False, before=10, after=15, delta=5)
        self.assert_invalid(rows, "meaningful target delta")

    def test_baseline_requires_unmeasured_before(self):
        rows = valid_rows(outcome="baseline-established", before=10, after=10)
        self.assert_invalid(rows, "unmeasured before")

    def test_worsened_change_cannot_be_accepted(self):
        rows = valid_rows(outcome="worsened", meaningful=True, before=10, after=5, delta=-5)
        self.assert_invalid(rows, "cannot accept")

    def test_second_open_cycle_is_rejected(self):
        rows = valid_rows()[:3]
        second = copy.deepcopy(rows[2])
        second.update({"eventId":evt(8), "at":"2026-07-22T12:00:03Z", "cycleId":"EVAL-0002", "evidence":"HERR_Cycles/cycles/EVAL-0002.md"})
        rows.append(second)
        self.assert_invalid(rows, "another cycle is open")

    def test_close_run_with_open_cycle_is_rejected(self):
        rows = valid_rows()
        del rows[3]
        rows[-1].update({"eventId":evt(6), "at":"2026-07-22T12:00:03Z", "cyclesCompleted":0})
        self.assert_invalid(rows, "open cycles")

    def test_budget_cannot_be_exceeded(self):
        rows = valid_rows()[:4]
        rows[1]["requestedBudget"] = 0
        self.assert_invalid(rows, "exceeds")

    def test_lease_must_be_after_registration(self):
        rows = valid_rows()
        rows[2]["leaseUntil"] = rows[2]["at"]
        self.assert_invalid(rows, "later than registration")

    def test_lease_cannot_exceed_run_duration(self):
        rows = valid_rows()
        rows[2]["leaseUntil"] = "2026-07-22T14:00:00Z"
        self.assert_invalid(rows, "exceeds the run lease")

    def test_exhaustion_excludes_baseline_but_requires_three_null_results(self):
        rows = valid_rows()
        rows[-1]["stopCondition"] = "exhaustion"
        self.assert_invalid(rows, "three qualifying outcomes")

    def test_degradation_stop_requires_worsened_outcome(self):
        rows = valid_rows()
        rows[-1]["stopCondition"] = "degradation"
        self.assert_invalid(rows, "final worsened")

    def test_template_ledger_validates(self):
        errors = herr.validate_ledger_file(ROOT / "Project_Instructions" / "12_HERR_CYCLE_LEDGER_TEMPLATE.jsonl", check_stale=False)
        self.assertEqual([], errors)


class BundleVerifierTests(unittest.TestCase):
    def test_bundle_verifier_passes(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "verify_project_instruction_bundle.py")],
            cwd=ROOT, capture_output=True, text=True, check=False,
        )
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)


class PlaceholderDetectionTests(unittest.TestCase):
    def test_letterless_brackets_are_evidence_not_placeholders(self):
        text = "scoreDeltas[0] moved into the [33, 75] band on [2026-08-27]; see note [1]."
        self.assertEqual([], herr.unresolved_placeholders(text))

    def test_subscripts_are_code_not_placeholders(self):
        """Quoting an expression as evidence must not read as an unfilled field."""
        for text in ('fx["line"]["confluence_sources"] feeds gr.collect_confluence',
                     "the guard fx['deviations'] == [] is true for any list",
                     "termDeltas[0].termId is invalid",
                     "config[env][region] resolves at load time"):
            with self.subTest(text=text[:32]):
                self.assertEqual([], herr.unresolved_placeholders(text))

    def test_a_field_opened_after_a_separator_is_still_a_placeholder(self):
        """Template fields open after a space, a pipe or a line start — never after a word."""
        for text, expected in (("Target term: [TERM-ID]", ["TERM-ID"]),
                               ("| [real property] | [unit] |", ["real property", "unit"]),
                               ("[Action that needs a human.]", ["Action that needs a human."])):
            with self.subTest(text=text[:32]):
                self.assertEqual(expected, herr.unresolved_placeholders(text))

    def test_subscript_exemption_costs_the_bundle_no_reach(self):
        """The exemption is only safe while no shipped template opens a field after a word."""
        for name in ("07_HERR_LIVING_SCORECARD_TEMPLATE.md", "08_HERR_GOAL_TEMPLATE.md",
                     "09_HERR_IMPROVING_LOOP_INSTANCE_TEMPLATE.md", "10_HERR_EVAL_CYCLE_TEMPLATE.md",
                     "11_HERR_RUN_REPORT_TEMPLATE.md"):
            with self.subTest(template=name):
                text = (ROOT / "Project_Instructions" / name).read_text(encoding="utf-8")
                exempted = [
                    m.group(1).strip() for m in herr.PLACEHOLDER_RE.finditer(text)
                    if m.start() and herr.SUBSCRIPT_PREFIX_RE.match(text[m.start() - 1])
                    and m.group(1).strip().lower() not in {"x", ""}
                    and any(c.isalpha() for c in m.group(1))
                ]
                self.assertEqual([], exempted)

    def test_template_fields_are_still_detected(self):
        self.assertEqual(["TERM-ID", "value, unit, date"], herr.unresolved_placeholders(
            "Target term: [TERM-ID]\nBaseline: [value, unit, date]\n"))

    def test_checkboxes_and_links_are_not_placeholders(self):
        self.assertEqual([], herr.unresolved_placeholders("- [x] done\n- [ ] open\nSee [the guide](README.md).\n"))

    def test_shipped_templates_have_no_letterless_placeholders(self):
        """The exemption only holds while every real placeholder contains a letter."""
        for name in ("10_HERR_EVAL_CYCLE_TEMPLATE.md", "11_HERR_RUN_REPORT_TEMPLATE.md",
                     "07_HERR_LIVING_SCORECARD_TEMPLATE.md", "08_HERR_GOAL_TEMPLATE.md",
                     "09_HERR_IMPROVING_LOOP_INSTANCE_TEMPLATE.md"):
            with self.subTest(template=name):
                text = (ROOT / "Project_Instructions" / name).read_text(encoding="utf-8")
                raw = [match.group(1).strip() for match in herr.PLACEHOLDER_RE.finditer(text)]
                lost = [value for value in raw if value.lower() not in {"x", ""} and not any(c.isalpha() for c in value)]
                self.assertEqual([], lost)

    def test_adoption_checker_shares_one_implementation(self):
        spec = importlib.util.spec_from_file_location(
            "verify_herr_adoption_under_test", ROOT / "Project_Instructions" / "verify_herr_adoption.py")
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        sys.path.insert(0, str(ROOT / "Project_Instructions"))
        try:
            spec.loader.exec_module(module)
        finally:
            sys.path.remove(str(ROOT / "Project_Instructions"))
        # Imported from herr, not redefined locally: one implementation, so the two cannot drift.
        self.assertEqual("herr", module.unresolved_placeholders.__module__)
        probe = "termDeltas[0] in the [33, 75] band, target [TERM-ID]"
        self.assertEqual(herr.unresolved_placeholders(probe), module.unresolved_placeholders(probe))


class AtomicCliTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=ROOT / "tests")
        self.project = Path(self.temp.name)
        instructions = self.project / "Project_Instructions"
        instructions.mkdir()
        for name in ("10_HERR_EVAL_CYCLE_TEMPLATE.md", "11_HERR_RUN_REPORT_TEMPLATE.md"):
            shutil.copyfile(ROOT / "Project_Instructions" / name, instructions / name)
        init = self.run_cli("init-ledger")
        self.assertEqual(0, init.returncode, init.stdout + init.stderr)

    def tearDown(self):
        self.temp.cleanup()

    def run_cli(self, *arguments: str):
        return subprocess.run(
            [sys.executable, "-B", str(HERR_PATH), "--root", str(self.project), *arguments],
            capture_output=True, text=True, check=False,
        )

    def start_run(self, budget: int = 2) -> str:
        result = self.run_cli("start-run", "--actor", "test-agent", "--budget", str(budget), "--base-revision", "abc123")
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        return result.stdout.strip()

    def claim_args(self, run_id: str, gap: str):
        return [
            "claim-cycle", "--run-id", run_id, "--actor", "test-agent",
            "--target-id", "TERM-QUALITY", "--gap-id", gap, "--severity", "Medium",
            "--lever", "focused-change", "--direction", "increase", "--magnitude", "five-units",
            "--measure", "quality-metric", "--wrong-when", "not-increased",
            "--minimum-meaningful-change", "5-units", "--uncertainty", "plus-or-minus-1",
            "--gates", "GATE-TEST", "--tripwires", "TRIP-SAFETY", "--checkpoint", "abc123-clean",
        ]

    def complete_record(self, cycle_id: str, run_id: str, *values: str) -> None:
        """Fill the claimed cycle's evidence file so close-cycle reaches the behaviour under test.

        herr.close_cycle refuses a record that still reads as the template or carries unresolved
        bracketed placeholders. That guard has its own tests; here it is a precondition.
        """
        record = self.project / "HERR_Cycles" / "cycles" / f"{cycle_id}.md"
        record.write_text(
            f"# HERR Eval Cycle — {cycle_id}\n\n"
            f"Run ID: {run_id}\nCycle ID: {cycle_id}\n"
            + "".join(f"Recorded: {value}\n" for value in values),
            encoding="utf-8",
        )

    def test_parallel_claims_produce_exactly_one_registration(self):
        run_id = self.start_run(2)
        base = [sys.executable, "-B", str(HERR_PATH), "--root", str(self.project)]
        first = subprocess.Popen(base + self.claim_args(run_id, "GAP-FIRST"), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        second = subprocess.Popen(base + self.claim_args(run_id, "GAP-SECOND"), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        first_out, first_err = first.communicate(timeout=20)
        second_out, second_err = second.communicate(timeout=20)
        self.assertEqual(1, sum(code == 0 for code in (first.returncode, second.returncode)), (first_out, first_err, second_out, second_err))
        rows, errors = herr.read_ledger(self.project / "HERR_Cycles" / "cycle-ledger.jsonl")
        self.assertEqual([], errors)
        registrations = [row for row in rows if row.get("type") == "registered"]
        self.assertEqual(1, len(registrations))
        self.assertEqual("EVAL-0001", registrations[0]["cycleId"])
        self.assertTrue((self.project / registrations[0]["evidence"]).is_file())

    def test_close_cycle_cannot_be_redirected_by_result_identity(self):
        run_id = self.start_run(1)
        claim = self.run_cli(*self.claim_args(run_id, "GAP-QUALITY"))
        self.assertEqual(0, claim.returncode, claim.stdout + claim.stderr)
        cycle_id = claim.stdout.strip()
        result_path = self.project / "result.json"
        result_path.write_text(json.dumps({
            "type":"meta", "runId":"RUN-20260722T120100Z-deadbeef", "cycleId":"EVAL-9999",
            "outcome":"no-change", "measurement":"no movement", "predictionHeld":"no",
            "gateResults":[{"gateId":"GATE-TEST","result":"passed","evidence":"pass"}],
            "tripwireResults":[{"tripwireId":"TRIP-SAFETY","result":"unchanged","evidence":"safe"}],
            "termDeltas":[{"termId":"TERM-QUALITY","before":1,"after":1,"delta":0,"unit":"points","meaningful":False,"uncertainty":"±1"}],
            "scoreDeltas":[], "changeDisposition":"reverted", "dispositionReason":"no benefit",
            "evidence":f"HERR_Cycles/cycles/{cycle_id}.md", "changeSet":"reverted",
        }), encoding="utf-8")
        self.complete_record(cycle_id, run_id, "no-change", "reverted")
        close = self.run_cli("close-cycle", "--run-id", run_id, "--cycle-id", cycle_id, "--actor", "test-agent", "--result", str(result_path))
        self.assertEqual(0, close.returncode, close.stdout + close.stderr)
        rows, _ = herr.read_ledger(self.project / "HERR_Cycles" / "cycle-ledger.jsonl")
        outcome = next(row for row in rows if row.get("type") == "outcome")
        self.assertEqual(run_id, outcome["runId"])
        self.assertEqual(cycle_id, outcome["cycleId"])
        self.assertEqual("outcome", outcome["type"])


if __name__ == "__main__":
    unittest.main()


class PrivateLeakTermsTests(unittest.TestCase):
    """The leak check must survive publication without carrying what it forbids (EVAL-0024)."""

    def load(self, *terms: str):
        """Run private_leak_patterns against a temporary terms file of the given lines."""
        errors: list[str] = []
        contents = "".join(term + chr(10) for term in terms)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / ".herr-private-leak-terms"
            path.write_text(contents, encoding="utf-8")
            original = verifier.PRIVATE_LEAK_TERMS
            verifier.PRIVATE_LEAK_TERMS = path
            try:
                return verifier.private_leak_patterns(errors), errors
            finally:
                verifier.PRIVATE_LEAK_TERMS = original

    def test_inline_patterns_name_no_private_project(self):
        """The published half of the list may only name this method's own files."""
        self.assertEqual(
            {"method evolution script", "method evolution history"},
            set(verifier.FORBIDDEN_PROJECT_LEAKS),
        )

    def test_publishable_verifier_carries_no_private_term(self):
        """The file that forbids the names must not itself contain them."""
        if not verifier.PRIVATE_LEAK_TERMS.is_file():
            self.skipTest("no private terms configured on this machine")
        errors: list[str] = []
        patterns = verifier.private_leak_patterns(errors)
        self.assertEqual([], errors)
        self.assertTrue(patterns, "terms file present but no patterns loaded")
        source = VERIFIER_PATH.read_text(encoding="utf-8")
        for label, pattern in patterns.items():
            with self.subTest(term=label):
                self.assertIsNone(pattern.search(source))

    def test_absent_terms_file_loads_nothing_and_reports_nothing(self):
        errors: list[str] = []
        original = verifier.PRIVATE_LEAK_TERMS
        verifier.PRIVATE_LEAK_TERMS = ROOT / "no-such-terms-file"
        try:
            self.assertEqual({}, verifier.private_leak_patterns(errors))
        finally:
            verifier.PRIVATE_LEAK_TERMS = original
        self.assertEqual([], errors)

    def test_configured_terms_are_compiled_and_match_case_insensitively(self):
        patterns, errors = self.load("Acme|Zenith")
        self.assertEqual([], errors)
        self.assertEqual(["Acme|Zenith"], list(patterns))
        self.assertTrue(patterns["Acme|Zenith"].search("a note about ACME holdings"))

    def test_comments_and_blank_lines_are_ignored(self):
        patterns, errors = self.load("# a comment", "", "   ", "Acme")
        self.assertEqual([], errors)
        self.assertEqual(["Acme"], list(patterns))

    def test_present_but_empty_file_fails_closed(self):
        """A configured list that defines nothing disables the check while the run still passes."""
        for contents in ((), ("# only a comment",), ("", "   ")):
            with self.subTest(contents=contents):
                patterns, errors = self.load(*contents)
                self.assertEqual({}, patterns)
                self.assertEqual(1, len(errors))
                self.assertIn("defines no terms", errors[0])

    def test_unreadable_file_is_reported_and_never_fatal(self):
        """The terms file is hand-edited outside this repository, so a non-UTF-8 save is expected.

        Found by an adversarial review of EVAL-0024 before the cycle closed: the loader read the
        file directly and a cp1252 or UTF-16 save killed the whole verifier with empty stdout.
        """
        errors: list[str] = []
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / ".herr-private-leak-terms"
            path.write_bytes(("Acme|B" + chr(246) + "rsen" + chr(10)).encode("cp1252"))
            original = verifier.PRIVATE_LEAK_TERMS
            verifier.PRIVATE_LEAK_TERMS = path
            try:
                self.assertEqual({}, verifier.private_leak_patterns(errors))
            finally:
                verifier.PRIVATE_LEAK_TERMS = original
        self.assertEqual(1, len(errors))
        self.assertIn("UTF-8", errors[0])

    def test_unreadable_term_is_reported_and_never_fatal(self):
        """A pattern that will not compile is a check the maintainer believes is running."""
        patterns, errors = self.load("Acme", "[unclosed")
        self.assertEqual(["Acme"], list(patterns))
        self.assertEqual(1, len(errors))
        self.assertIn("line 2", errors[0])


class PublicSetTests(unittest.TestCase):
    """The publisher's refusals are the product; a refusal that cannot fire is a comment (EVAL-0025)."""

    def test_declared_public_set_excludes_the_private_remainder(self):
        errors: list[str] = []
        publisher.check_private_overlap(errors)
        self.assertEqual([], errors)

    def test_a_private_path_declared_public_is_rejected(self):
        original = publisher.PUBLIC_SET
        publisher.PUBLIC_SET = list(original) + ["Evolution_Cycles/cycle-ledger.jsonl"]
        try:
            errors: list[str] = []
            publisher.check_private_overlap(errors)
        finally:
            publisher.PUBLIC_SET = original
        self.assertEqual(1, len(errors))
        self.assertIn("Evolution_Cycles", errors[0])

    def test_every_declared_public_path_exists(self):
        errors: list[str] = []
        files = publisher.declared_files(errors)
        self.assertEqual([], errors)
        self.assertTrue(files)

    def test_readme_section_names_only_paths_the_published_set_contains(self):
        """A published copy must not assert things about itself that are false (EVAL-0026)."""
        errors: list[str] = []
        files = publisher.declared_files(errors)
        publisher.check_readme_section(files, errors)
        self.assertEqual([], errors)

    def test_archive_interiors_are_scanned(self):
        """A compressed name is invisible to a text scan, which is why archives are opened."""
        import zipfile as zf
        pattern = {"probe": __import__("re").compile("Acme", __import__("re").I)}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "guide.docx"
            with zf.ZipFile(path, "w", zf.ZIP_DEFLATED) as archive:
                archive.writestr("word/document.xml", "<w:t>ACME holdings</w:t>")
            self.assertNotIn(b"ACME", path.read_bytes())
            errors: list[str] = []
            original = publisher.ROOT
            publisher.ROOT = Path(directory)
            try:
                publisher.scan_file(path, pattern, errors)
            finally:
                publisher.ROOT = original
        self.assertEqual(1, len(errors))
        self.assertIn("word/document.xml", errors[0])

    def test_the_two_licence_copies_are_identical(self):
        """Root for the repository and GitHub; bundle for what an adopting project copies."""
        root = (ROOT / "LICENSE").read_text(encoding="utf-8")
        bundle = (ROOT / "Project_Instructions" / "LICENSE").read_text(encoding="utf-8")
        self.assertEqual(root, bundle)

    def test_the_published_set_declares_a_root_licence(self):
        errors: list[str] = []
        names = {p.relative_to(ROOT).as_posix() for p in publisher.declared_files(errors)}
        self.assertEqual([], errors)
        self.assertIn("LICENSE", names)
        self.assertIn("Project_Instructions/LICENSE", names)

    def test_update_prunes_what_is_no_longer_declared(self):
        """A public repo that never loses a file drifts in the one direction nothing checks."""
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            (out / ".git").mkdir()
            (out / ".git" / "HEAD").write_text("ref: refs/heads/main", encoding="utf-8")
            (out / "STALE.md").write_text("from an older release", encoding="utf-8")
            keep = out / "README.md"
            keep.write_text("kept", encoding="utf-8")
            removed = publisher.prune([ROOT / "README.md"], out)
        self.assertEqual(["STALE.md"], removed)

    def test_update_never_touches_version_control(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            (out / ".git").mkdir()
            head = out / ".git" / "HEAD"
            head.write_text("ref: refs/heads/main", encoding="utf-8")
            (out / "README.md").write_text("kept", encoding="utf-8")
            publisher.prune([ROOT / "README.md"], out)
            self.assertTrue(head.is_file())
            self.assertEqual("ref: refs/heads/main", head.read_text(encoding="utf-8"))

    def test_a_suffix_the_publisher_cannot_scan_is_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "logo.png"
            path.write_bytes(b"not really a png")
            errors: list[str] = []
            original = publisher.ROOT
            publisher.ROOT = Path(directory)
            try:
                publisher.scan_file(path, {}, errors)
            finally:
                publisher.ROOT = original
        self.assertEqual(1, len(errors))
        self.assertIn("cannot scan", errors[0])


class AbandonmentRecordTests(unittest.TestCase):
    """Abandoning with nothing retained needs a trail; retaining changes needs the account (EVAL-0031)."""

    STAMPED = ("# HERR Eval Cycle " + chr(8212) + " TEMPLATE" + chr(10) * 2
               + "Run ID: " + RUN + chr(10) + "Cycle ID: EVAL-0001" + chr(10)
               + "Target term: [TERM-ID]" + chr(10))

    def args(self, directory, disposition):
        import types
        return types.SimpleNamespace(run_id=RUN, cycle_id="EVAL-0001", disposition=disposition,
                                     root=Path(directory))

    def check(self, contents, disposition):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "EVAL-0001.md"
            if contents is not None:
                path.write_text(contents, encoding="utf-8")
            return herr.abandonment_record_errors(path, self.args(directory, disposition))

    def test_a_never_started_cycle_can_be_abandoned(self):
        """claim-cycle stamps the IDs and leaves the rest a template; that must be abandonable."""
        self.assertEqual([], self.check(self.STAMPED, "reverted"))

    def test_pending_owner_is_also_abandonable(self):
        self.assertEqual([], self.check(self.STAMPED, "pending-owner"))

    def test_retaining_changes_still_demands_a_completed_record(self):
        """Something that survives in the tree unexplained is the state the method exists to prevent."""
        errors = self.check(self.STAMPED, "retained-with-justification")
        self.assertTrue(errors)
        self.assertTrue(any("template" in item for item in errors))

    def test_a_missing_record_is_refused(self):
        errors = self.check(None, "reverted")
        self.assertEqual(1, len(errors))
        self.assertIn("missing required record", errors[0])

    def test_a_record_naming_another_cycle_is_refused(self):
        errors = self.check(self.STAMPED.replace("EVAL-0001", "EVAL-0099"), "reverted")
        self.assertTrue(errors)
        self.assertTrue(any("EVAL-0001" in item for item in errors))

    def test_closure_is_not_weakened_by_the_split(self):
        """The same record that abandons cleanly must still fail the closure check."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "EVAL-0001.md"
            path.write_text(self.STAMPED, encoding="utf-8")
            errors = herr.completed_markdown_errors(path, (RUN, "EVAL-0001"))
        self.assertTrue(any("template" in item for item in errors))


class InstanceLedgerLintTests(unittest.TestCase):
    """The control that stops schema drift without depending on any agent's care (EVAL-0035)."""

    LINT_PATH = ROOT / "scripts" / "lint_instance_ledger.py"

    def lint(self):
        if not self.LINT_PATH.is_file():
            self.skipTest("instance lint is not part of the distributable bundle")
        spec = importlib.util.spec_from_file_location("instance_lint_under_test", self.LINT_PATH)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def run_against(self, rows):
        lint = self.lint()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "cycle-ledger.jsonl"
            path.write_text("".join(json.dumps(r) + chr(10) for r in rows), encoding="utf-8")
            original = lint.LEDGER
            lint.LEDGER = path
            try:
                return lint.main()
            finally:
                lint.LEDGER = original

    def frozen(self):
        lint = self.lint()
        return {"type": "run-closed", "eventId": lint.BASELINE_EVENT_ID, "at": "2026-01-01T00:00:00Z",
                "runId": RUN, "actor": "t", "stopCondition": "goal-met",
                "cyclesRegistered": 0, "cyclesCompleted": 0, "report": "r"}

    def test_a_conforming_tail_event_passes(self):
        rows = [self.frozen(), valid_rows()[1]]
        self.assertEqual(0, self.run_against(rows))

    def test_the_hand_written_shape_is_rejected(self):
        """No schemaVersion, and fields the schema never allowed. 93 events looked like this."""
        bad = dict(valid_rows()[1])
        del bad["schemaVersion"]
        bad["note"] = "the field that was never allowed"
        self.assertEqual(1, self.run_against([self.frozen(), bad]))

    def test_frozen_history_is_not_checked(self):
        """Reporting errors against schema-1 history points at what UPGRADING.md forbids."""
        bad = dict(valid_rows()[1])
        del bad["schemaVersion"]
        self.assertEqual(0, self.run_against([bad, self.frozen()]))

    def test_a_missing_baseline_is_treated_as_rewritten_history(self):
        self.assertEqual(1, self.run_against([valid_rows()[1]]))

    def test_an_absent_ledger_skips_rather_than_passing_mutely(self):
        lint = self.lint()
        original = lint.LEDGER
        lint.LEDGER = ROOT / "no-such-ledger.jsonl"
        try:
            self.assertEqual(0, lint.main())
        finally:
            lint.LEDGER = original


class SuccessionNumberingTests(unittest.TestCase):
    """A successor ledger starts empty; numbering must not reissue IDs whose records exist (EVAL-0036)."""

    def meta(self, predecessor):
        row = dict(valid_rows()[0])
        row["predecessor"] = predecessor
        return row

    def numbers(self, predecessor, contents=None):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            if contents is not None:
                (root / "old.jsonl").write_text(
                    "".join(json.dumps(r) + chr(10) for r in contents), encoding="utf-8")
            return herr.predecessor_cycle_numbers(root, [self.meta(predecessor)])

    def test_predecessor_cycle_numbers_are_read(self):
        old = [{"type": "registered", "cycleId": "EVAL-0007"},
               {"type": "outcome", "cycleId": "EVAL-0034"}]
        self.assertEqual([7, 34], self.numbers("old.jsonl", old))

    def test_a_missing_predecessor_contributes_nothing(self):
        """History is not a dependency: an absent predecessor must not raise."""
        self.assertEqual([], self.numbers("old.jsonl", None))

    def test_no_predecessor_declared_contributes_nothing(self):
        self.assertEqual([], self.numbers(None, None))

    def test_a_corrupt_predecessor_yields_what_it_could_read(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "old.jsonl").write_text(
                json.dumps({"type": "registered", "cycleId": "EVAL-0009"}) + chr(10) + "{not json",
                encoding="utf-8")
            self.assertEqual([9], herr.predecessor_cycle_numbers(root, [self.meta("old.jsonl")]))
