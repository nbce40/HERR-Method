"""Tests for the HERR bundle and its helper, herr.py. Standard library only."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "Project_Instructions"


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


herr = load("herr_under_test", BUNDLE / "herr.py")

# EVAL-0003: one fake value per credential shape, assembled so no real-looking token sits in the source.
FAKE_SECRETS = {
    "private key": "-----BEGIN RSA " + "PRIVATE KEY-----",
    "cloud access key": "AKIA" + "ABCDEFGHIJKLMNOP",
    "GitHub token": "ghp_" + "a1" * 18,
    "API secret key": "sk-" + "x9" * 12,
    "Slack token": "xoxb-" + "1234567890-abc",
    "credential in a URL": "postgres://app:" + "hunter2hunter2@db.internal/x",
    "assigned secret": "pass" + "word=" + "Tr0ub4dor&3x",
}

# EVAL-0006: forms the 3.2.0 challenger found passing. Assembled at run time, like FAKE_SECRETS.
MISSED_SECRETS = {
    "env assignment": "DB_" + "PASSWORD=Tr0ub4dor&3x",
    "env token": "API_" + "TOKEN=abc123def456ghi",
    "JSON field": '{"pass' + 'word": "Tr0ub4dor&3x"}',
    "Stripe key": "sk_" + "live_" + "a1b2" * 6,
    "GitLab token": "glpat-" + "a1B2c3D4e5F6g7H8i9J0",
    "Google API key": "AIza" + "Sy" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r",
    "fine-grained GitHub token": "github_" + "pat_" + "11ABCDEFG0" + "a1" * 12,
    "npm token": "npm_" + "a1B2" * 9,
    "JWT": "eyJ" + "hbGciOiJIUzI1NiJ9" + ".eyJ" + "zdWIiOiIxMjM0NTY3ODkwIn0" + "." + "SflKxwRJSMeKKF2QT4fwpM",
    "Bearer token": "Authorization: " + "Bearer " + "a1b2c3d4e5f6g7h8i9j0k1l2",
}

FILLED_RECORD_SECTIONS = {
    "[What changed, and why it is the smallest change that tests the prediction.]": "One guard added.",
    "[The falsifier as measured: the command or method and its result.]": "Probe: 0 of 3 failures.",
    '[How a new check was broken once and seen to fail, or "No new check."]': "Broke it once; it failed.",
    '[One line, or "None."]': "None.",
}


def project_file(gates: str) -> str:
    return ("# HERR project file\n\nOwner: Test Owner\n\n## Objective\n\nShip it.\n\n"
            f"## Gates\n\n| Gate | Command |\n|---|---|\n{gates}\n\n## Hard stops\n\n- None.\n")


class HerrTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        ok = f'"{sys.executable}" -c "pass"'
        (self.tmp / "HERR_PROJECT.md").write_text(project_file(f"| tests | `{ok}` |"), encoding="utf-8")
        (self.tmp / "WORK_QUEUE.md").write_text("# Work queue\n\n- [ ] **Q1 (cycle).** Do it.\n",
                                                encoding="utf-8")

    def herr(self, *args: str) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = herr.main(["--root", str(self.tmp), "--actor", "tester", *args])
        return code, out.getvalue()

    def register(self) -> str:
        code, out = self.herr("register", "--target", "T", "--lever", "Add a guard",
                              "--prediction", "Failures drop to 0", "--falsifier", "Any failure remains")
        self.assertEqual(code, 0, out)
        return out.split()[1].rstrip(".")

    def fill_record(self, cycle: str) -> None:
        record = self.tmp / "HERR_Cycles" / f"{cycle}.md"
        text = record.read_text(encoding="utf-8")
        for old, new in FILLED_RECORD_SECTIONS.items():
            text = text.replace(old, new)
        record.write_text(text, encoding="utf-8")

    def ledger(self) -> list[dict]:
        return herr.Project(self.tmp).rows()

    def set_gate(self, command: str) -> None:
        (self.tmp / "HERR_PROJECT.md").write_text(project_file(f"| tests | `{command}` |"), encoding="utf-8")


class CycleLifecycle(HerrTestCase):
    def test_full_cycle_is_recorded_and_valid(self):
        cycle = self.register()
        self.assertRegex(cycle, r"^EVAL-0001-[a-z0-9]{3}$")
        self.fill_record(cycle)
        code, out = self.herr("close", "--outcome", "improved", "--fired", "no", "--measured", "0 of 3")
        self.assertEqual(code, 0, out)
        rows = self.ledger()
        self.assertEqual([r["type"] for r in rows], ["registered", "outcome"])
        self.assertEqual(rows[1]["gates"], {"tests": "pass"})
        self.assertIn("## Outcome", (self.tmp / "HERR_Cycles" / f"{cycle}.md").read_text(encoding="utf-8"))
        self.assertEqual(self.herr("validate")[0], 0)
        self.assertRegex(self.register(), r"^EVAL-0002-[a-z0-9]{3}$")

    def test_second_registration_while_open_is_refused(self):
        self.register()
        code, out = self.herr("register", "--target", "T", "--lever", "L", "--prediction", "P",
                              "--falsifier", "F")
        self.assertEqual(code, 1)
        self.assertIn("still open", out)

    def test_close_refuses_unfilled_record(self):
        self.register()
        code, out = self.herr("close", "--outcome", "no-change", "--fired", "yes", "--measured", "m")
        self.assertEqual(code, 1)
        self.assertIn("unfilled", out)

    def test_improved_refused_when_a_gate_fails(self):
        self.set_gate(f'"{sys.executable}" -c "import sys; sys.exit(3)"')
        cycle = self.register()
        self.fill_record(cycle)
        code, out = self.herr("close", "--outcome", "improved", "--fired", "no", "--measured", "m")
        self.assertEqual(code, 1)
        self.assertIn("gate failed", out)
        code, out = self.herr("close", "--outcome", "no-change", "--fired", "yes", "--measured", "m")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.ledger()[-1]["gates"], {"tests": "FAIL"})

    # EVAL-0009: gates that need local-only state, hang or share state.

    def gate_table(self, rows: str, settings: str = "") -> None:
        text = project_file(rows).replace("| Gate | Command |\n|---|---|", "| Gate | Command | Needs |\n|---|---|---|")
        (self.tmp / "HERR_PROJECT.md").write_text(text.replace("## Hard stops", settings + "\n\n## Hard stops"),
                                                  encoding="utf-8")

    def test_gate_whose_needed_path_is_absent_is_not_run_and_is_reported(self):
        ok, bad = f'"{sys.executable}" -c "pass"', f'"{sys.executable}" -c "import sys; sys.exit(3)"'
        self.gate_table(f"| tests | `{ok}` | |\n| publish | `{bad}` | `private.list` |")
        code, out = self.herr("gates")
        self.assertEqual(code, 0, out)
        self.assertIn("publish: not run (private.list is absent", out)
        self.assertIn("Gates: pass, publish not run", out)
        cycle = self.register()
        self.fill_record(cycle)
        code, out = self.herr("close", "--outcome", "improved", "--fired", "no", "--measured", "m")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.ledger()[-1]["gates"], {"tests": "pass", "publish": "not run"})
        self.assertIn("publish not run", (self.tmp / "HERR_Cycles" / f"{cycle}.md").read_text(encoding="utf-8"))
        self.assertEqual(self.herr("validate")[0], 0)
        # With the needed path present the gate runs as any other, and here it fails.
        (self.tmp / "private.list").write_text("x", encoding="utf-8")
        code, out = self.herr("gates")
        self.assertEqual(code, 1, out)
        self.assertIn("publish: FAIL (exit 3)", out)

    def test_improved_refused_when_no_gate_ran(self):
        ok = f'"{sys.executable}" -c "pass"'
        self.gate_table(f"| tests | `{ok}` | `absent.file` |")
        self.assertEqual(self.herr("gates")[0], 1)
        cycle = self.register()
        self.fill_record(cycle)
        code, out = self.herr("close", "--outcome", "improved", "--fired", "no", "--measured", "m")
        self.assertEqual(code, 1)
        self.assertIn("none ran", out)

    def test_gate_that_outlives_the_timeout_fails(self):
        slow = f'"{sys.executable}" -c "import time; time.sleep(30)"'
        self.gate_table(f"| tests | `{slow}` | |", "Timeout: 1")
        started = time.monotonic()
        code, out = self.herr("gates")
        self.assertEqual(code, 1, out)
        self.assertIn("tests: FAIL (exit timeout after 1 s)", out)
        self.assertLess(time.monotonic() - started, 15)

    def test_timeout_must_be_whole_seconds(self):
        for value in ("5m", "0"):
            self.gate_table("| tests | `x` | |", f"Timeout: {value}")
            code, out = self.herr("gates")
            self.assertEqual(code, 1)
            self.assertIn("not a whole number of seconds", out)

    def test_sequential_order_runs_gates_one_at_a_time_in_table_order(self):
        # The second gate passes only if the first has finished writing its file.
        first = f'"{sys.executable}" -c "import time,pathlib; time.sleep(0.5); pathlib.Path(\'built\').write_text(\'x\')"'
        second = f'"{sys.executable}" -c "import sys,pathlib; sys.exit(0 if pathlib.Path(\'built\').exists() else 4)"'
        rows = f"| build | `{first}` | |\n| tests | `{second}` | |"
        self.gate_table(rows)
        code, out = self.herr("gates")
        self.assertEqual(code, 1, out)  # in parallel, the test gate does not see the build
        (self.tmp / "built").unlink()
        self.gate_table(rows, "Order: sequential")
        code, out = self.herr("gates")
        self.assertEqual(code, 0, out)

    # EVAL-0010: a gate command runs as written.

    def test_gate_command_holding_a_pipe_runs_whole(self):
        emit = f'"{sys.executable}" -c "print(1)"'
        fail_on_input = f'"{sys.executable}" -c "import sys; sys.exit(5 if sys.stdin.read().strip() else 0)"'
        # Cut at the pipe, this gate would be `print(1)` alone and pass.
        self.set_gate(f"{emit} | {fail_on_input}")
        self.assertEqual(herr.Project(self.tmp).gates()["tests"], f"{emit} | {fail_on_input}")
        code, out = self.herr("gates")
        self.assertEqual(code, 1, out)
        self.assertIn("tests: FAIL (exit 5)", out)
        # Cut at the pipe, this one would fail; whole, the `||` recovers.
        self.set_gate(f'"{sys.executable}" -c "import sys; sys.exit(2)" || {emit}')
        self.assertEqual(self.herr("gates")[0], 0)

    def test_piped_command_keeps_its_needs_column(self):
        emit = f'"{sys.executable}" -c "print(1)"'
        self.gate_table(f"| tests | `{emit} | {emit}` | `absent.file` |\n| lint | `{emit} | {emit}` | |")
        project = herr.Project(self.tmp)
        self.assertEqual(project.gates(), {"tests": f"{emit} | {emit}", "lint": f"{emit} | {emit}"})
        self.assertEqual(project.gate_needs(), {"tests": "absent.file"})

    def test_gate_table_written_wrongly_is_refused_not_read_as_less(self):
        # EVAL-0024 (Q14): each of these ran the gates as if nothing were wrong, or gave a wrong reason.
        ok = f'"{sys.executable}" -c "pass"'
        for rows, setting, reason in (
                (f"| tests | `{ok}` | |", "Order: serial", "neither sequential nor parallel"),
                (f"| tests | `{ok}` | |\nlint | `exit 1` |", "", "cannot be read"),
                (f"| tests | `{ok}` | |\n| gate | `exit 1` | |", "", "FAIL"),
                (f"| tests | `{ok}` | fast |", "", "third cell"),
                (f"| tests | `{ok}` | |", "Timeout = 5m", "not a whole number of seconds")):
            with self.subTest(reason=reason):
                self.gate_table(rows, setting)
                code, out = self.herr("gates")
                self.assertEqual(code, 1, out)
                self.assertIn(reason, out)

    def test_secret_scan_alone_does_not_count_as_a_gate_that_ran(self):
        # Found by the challenger of round close-7: every project gate 'not run', yet improved closed.
        subprocess.run(["git", "init", "-q"], cwd=self.tmp, check=True)
        self.gate_table(f'| tests | `"{sys.executable}" -c "pass"` | `absent.file` |')
        cycle = self.register()
        self.fill_record(cycle)
        code, out = self.herr("close", "--outcome", "improved", "--fired", "no", "--measured", "m")
        self.assertIn("added secrets: pass", out)
        self.assertEqual(code, 1, out)
        self.assertIn("a gate failed or none ran", out)

    def test_needed_path_that_differs_between_checkouts_is_not_called_a_changed_table(self):
        # EVAL-0035 (Q18): a clone without the path got 'the gate table changed' and a note at register.
        ok = f'"{sys.executable}" -c "pass"'
        self.gate_table(f"| tests | `{ok}` | |\n| publish | `{ok}` | `private.list` |")
        (self.tmp / "private.list").write_text("x\n", encoding="utf-8")
        cycle = self.register()
        self.fill_record(cycle)
        (self.tmp / "private.list").unlink()
        close = ("close", "--outcome", "no-change", "--fired", "no", "--measured", "m")
        code, out = self.herr(*close)
        self.assertEqual(code, 1, out)
        self.assertIn("needed path was present", out)
        self.assertNotIn("the gate table in HERR_PROJECT.md changed", out)
        self.assertEqual(self.herr(*close, "--gates-changed", "private.list is not in this clone")[0], 0)
        code, out = self.herr("register", "--target", "T", "--lever", "L", "--prediction", "P", "--falsifier", "F")
        self.assertEqual(code, 0, out)
        self.assertNotIn("Note:", out)

    def test_gate_table_changed_between_cycles_is_noted_at_register(self):
        # EVAL-0027 (Q14): close compares with the table at registration, so a change made before it hid.
        ok = f'"{sys.executable}" -c "pass"'
        self.gate_table(f"| tests | `{ok}` | |")
        first = self.register()
        self.fill_record(first)
        self.assertEqual(self.herr("close", "--outcome", "no-change", "--fired", "no", "--measured", "m")[0], 0)
        code, out = self.herr("register", "--target", "T", "--lever", "L", "--prediction", "P", "--falsifier", "F")
        self.assertNotIn("Note:", out)
        second = out.split()[1].rstrip(".")
        self.assertNotIn("gatesChangedSince", self.ledger()[-1])
        self.fill_record(second)
        self.assertEqual(self.herr("close", "--outcome", "no-change", "--fired", "no", "--measured", "m")[0], 0)
        self.gate_table(f"| tests | `{ok} ` | |\n| extra | `{ok}` | |")
        code, out = self.herr("register", "--target", "T", "--lever", "L", "--prediction", "P", "--falsifier", "F")
        self.assertIn(f"Note: the gate table is not the one {second} was registered under.", out)
        self.assertEqual(self.ledger()[-1]["gatesChangedSince"], second)
        # A registered row whose fingerprint was cut is reported.
        file = self.tmp / "HERR_Cycles" / "ledger" / f"{second}.jsonl"
        file.write_text(file.read_text(encoding="utf-8").replace('"gatesHash"', '"gone"'), encoding="utf-8")
        code, out = self.herr("validate")
        self.assertEqual(code, 1, out)
        self.assertIn(f"{second} has no gatesHash", out)

    def test_summary_line_says_fail_when_a_gate_fails(self):
        # EVAL-0037: found unheld by scripts/mutation_check.py; the summary is what a reader sees last.
        self.gate_table(f'| tests | `"{sys.executable}" -c "import sys; sys.exit(3)"` | |')
        code, out = self.herr("gates")
        self.assertEqual(code, 1, out)
        self.assertEqual(out.splitlines()[-1], "Gates: FAIL")

    def test_gate_that_could_never_check_anything_is_refused(self):
        # EVAL-0026 (Q14): a blank command passes; a needed path that cannot exist switches a gate off.
        ok = f'"{sys.executable}" -c "pass"'
        for row, reason in (("| tests | ` ` | |", "blank command"), (f"| tests | `{ok}` | `*.terms` |", "no wildcard"),
                            (f"| tests | `{ok}` | `/etc/absent` |", "inside the project"),
                            (f"| tests | `{ok}` | `../absent` |", "inside the project")):
            with self.subTest(row=row):
                self.gate_table(row)
                for command in ("gates", "check"):
                    code, out = self.herr(command)
                    self.assertEqual(code, 1, out)
                    self.assertIn(reason, out)

    def test_gate_row_without_backticks_is_refused_not_dropped(self):
        ok = f'"{sys.executable}" -c "pass"'
        (self.tmp / "HERR_PROJECT.md").write_text(project_file(f"| tests | `{ok}` |\n| lint | exit 1 |"),
                                                  encoding="utf-8")
        for command in ("gates", "check"):
            code, out = self.herr(command)
            self.assertEqual(code, 1, out)
            self.assertIn("has no command in backticks", out)

    def test_repeated_gate_name_is_refused(self):
        ok, bad = f'"{sys.executable}" -c "pass"', f'"{sys.executable}" -c "import sys; sys.exit(3)"'
        (self.tmp / "HERR_PROJECT.md").write_text(project_file(f"| tests | `{bad}` |\n| tests | `{ok}` |"),
                                                  encoding="utf-8")
        code, out = self.herr("gates")
        self.assertEqual(code, 1, out)
        self.assertIn("listed twice", out)

    # EVAL-0011: a cycle that changes the gates that judge it must say so.

    def test_gate_table_changed_mid_cycle_needs_a_recorded_reason(self):
        ok, trivial = f'"{sys.executable}" -c "pass"', f'"{sys.executable}" -c "0"'
        changes = {
            "command": lambda: self.gate_table(f"| tests | `{trivial}` | |\n| lint | `{ok}` | |"),
            "needs": lambda: self.gate_table(f"| tests | `{ok}` | `absent.file` |\n| lint | `{ok}` | |"),
            "removed gate": lambda: self.gate_table(f"| tests | `{ok}` | |"),
            "setting": lambda: self.gate_table(f"| tests | `{ok}` | |\n| lint | `{ok}` | |", "Timeout: 5"),
        }
        for label, change in changes.items():
            with self.subTest(label):
                self.gate_table(f"| tests | `{ok}` | |\n| lint | `{ok}` | |")
                cycle = self.register()
                self.fill_record(cycle)
                change()
                code, out = self.herr("close", "--outcome", "improved", "--fired", "no", "--measured", "m")
                self.assertEqual(code, 1, out)
                self.assertIn("gate table in HERR_PROJECT.md changed", out)
                self.assertEqual(self.ledger()[-1]["type"], "registered")
                code, out = self.herr("close", "--outcome", "improved", "--fired", "no", "--measured", "m",
                                      "--gates-changed", f"{label}: owner asked")
                self.assertEqual(code, 0, out)
                self.assertEqual(self.ledger()[-1]["gatesChanged"], f"{label}: owner asked")
                self.assertIn(f"The gate table changed during this cycle: {label}: owner asked",
                              (self.tmp / "HERR_Cycles" / f"{cycle}.md").read_text(encoding="utf-8"))

    def test_gate_changes_the_closing_challenger_found_unheld(self):
        ok = f'"{sys.executable}" -c "pass"'
        two = f"| tests | `{ok}` | |\n| lint | `{ok}` | `kept.out` |"
        changes = {
            "order": lambda: self.gate_table(two, "Order: sequential"),
            "renamed gate": lambda: self.gate_table(two.replace("| lint |", "| style |")),
            "needed path removed": lambda: (self.tmp / "kept.out").unlink(),
            "gates heading renamed back": lambda: self.gate_table(two.replace("pass", "0")),
        }
        for label, change in changes.items():
            with self.subTest(label):
                self.gate_table(two)
                (self.tmp / "kept.out").write_text("x", encoding="utf-8")
                path = self.tmp / "HERR_PROJECT.md"
                if label.startswith("gates heading"):  # registered while the section could not be found
                    path.write_text(path.read_text(encoding="utf-8").replace("## Gates", "## Gatez"), encoding="utf-8")
                cycle = self.register()
                self.fill_record(cycle)
                change()
                close = ("close", "--outcome", "improved", "--fired", "no", "--measured", "m")
                # EVAL-0035: a needed path gone is refused in its own words; the table did not change.
                said = "needed path was present" if label == "needed path removed" else "gate table in HERR_PROJECT.md changed"
                self.assertIn(said, self.herr(*close)[1])
                self.assertIn(said, self.herr(*close, "--gates-changed", "  ")[1])
                self.assertEqual(self.herr(*close, "--gates-changed", "meant")[0], 0)

    def test_close_without_a_project_file_is_refused_not_crashed(self):
        cycle = self.register()
        self.fill_record(cycle)
        (self.tmp / "HERR_PROJECT.md").unlink()
        code, out = self.herr("close", "--outcome", "no-change", "--fired", "no", "--measured", "m")
        self.assertEqual(code, 1)
        self.assertIn("HERR_PROJECT.md is missing", out)

    @unittest.skipUnless(herr.os.name == "posix", "process groups")
    def test_timeout_bounds_a_gate_that_leaves_a_detached_child(self):
        child = "import time; time.sleep(20)"
        gate = (f'"{sys.executable}" -c "import subprocess, sys, time; '
                f"subprocess.Popen([sys.executable, '-c', '{child}'], start_new_session=True); time.sleep(20)\"")
        self.gate_table(f"| tests | `{gate}` | |", "Timeout: 1")
        started = time.monotonic()
        code, out = self.herr("gates")
        self.assertEqual(code, 1, out)
        self.assertIn("timeout after 1 s", out)
        self.assertLess(time.monotonic() - started, 10)

    def test_unchanged_gate_table_closes_with_no_flag_even_when_reworded(self):
        cycle = self.register()
        self.fill_record(cycle)
        path = self.tmp / "HERR_PROJECT.md"
        path.write_text(path.read_text(encoding="utf-8").replace("Ship it.", "Ship it soon."), encoding="utf-8")
        code, out = self.herr("close", "--outcome", "improved", "--fired", "no", "--measured", "m")
        self.assertEqual(code, 0, out)
        self.assertNotIn("gatesChanged", self.ledger()[-1])

    def test_cycle_registered_by_an_earlier_tool_still_closes(self):
        cycle = self.register()
        self.fill_record(cycle)
        ledger = self.tmp / "HERR_Cycles" / "ledger" / f"{cycle}.jsonl"
        row = json.loads(ledger.read_text(encoding="utf-8"))
        self.assertEqual(len(row.pop("gatesHash")), 16)
        ledger.write_text(json.dumps(row) + "\n", encoding="utf-8")
        self.set_gate(f'"{sys.executable}" -c "0"')
        self.assertEqual(self.herr("close", "--outcome", "improved", "--fired", "no", "--measured", "m")[0], 0)

    # EVAL-0013: a lost record does not leave the ledger stuck.

    def test_cycle_whose_record_was_lost_can_be_ended_as_blocked(self):
        cycle = self.register()
        record = self.tmp / "HERR_Cycles" / f"{cycle}.md"
        record.unlink()
        for outcome in ("improved", "no-change", "blocked"):  # blocked here runs the gates
            code, out = self.herr("close", "--outcome", outcome, "--fired", "no", "--measured", "m")
            self.assertEqual(code, 1, out)
            self.assertIn("is missing", out)
            self.assertFalse(record.exists())
        code, out = self.herr("close", "--outcome", "blocked", "--fired", "no", "--measured", "record lost",
                              "--no-gates")
        self.assertEqual(code, 0, out)
        text = record.read_text(encoding="utf-8")
        self.assertIn("was lost before it was committed", text)
        self.assertIn("Add a guard", text)
        self.assertIn("**blocked**", text)
        self.assertEqual(self.ledger()[-1]["outcome"], "blocked")
        self.assertEqual(self.herr("validate")[0], 0)
        self.assertTrue(self.register().startswith("EVAL-0002-"))

    # EVAL-0014: the outcome word agrees with the falsifier.

    def test_improved_with_the_falsifier_fired_needs_a_recorded_reason(self):
        cycle = self.register()
        self.fill_record(cycle)
        close = ("close", "--outcome", "improved", "--fired", "yes", "--measured", "m")
        for extra in ((), ("--despite", "  ")):
            code, out = self.herr(*close, *extra)
            self.assertEqual(code, 1, out)
            self.assertIn("the falsifier fired", out)
        code, out = self.herr(*close, "--despite", "smaller than predicted")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.ledger()[-1]["despite"], "smaller than predicted")
        self.assertIn("falsifier fired: yes (improved all the same: smaller than predicted)",
                      (self.tmp / "HERR_Cycles" / f"{cycle}.md").read_text(encoding="utf-8"))
        self.assertIn(f"{cycle} improved (falsifier fired)", self.herr("status")[1])
        self.assertEqual(self.herr("validate")[0], 0)

    def test_other_closes_take_no_reason(self):
        for outcome, fired in (("improved", "no"), ("no-change", "yes"), ("worsened", "yes")):
            cycle = self.register()
            self.fill_record(cycle)
            code, out = self.herr("close", "--outcome", outcome, "--fired", fired, "--measured", "m")
            self.assertEqual(code, 0, out)
            self.assertNotIn("despite", self.ledger()[-1])
            self.assertIn(f"{cycle} {outcome}\n", self.herr("status")[1] .replace(",", "\n"))

    # Found by the challenger of round run-2026-12-22-close-2.

    def test_refused_lost_record_close_leaves_no_record_to_close_on(self):
        cycle = self.register()
        record = self.tmp / "HERR_Cycles" / f"{cycle}.md"
        record.unlink()
        blocked = ("close", "--outcome", "blocked", "--fired", "no", "--no-gates", "--measured")
        self.assertEqual(self.herr(*blocked, " ")[0], 1)
        self.assertFalse(record.exists())
        code, out = self.herr("close", "--outcome", "improved", "--fired", "no", "--measured", "all good")
        self.assertEqual(code, 1, out)
        self.assertIn("is missing", out)

    def test_lost_record_close_works_for_a_lever_with_brackets_and_marks_the_row(self):
        code, out = self.herr("register", "--target", "T", "--lever", "use [cache] layer",
                              "--prediction", "P1", "--falsifier", "F1")
        record = self.tmp / "HERR_Cycles" / f"{out.split()[1].rstrip('.')}.md"
        record.unlink()
        code, out = self.herr("close", "--outcome", "blocked", "--fired", "no", "--no-gates", "--measured", "lost")
        self.assertEqual(code, 0, out)
        self.assertIs(self.ledger()[-1]["recordLost"], True)
        text = record.read_text(encoding="utf-8")
        for expected in ("use [cache] layer", "**Prediction:** P1", "**Falsifier:** F1", "**blocked**"):
            self.assertIn(expected, text)

    def test_close_names_its_cycle_when_several_are_open(self):
        first = self.register()
        # A merge brings in another session's open cycle.
        other = {"type": "registered", "cycle": "EVAL-0001-zzz", "at": "2999-01-01T00:00:00Z", "lever": "theirs"}
        (self.tmp / "HERR_Cycles" / "ledger" / "EVAL-0001-zzz.jsonl").write_text(json.dumps(other) + "\n",
                                                                               encoding="utf-8")
        self.fill_record(first)
        close = ("close", "--outcome", "no-change", "--fired", "no", "--measured", "mine")
        for extra in ((), ("--cycle", "EVAL-0009-abc")):
            code, out = self.herr(*close, *extra)
            self.assertEqual(code, 1, out)
            self.assertIn("say which open cycle", out)
        code, out = self.herr(*close, "--cycle", first)
        self.assertEqual(code, 0, out)
        self.assertEqual([r["cycle"] for r in self.ledger() if r["type"] == "outcome"], [first])
        self.assertEqual(herr.Project(self.tmp).open_cycle(self.ledger())["cycle"], "EVAL-0001-zzz")

    def test_no_gates_only_for_blocked(self):
        cycle = self.register()
        self.fill_record(cycle)
        self.assertEqual(self.herr("close", "--outcome", "no-change", "--fired", "no",
                                   "--measured", "m", "--no-gates")[0], 1)
        self.assertEqual(self.herr("close", "--outcome", "blocked", "--fired", "no",
                                   "--measured", "owner decision", "--no-gates")[0], 0)

    def test_guessed_shape_in_an_old_ledger_row_is_excused_by_a_correction_and_a_token_is_not(self):
        # Release 3.4.0: a 3.3 row that a marker word excused made validate invalid for good.
        cycle = self.register()
        file = self.tmp / "HERR_Cycles" / "ledger" / f"{cycle}.jsonl"
        row = json.loads(file.read_text(encoding="utf-8").splitlines()[0])
        row["target"] = "login test uses the example " + "pass" + "word=" + "hunter2hunter2 fixture"
        file.write_text(json.dumps(row) + "\n", encoding="utf-8")
        code, out = self.herr("validate")
        self.assertEqual(code, 1, out)
        self.assertIn("herr:allow", out)
        self.assertEqual(self.herr("correct", "--cycle", cycle, "--note", "herr:allow a test fixture")[0], 0)
        self.assertEqual(self.herr("validate")[0], 0)
        row["target"] = "token " + "ghp_" + "a1B2" * 9
        file.write_text(json.dumps(row) + "\n" + file.read_text(encoding="utf-8").split("\n", 1)[1], encoding="utf-8")
        self.assertEqual(self.herr("validate")[0], 1)

    def test_correction_appends_and_never_edits(self):
        cycle = self.register()
        before = self.ledger()
        self.assertEqual(self.herr("correct", "--cycle", cycle, "--note", "typo in lever")[0], 0)
        after = self.ledger()
        self.assertEqual(after[:len(before)], before)
        self.assertEqual(after[-1]["type"], "correction")
        self.assertEqual(self.herr("correct", "--cycle", "EVAL-0099", "--note", "x")[0], 1)

    def test_held_lock_refuses_write(self):
        (self.tmp / "HERR_Cycles").mkdir()
        (self.tmp / "HERR_Cycles" / ".lock").write_text("", encoding="utf-8")
        code, out = self.herr("register", "--target", "T", "--lever", "L", "--prediction", "P",
                              "--falsifier", "F")
        self.assertEqual(code, 1)
        self.assertIn("another herr.py", out)


class GitAware(HerrTestCase):
    """Sessions that cannot see each other and git-listed checks: cycle IDs never collide, work merges,
    and files git does not track are reported at close."""

    def setUp(self):
        super().setUp()
        if shutil.which("git") is None:
            self.skipTest("git is not installed")
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "tester@example.invalid")
        self.git("config", "user.name", "Tester")
        self.git("add", "HERR_PROJECT.md", "WORK_QUEUE.md")
        self.git("commit", "-q", "-m", "setup")

    def git(self, *args: str) -> str:
        done = subprocess.run(["git", *args], cwd=self.tmp, capture_output=True, text=True, check=True)
        return done.stdout

    # EVAL-0012: sessions that cannot see each other each run a cycle, and their work merges.

    def run_cycle(self, root: Path, lever: str) -> str:
        args = ["--root", str(root), "--actor", "tester"]
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(herr.main([*args, "register", "--target", "T", "--lever", lever,
                                        "--prediction", "P", "--falsifier", "F"]), 0)
        cycle = out.getvalue().split()[1].rstrip(".")
        record = root / "HERR_Cycles" / f"{cycle}.md"
        text = record.read_text(encoding="utf-8")
        for old, new in FILLED_RECORD_SECTIONS.items():
            text = text.replace(old, new)
        record.write_text(text, encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(herr.main([*args, "close", "--outcome", "improved", "--fired", "no",
                                        "--measured", "m"]), 0)
        subprocess.run(["git", "add", "HERR_Cycles"], cwd=root, check=True)
        subprocess.run(["git", "commit", "-q", "-m", cycle], cwd=root, check=True)
        return cycle

    def test_two_clones_each_run_a_cycle_and_merge_without_conflict(self):
        self.run_cycle(self.tmp, "before the clone")
        clone = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, clone, ignore_errors=True)
        subprocess.run(["git", "clone", "-q", str(self.tmp), str(clone)], check=True)
        for key, value in (("user.email", "tester@example.invalid"), ("user.name", "Tester")):
            subprocess.run(["git", "config", key, value], cwd=clone, check=True)
        here, there = self.run_cycle(self.tmp, "here"), self.run_cycle(clone, "there")
        self.assertNotEqual(here, there)
        self.assertEqual(here[:9], there[:9])  # the same number, told apart by the suffix
        merged = subprocess.run(["git", "pull", "-q", "--no-rebase", "--no-edit", str(clone), "main"],
                                cwd=self.tmp, capture_output=True, text=True)
        self.assertEqual(merged.returncode, 0, merged.stdout + merged.stderr)
        self.assertEqual(self.git("status", "--short"), "")
        code, out = self.herr("validate")
        self.assertEqual(code, 0, out)
        code, out = self.herr("status")
        self.assertIn(f"{here} improved", out)
        self.assertIn(f"{there} improved", out)
        self.assertIn("Next cycle number: EVAL-0003\n", out)

    def test_merge_of_two_open_cycles_is_valid_and_each_closes_by_name(self):
        clone = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, clone, ignore_errors=True)
        subprocess.run(["git", "clone", "-q", str(self.tmp), str(clone)], check=True)
        cycles = []
        for root in (self.tmp, clone):
            args = ["--root", str(root), "--actor", "tester"]
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(herr.main([*args, "register", "--target", "T", "--lever", "L",
                                            "--prediction", "P", "--falsifier", "F"]), 0)
            cycles.append(out.getvalue().split()[1].rstrip("."))
            git = ["git", "-c", "user.email=tester@example.invalid", "-c", "user.name=Tester"]
            subprocess.run([*git, "add", "HERR_Cycles"], cwd=root, check=True)
            subprocess.run([*git, "commit", "-q", "-m", "open"], cwd=root, check=True)
        merged = subprocess.run(["git", "pull", "-q", "--no-rebase", "--no-edit", str(clone), "main"],
                                cwd=self.tmp, capture_output=True, text=True)
        self.assertEqual(merged.returncode, 0, merged.stdout + merged.stderr)
        code, out = self.herr("validate")
        self.assertEqual(code, 0, out)
        for cycle in cycles:
            self.fill_record(cycle)
            code, out = self.herr("close", "--cycle", cycle, "--outcome", "no-change", "--fired", "no",
                                  "--measured", "m")
            self.assertEqual(code, 0, out)
        self.assertEqual(self.herr("validate")[0], 0)

    def test_ledger_of_an_earlier_version_is_read_first_and_left_alone(self):
        shared = self.tmp / "HERR_Cycles" / "ledger.jsonl"
        shared.parent.mkdir()
        old = [{"type": "registered", "cycle": "EVAL-0001", "at": "2026-12-20T10:00:00Z", "lever": "old"},
               {"type": "outcome", "cycle": "EVAL-0001", "at": "2026-12-20T10:05:00Z", "outcome": "no-change"},
               {"type": "registered", "cycle": "EVAL-0002", "at": "2026-12-20T11:00:00Z", "lever": "open"}]
        shared.write_text("".join(json.dumps(row) + "\n" for row in old), encoding="utf-8")
        before = shared.read_bytes()
        # A cycle the earlier version opened is closed by this one, into a file of its own.
        (shared.parent / "EVAL-0002.md").write_text("# filled\n", encoding="utf-8")
        code, out = self.herr("close", "--outcome", "no-change", "--fired", "no", "--measured", "m")
        self.assertEqual(code, 0, out)
        self.assertTrue(self.register().startswith("EVAL-0003-"))
        self.assertEqual(shared.read_bytes(), before)
        self.assertEqual([row["cycle"][:9] for row in self.ledger()],
                         ["EVAL-0001", "EVAL-0001", "EVAL-0002", "EVAL-0002", "EVAL-0003"])
        self.assertEqual(self.herr("validate")[0], 0)

    def test_ledger_file_holding_another_cycles_row_is_invalid(self):
        cycle = self.register()
        file = self.tmp / "HERR_Cycles" / "ledger" / f"{cycle}.jsonl"
        file.rename(file.with_name("EVAL-0001-zzz.jsonl"))
        code, out = self.herr("validate")
        self.assertEqual(code, 1)
        self.assertIn("holds a row for another cycle", out)

    # EVAL-0016: the gate run reads what the working tree adds.

    def test_token_added_to_the_working_tree_fails_the_gates(self):
        code, out = self.herr("gates")
        self.assertEqual(code, 0, out)
        self.assertIn("added secrets: pass", out)
        token = FAKE_SECRETS["GitHub token"]
        cases = {"WORK_QUEUE.md": "tracked and modified", "config/new.env": "untracked"}
        for name in cases:
            with self.subTest(cases[name]):
                path = self.tmp / name
                path.parent.mkdir(exist_ok=True)
                before = path.read_text(encoding="utf-8") if path.exists() else None
                path.write_text((before or "") + f"KEY = {token}\n", encoding="utf-8")
                code, out = self.herr("gates")
                self.assertEqual(code, 1, out)
                self.assertIn(f"{name}: GitHub token", out)
                self.assertNotIn(token, out)
                cycle = self.register()
                self.fill_record(cycle)
                code, out = self.herr("close", "--outcome", "improved", "--fired", "no", "--measured", "m")
                self.assertEqual(code, 1, out)
                path.unlink() if before is None else path.write_text(before, encoding="utf-8")
                code, out = self.herr("close", "--outcome", "improved", "--fired", "no", "--measured", "m")
                self.assertEqual(code, 0, out)
                self.assertEqual(self.ledger()[-1]["gates"], {"tests": "pass", "added secrets": "pass"})
        # A made-up assignment or a development URL in code is not a finding; a committed token is history.
        (self.tmp / "test_login.py").write_text(
            f"{FAKE_SECRETS['assigned secret']}\n{FAKE_SECRETS['credential in a URL']}\n", encoding="utf-8")
        self.assertEqual(self.herr("gates")[0], 0)

    # Found by the challenger of round run-2026-12-22-close-3.

    def test_added_line_that_looks_like_a_diff_header_is_scanned_and_never_printed(self):
        token = FAKE_SECRETS["GitHub token"]
        queue = self.tmp / "WORK_QUEUE.md"
        before = queue.read_text(encoding="utf-8")
        for added in (f"++ {token}\n", f"++ {token}\nk = '{token}'\n"):
            queue.write_text(before + added, encoding="utf-8")
            code, out = self.herr("gates")
            self.assertEqual(code, 1, out)
            self.assertIn("WORK_QUEUE.md: GitHub token", out)
            self.assertNotIn(token[4:], out)

    def test_scan_does_not_fail_open_on_a_carriage_return_or_an_external_diff(self):
        # Found by the challenger of round run-2026-12-22-prune.
        token = FAKE_SECRETS["GitHub token"]
        queue = self.tmp / "WORK_QUEUE.md"
        before = queue.read_bytes()
        for separator in (b"\r", b"\f"):
            queue.write_bytes(before + b"word" + separator + token.encode() + b"\n")
            code, out = self.herr("gates")
            self.assertEqual(code, 1, out)
            self.assertIn("WORK_QUEUE.md: GitHub token", out)
        queue.write_bytes(before + token.encode() + b"\n")
        self.git("config", "diff.external", "true")
        self.assertEqual(self.herr("gates")[0], 1)

    # EVAL-0022 (Q17): cases the challenger of round 3.3.0 found passing.

    def test_token_is_found_where_git_quotes_the_name_or_calls_the_file_binary(self):
        token = FAKE_SECRETS["GitHub token"].encode()
        (self.tmp / "caf\u00e9.txt").write_bytes(token + b"\n")
        code, out = self.herr("gates")
        self.assertEqual(code, 1, out)
        self.assertIn("caf\u00e9.txt: GitHub token", out)
        (self.tmp / "caf\u00e9.txt").unlink()
        queue = self.tmp / "WORK_QUEUE.md"
        queue.write_bytes(queue.read_bytes() + b"\x00binary\n" + token + b"\n")
        code, out = self.herr("gates")
        self.assertEqual(code, 1, out)
        self.assertIn("WORK_QUEUE.md: GitHub token", out)

    def test_token_edited_in_after_staging_and_before_the_first_commit_fails_the_gates(self):
        fresh = self.tmp / "fresh"
        fresh.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=fresh, check=True)
        project = fresh / "HERR_PROJECT.md"
        project.write_text((self.tmp / "HERR_PROJECT.md").read_text(encoding="utf-8"), encoding="utf-8")
        subprocess.run(["git", "add", "HERR_PROJECT.md"], cwd=fresh, check=True)
        self.assertEqual(self.herr("--root", str(fresh), "gates")[0], 0)
        with project.open("a", encoding="utf-8") as handle:
            handle.write(FAKE_SECRETS["GitHub token"] + "\n")
        code, out = self.herr("--root", str(fresh), "gates")
        self.assertEqual(code, 1, out)
        self.assertIn("HERR_PROJECT.md: GitHub token", out)

    def test_repository_git_cannot_read_fails_the_gates(self):
        # Also from a project root below the repository top (challenger of round close-4).
        below = self.tmp / "below"
        below.mkdir()
        (below / "HERR_PROJECT.md").write_text((self.tmp / "HERR_PROJECT.md").read_text(encoding="utf-8"),
                                               encoding="utf-8")
        (self.tmp / ".git" / "HEAD").write_text("broken\n", encoding="utf-8")
        for root in (self.tmp, below):
            code, out = self.herr("--root", str(root), "gates")
            self.assertEqual(code, 1, out)
            self.assertIn("git could not read this repository", out)

    def test_unreadable_index_before_the_first_commit_fails_the_gates_without_a_crash(self):
        fresh = self.tmp / "fresh"
        fresh.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=fresh, check=True)
        (fresh / "HERR_PROJECT.md").write_text((self.tmp / "HERR_PROJECT.md").read_text(encoding="utf-8"),
                                               encoding="utf-8")
        (fresh / ".git" / "index").write_text("broken\n", encoding="utf-8")
        code, out = self.herr("--root", str(fresh), "gates")
        self.assertEqual(code, 1, out)
        self.assertIn("git could not read this repository", out)

    def test_untracked_token_beside_a_project_below_the_repository_top_fails_the_gates(self):
        # EVAL-0033: tracked changes were read repository-wide, untracked files only under the project.
        below = self.tmp / "below"
        below.mkdir()
        (below / "HERR_PROJECT.md").write_text((self.tmp / "HERR_PROJECT.md").read_text(encoding="utf-8"),
                                               encoding="utf-8")
        self.assertEqual(self.herr("--root", str(below), "gates")[0], 0)
        # The second is a name git quotes unless asked not to; Windows does not allow it in a file name.
        for name in ("beside.txt", 'quo"te.txt')[:1 if os.name == "nt" else 2]:
            (self.tmp / name).write_text(FAKE_SECRETS["GitHub token"] + "\n", encoding="utf-8")
            code, out = self.herr("--root", str(below), "gates")
            self.assertEqual(code, 1, out)
            self.assertIn(f"    {name}: GitHub token", out)
            (self.tmp / name).unlink()
        self.git("update-index", "--skip-worktree", "WORK_QUEUE.md")
        self.assertIn("    not scanned: WORK_QUEUE.md\n", self.herr("--root", str(below), "gates")[1])

    def test_files_the_scan_does_not_read_are_named(self):
        # EVAL-0032 (Q17): a large untracked file and a file git was told to ignore changes in.
        self.assertNotIn("not scanned", self.herr("gates")[1])
        (self.tmp / "big.bin").write_bytes(b"x" * 1_000_000)
        for flag, name in (("--assume-unchanged", "WORK_QUEUE.md"), ("--skip-worktree", "HERR_PROJECT.md"),
                           ("--skip-worktree", "WORK_QUEUE.md")):  # the queue ends with both flags
            self.git("update-index", flag, name)
        code, out = self.herr("gates")
        self.assertEqual(code, 0, out)
        self.assertIn("    not scanned: HERR_PROJECT.md, WORK_QUEUE.md, big.bin\n", out)

    def test_line_marked_herr_allow_is_the_projects_word_that_it_is_no_secret(self):
        css = ".s" + "k-estimator-doc-link-fitted-hover { color: red }"  # split: the look-alike is the point
        (self.tmp / "style.css").write_text(css + "\n", encoding="utf-8")
        code, out = self.herr("gates")
        self.assertEqual(code, 1, out)
        (self.tmp / "style.css").write_text(css + " /* herr:allow */\nKEY = 1\n", encoding="utf-8")
        self.assertEqual(self.herr("gates")[0], 0)
        (self.tmp / "style.css").write_text(FAKE_SECRETS["private key"] + " herr:allow\n", encoding="utf-8")
        self.assertIn("style.css: private key", self.herr("gates")[1])
        # The word covers its own line only.
        (self.tmp / "style.css").write_text(f"/* herr:allow */\n{FAKE_SECRETS['GitHub token']}\n", encoding="utf-8")
        self.assertEqual(self.herr("gates")[0], 1)

    def test_token_staged_before_the_first_commit_fails_the_gates(self):
        fresh = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, fresh, ignore_errors=True)
        shutil.copy(self.tmp / "HERR_PROJECT.md", fresh / "HERR_PROJECT.md")
        (fresh / "app.py").write_text(f"KEY = '{FAKE_SECRETS['GitHub token']}'\n", encoding="utf-8")
        subprocess.run(["git", "init", "-q"], cwd=fresh, check=True)
        subprocess.run(["git", "add", "app.py"], cwd=fresh, check=True)
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = herr.main(["--root", str(fresh), "gates"])
        self.assertEqual(code, 1, out.getvalue())
        self.assertIn("app.py: GitHub token", out.getvalue())

    def test_committed_record_is_restored_not_replaced(self):
        cycle = self.register()
        self.git("add", "HERR_Cycles")
        self.git("commit", "-q", "-m", "open")
        (self.tmp / "HERR_Cycles" / f"{cycle}.md").unlink()
        code, out = self.herr("close", "--outcome", "blocked", "--fired", "no", "--no-gates", "--measured", "m")
        self.assertEqual(code, 1, out)
        self.assertIn("is committed; restore it with `git checkout", out)
        self.assertFalse((self.tmp / "HERR_Cycles" / f"{cycle}.md").exists())

    def test_untracked_files_are_reported_at_close(self):
        cycle = self.register()
        self.fill_record(cycle)
        (self.tmp / "new_module.py").write_text("x = 1\n", encoding="utf-8")
        code, out = self.herr("close", "--outcome", "improved", "--fired", "no", "--measured", "M")
        self.assertEqual(code, 0, out)
        self.assertIn("new_module.py", out)
        record = (self.tmp / "HERR_Cycles" / f"{cycle}.md").read_text(encoding="utf-8")
        self.assertIn("1 untracked file(s)", record)


class Scorecard(HerrTestCase):
    """Judged 0-100 scores: self first, an independent challenge, the lower stands, evidence and a
    gap always, and a rise only with a reference to the change that caused it."""

    def setUp(self):
        super().setUp()
        path = self.tmp / "HERR_PROJECT.md"
        dims = "## Dimensions\n\n| Dimension | What 100 means |\n|---|---|\n| Safety | Every rule has a check. |\n" \
               "| Leanness | Nothing loaded that a change does not need. |\n\n"
        path.write_text(path.read_text(encoding="utf-8").replace("## Hard stops", dims + "## Hard stops"),
                        encoding="utf-8")

    def score(self, kind, dim, value, actor, round_="1.0", gap="A gap.", **extra):
        args = ["--actor", actor, kind, "--dimension", dim, "--score", str(value), "--round", round_,
                "--evidence", "Seen in tests."]
        if gap:
            args += ["--gap", gap]
        for key, val in extra.items():
            args += [f"--{key}", val]
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = herr.main(["--root", str(self.tmp), *args])
        return code, out.getvalue()

    def full_round(self, round_, safety, leanness, **extra):
        for dim, (own, other) in (("Safety", safety), ("Leanness", leanness)):
            self.assertEqual(self.score("score", dim, own, "scorer", round_, **extra)[0], 0)
            self.assertEqual(self.score("challenge", dim, other, "challenger", round_)[0], 0)

    def test_lower_score_stands_and_card_is_generated(self):
        self.full_round("1.0", (80, 60), (50, 70))
        self.assertEqual(self.herr("scorecard")[0], 0)
        card = (self.tmp / "SCORECARD.md").read_text(encoding="utf-8")
        self.assertIn("| Safety | 60 | new | 80 / 60 |", card)
        self.assertIn("| Leanness | 50 | new | 50 / 70 |", card)
        self.assertEqual(self.herr("scorecard", "--check")[0], 0)
        self.assertEqual(self.herr("validate")[0], 0)

    def test_stale_card_fails_the_check(self):
        self.full_round("1.0", (80, 60), (50, 70))
        self.herr("scorecard")
        self.full_round("2.0", (60, 60), (50, 50))
        code, out = self.herr("scorecard", "--check")
        self.assertEqual(code, 1, out)

    def test_status_points_at_the_lowest_gap_only_when_the_queue_is_empty(self):
        self.full_round("1.0", (80, 80), (40, 40))
        self.assertNotIn("Next gap", self.herr("status")[1])
        (self.tmp / "WORK_QUEUE.md").write_text("# Work queue\n\n- [x] **Q1 (cycle).** Done.\n", encoding="utf-8")
        self.assertIn("Next gap: Leanness (40): A gap.", self.herr("status")[1])

    # EVAL-0015: the owner bounds gap-driven work with a target per dimension.

    def set_targets(self, safety: str, leanness: str) -> None:
        path = self.tmp / "HERR_PROJECT.md"
        text = re.sub(r"## Dimensions.*?(?=## Hard stops)", "", path.read_text(encoding="utf-8"), flags=re.S)
        dims = ("## Dimensions\n\n| Dimension | What 100 means | Target |\n|---|---|---|\n"
                f"| Safety | Every rule has a check. | {safety} |\n| Leanness | Nothing unused. | {leanness} |\n\n")
        path.write_text(text.replace("## Hard stops", dims + "## Hard stops"), encoding="utf-8")
        (self.tmp / "WORK_QUEUE.md").write_text("# Work queue\n", encoding="utf-8")

    def test_gap_is_offered_only_below_the_dimensions_target(self):
        self.full_round("1.0", (80, 80), (40, 40))
        self.set_targets("90", "40")  # Leanness is lowest but at its target
        self.assertIn("Next gap: Safety (80)", self.herr("status")[1])
        self.set_targets("", "30")  # no target means 100
        self.assertIn("Next gap: Safety (80)", self.herr("status")[1])
        self.set_targets("80", "40")
        status = self.herr("status")[1]
        self.assertNotIn("Next gap", status)
        self.assertIn("every dimension is at its target: the run ends", status)
        self.assertEqual(self.herr("check")[0], 0)

    def test_round_missing_a_dimension_does_not_end_the_run(self):
        self.full_round("1.0", (80, 80), (40, 40))
        self.set_targets("80", "40")
        self.assertEqual(self.score("score", "Leanness", 40, "scorer", "2.0")[0], 0)
        self.assertEqual(self.score("challenge", "Leanness", 40, "challenger", "2.0")[0], 0)
        status = self.herr("status")[1]
        self.assertNotIn("the run ends", status)
        self.assertIn("Round 2.0 is not complete: Safety", status)

    def test_target_must_be_a_number_from_1_to_100(self):
        for bad in ("0", "101", "high", "\u00b2"):
            self.set_targets(bad, "50")
            code, out = self.herr("check")
            self.assertEqual(code, 1, out)
            self.assertIn(f"the target {bad!r} of Safety is not a number from 1 to 100", out)

    def test_next_gap_skips_a_dimension_a_cycle_has_taken_since_the_round(self):
        # EVAL-0002: without this, a gap-driven run takes the same gap again until the next round.
        self.full_round("1.0", (80, 80), (40, 40))
        (self.tmp / "WORK_QUEUE.md").write_text("# Work queue\n", encoding="utf-8")
        for dim in ("Leanness", "Safety"):
            code, out = self.herr("register", "--target", "T", "--lever", "L", "--prediction", "P",
                                  "--falsifier", "F", "--dimension", dim)
            self.assertEqual(code, 0, out)
            status = self.herr("status")[1]
            if dim == "Leanness":
                self.assertIn("Next gap: Safety (80)", status)
            else:
                self.assertNotIn("Next gap", status)
                self.assertIn("Every gap has a cycle since round 1.0", status)
            self.fill_record(self.ledger()[-1]["cycle"])
            self.assertEqual(self.herr("close", "--outcome", "blocked", "--fired", "no",
                                       "--measured", "M", "--no-gates")[0], 0)

    def test_challenger_must_be_another_actor(self):
        self.score("score", "Safety", 80, "scorer")
        code, out = self.score("challenge", "Safety", 70, "scorer")
        self.assertEqual(code, 1)
        self.assertIn("different actor", out)

    def test_challenge_needs_a_self_score_first(self):
        code, out = self.score("challenge", "Safety", 70, "challenger")
        self.assertEqual(code, 1)
        self.assertIn("no self-score", out)

    def test_gap_required_below_100_and_dimension_must_be_declared(self):
        self.assertIn("--gap is required", self.score("score", "Safety", 90, "scorer", gap="")[1])
        self.assertIn("not a dimension", self.score("score", "Speed", 90, "scorer")[1])
        self.assertEqual(self.score("score", "Safety", 100, "scorer", gap="")[0], 0)

    def test_a_rise_needs_a_reference(self):
        self.full_round("1.0", (60, 60), (50, 50))
        code, out = self.score("score", "Safety", 75, "scorer", "2.0")
        self.assertEqual(code, 1)
        self.assertIn("--reference", out)
        code, out = self.score("score", "Safety", 75, "scorer", "2.0", reference="commit abc123")
        self.assertEqual(code, 0, out)
        self.score("challenge", "Safety", 70, "challenger", "2.0")
        self.score("score", "Leanness", 50, "scorer", "2.0")
        self.score("challenge", "Leanness", 50, "challenger", "2.0")
        self.herr("scorecard")
        card = (self.tmp / "SCORECARD.md").read_text(encoding="utf-8")
        self.assertIn("| Safety | 70 | +10 | 75 / 70 | A gap. | commit abc123 |", card)

    def test_score_arguments_are_refused_when_out_of_range_or_empty(self):
        self.assertIn("between 0 and 100", self.score("score", "Safety", 101, "scorer")[1])
        self.assertIn("--round is empty", self.score("score", "Safety", 50, "scorer", round_=" ")[1])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = herr.main(["--root", str(self.tmp), "score", "--dimension", "Safety", "--score", "50",
                              "--round", "1.0", "--evidence", " ", "--gap", "G"])
        self.assertEqual(code, 1)
        self.assertIn("--evidence is empty", out.getvalue())

    def test_a_score_cannot_carry_a_secret(self):
        code, out = self.score("score", "Safety", 50, "scorer", gap="Key " + FAKE_SECRETS["cloud access key"])
        self.assertEqual(code, 1, out)
        self.assertIn("cloud access key", out)
        self.assertFalse((self.tmp / "HERR_Cycles" / "scores.jsonl").exists())

    def test_one_self_score_and_one_challenge_per_round(self):
        self.score("score", "Safety", 50, "scorer")
        self.assertIn("already has a self-score", self.score("score", "Safety", 60, "scorer")[1])
        self.score("challenge", "Safety", 40, "challenger")
        self.assertIn("already challenged", self.score("challenge", "Safety", 45, "other")[1])

    def test_validate_scores_catches_each_malformed_row(self):
        own = {"type": "self", "round": "1", "dimension": "Safety", "score": 80, "actor": "a", "evidence": "e"}
        rows = [{"type": "guess", "round": "1", "dimension": "Safety", "score": 1, "evidence": "e"},
                {"type": "challenge", "round": "1", "dimension": "Leanness", "score": 50, "actor": "b",
                 "evidence": "e"},
                own, dict(own, score="high", evidence=" ")]
        (self.tmp / "HERR_Cycles").mkdir()
        (self.tmp / "HERR_Cycles" / "scores.jsonl").write_text(
            "".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        errors = " ".join(herr.validate_scores(herr.Project(self.tmp)))
        for expected in ("unknown type 'guess'", "challenge before any self-score for Leanness",
                         "score 'high' is not an integer", "no evidence", "a second self for Safety"):
            self.assertIn(expected, errors)

    def test_validate_catches_a_hand_edited_self_challenge(self):
        rows = [{"type": "self", "round": "1", "dimension": "Safety", "score": 80, "actor": "a",
                 "evidence": "e"},
                {"type": "challenge", "round": "1", "dimension": "Safety", "score": 90, "actor": "a",
                 "evidence": "e"}]
        (self.tmp / "HERR_Cycles").mkdir()
        (self.tmp / "HERR_Cycles" / "scores.jsonl").write_text(
            "".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        code, out = self.herr("validate")
        self.assertEqual(code, 1)
        self.assertIn("challenged by its own scorer", out)

    def test_cycle_names_a_declared_dimension(self):
        code, out = self.herr("register", "--target", "T", "--lever", "L", "--prediction", "P",
                              "--falsifier", "F", "--dimension", "Safety")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.ledger()[0]["dimension"], "Safety")
        self.assertIn("**Dimension:** Safety", (self.tmp / "HERR_Cycles" / f"{out.split()[1].rstrip('.')}.md").read_text(encoding="utf-8"))


class EveryRefusal(HerrTestCase):
    """EVAL-0001: each refusal in herr.py that no test reached. scripts/refusal_coverage.py fails when
    a refusal or validation runs under no test."""

    def refused(self, *args: str) -> str:
        code, out = self.herr(*args)
        self.assertEqual(code, 1, out)
        return out

    def test_project_file_problems_refuse_the_gates_and_fail_the_check(self):
        (self.tmp / "HERR_PROJECT.md").unlink()
        self.assertIn("HERR_PROJECT.md is missing", self.refused("gates"))
        (self.tmp / "HERR_PROJECT.md").write_text("# HERR project file\n\nOwner: O\n", encoding="utf-8")
        self.assertIn("no '## Gates' section", self.refused("gates"))
        self.assertIn("no '## Gates' section", self.refused("check"))
        (self.tmp / "HERR_PROJECT.md").write_text("# P\n\n## Gates\n\nNone yet.\n", encoding="utf-8")
        self.assertIn("lists no gate commands", self.refused("gates"))

    def test_register_refuses_an_empty_field_and_a_stray_record(self):
        self.assertIn("--target is empty", self.refused(
            "register", "--target", " ", "--lever", "L", "--prediction", "P", "--falsifier", "F"))
        (self.tmp / "HERR_Cycles").mkdir()
        (self.tmp / "HERR_Cycles" / "EVAL-0001.md").write_text("stray\n", encoding="utf-8")
        self.assertIn("already exists", self.refused(
            "register", "--target", "T", "--lever", "L", "--prediction", "P", "--falsifier", "F"))

    def test_close_refuses_without_a_cycle_a_record_or_a_measurement(self):
        close = ("close", "--outcome", "no-change", "--fired", "no")
        self.assertIn("no open cycle", self.refused(*close, "--measured", "M"))
        cycle = self.register()
        self.fill_record(cycle)
        self.assertIn("--measured is empty", self.refused(*close, "--measured", " "))
        (self.tmp / "HERR_Cycles" / f"{cycle}.md").unlink()
        self.assertIn("is missing", self.refused(*close, "--measured", "M"))


class SecretsStayOut(HerrTestCase):
    """EVAL-0003: HERR_CORE.md §2.4 held by the tool. No credential-shaped value reaches a ledger row or
    passes close in a record, and validate flags one written by hand."""

    def test_every_shape_is_refused_at_register_and_nothing_is_written(self):
        for label, value in FAKE_SECRETS.items():
            code, out = self.herr("register", "--target", "T", "--lever", f"Use {value}",
                                  "--prediction", "P", "--falsifier", "F")
            self.assertEqual(code, 1, label)
            self.assertIn(f"looks like a {label}", out)
        self.assertFalse((self.tmp / "HERR_Cycles" / "ledger.jsonl").exists())

    # EVAL-0016, EVAL-0023: a guessed value on a line marked herr:allow is let through; a token never is.

    def close_with_record_line(self, line: str) -> tuple[int, str]:
        cycle = self.register()
        self.fill_record(cycle)
        record = self.tmp / "HERR_Cycles" / f"{cycle}.md"
        record.write_text(record.read_text(encoding="utf-8") + f"\n{line}\n", encoding="utf-8")
        result = self.herr("close", "--outcome", "no-change", "--fired", "no", "--measured", "m")
        if result[0]:
            record.write_text("# cleared\n", encoding="utf-8")
            self.assertEqual(self.herr("close", "--outcome", "no-change", "--fired", "no", "--measured", "m")[0], 0)
        return result

    def test_record_line_marked_herr_allow_excuses_a_guess_and_nothing_else(self):
        assigned, token = FAKE_SECRETS["assigned secret"], FAKE_SECRETS["GitHub token"]
        code, out = self.close_with_record_line(f"The login fixture uses {assigned} in tests. herr:allow")
        self.assertEqual(code, 0, out)
        code, out = self.close_with_record_line(f"The login fixture uses {assigned} in tests.")
        self.assertEqual(code, 1, out)
        self.assertIn("assigned secret", out)
        code, out = self.close_with_record_line(f"A fake fixture, herr:allow: {token}")
        self.assertEqual(code, 1, out)
        self.assertIn("GitHub token", out)
        code, out = self.close_with_record_line(f"herr:allow on this line only\n{assigned}")
        self.assertEqual(code, 1, out)

    def test_ledger_row_is_read_whole_keys_included(self):
        # Found by the challenger of round close-5: each passed once rows were read value by value.
        value = FAKE_SECRETS["assigned secret"].split("=", 1)[1]
        for row in ({"type": "note", "cycle": "EVAL-0001", "password": value},
                    {"type": "note", "cycle": "EVAL-0001", FAKE_SECRETS["GitHub token"]: "x"}):
            with self.assertRaises(herr.HerrError):
                herr.Project(self.tmp).append(row)
        # Fields are not joined: these ordinary sentences were refused when they were (round close-6).
        code, out = self.herr("register", "--target", "Stop logging the session token:", "--lever",
                              "EVAL-0027-pb5's note is reused", "--prediction", "P",
                              "--falsifier", "grep finds no line with api_key=")
        self.assertEqual(code, 0, out)

    def test_marker_in_one_ledger_field_does_not_excuse_another(self):
        assigned = FAKE_SECRETS["assigned secret"]
        common = ("register", "--lever", "L", "--falsifier", "F")
        code, out = self.herr(*common, "--target", "a fixture, herr:allow", "--prediction", assigned)
        self.assertEqual(code, 1, out)
        self.assertIn("assigned secret", out)
        self.assertEqual(self.herr(*common, "--target", "T", "--prediction", assigned + " herr:allow")[0], 0)

    def test_close_refuses_a_record_that_holds_a_secret(self):
        cycle = self.register()
        self.fill_record(cycle)
        record = self.tmp / "HERR_Cycles" / f"{cycle}.md"
        record.write_text(record.read_text(encoding="utf-8") + "\nDebug: " + FAKE_SECRETS["GitHub token"] + "\n",
                          encoding="utf-8")
        code, out = self.herr("close", "--outcome", "no-change", "--fired", "no", "--measured", "M")
        self.assertEqual(code, 1, out)
        self.assertIn("GitHub token", out)
        self.assertEqual([r["type"] for r in self.ledger()], ["registered"])

    def test_validate_flags_a_secret_written_by_hand_in_either_ledger(self):
        (self.tmp / "HERR_Cycles").mkdir()
        (self.tmp / "HERR_Cycles" / "ledger.jsonl").write_text(json.dumps(
            {"type": "registered", "cycle": "EVAL-0001", "actor": "a", "lever": FAKE_SECRETS["Slack token"]})
            + "\n", encoding="utf-8")
        (self.tmp / "HERR_Cycles" / "scores.jsonl").write_text(json.dumps(
            {"type": "self", "round": "1", "dimension": "Safety", "score": 50, "actor": "a",
             "evidence": FAKE_SECRETS["credential in a URL"]}) + "\n", encoding="utf-8")
        code, out = self.herr("validate")
        self.assertEqual(code, 1)
        self.assertIn("ledger row 1: holds what looks like a Slack token", out)
        self.assertIn("scores row 1: holds what looks like a credential in a URL", out)

    def test_forms_the_challenger_found_are_refused(self):
        for label, value in MISSED_SECRETS.items():
            self.assertNotEqual(herr.secret_shapes(f"Seen in a log: {value}"), [], label)

    def test_ordinary_words_are_not_secrets(self):
        for text in ("The token budget is 1,000 words.", "Rotate the password in the vault entry db-admin.",
                     "See https://example.com/docs and ssh://host/path.", "sk-short", "AKIA12",
                     "The password: required before deploy.", "PASSWORD_MIN_LENGTH=12 characters",
                     "Use a bearer token from the vault.", '{"token": "<from vault>"}',
                     # False positives found in a production project's ledger (EVAL-0006):
                     "secret=postgresql+psycopg://app:<pw>@10.0.0.1/db", "matching `api_token=[^&]+`",
                     "NO NEW PALETTE TOKEN=gray-600", "postgres://user:pw@host/db"):
            self.assertEqual(herr.secret_shapes(text), [], text)


class Init(unittest.TestCase):
    """EVAL-0004: one command sets a new project up from the bundle, and never overwrites."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def herr(self, *args: str) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = herr.main(["--root", str(self.tmp), *args])
        return code, out.getvalue()

    def test_init_then_filling_placeholders_makes_check_pass(self):
        self.assertEqual(self.herr("init")[0], 0)
        for target in herr.LIVE_FILES.values():
            self.assertTrue((self.tmp / target).is_file(), target)
        self.assertFalse((self.tmp / "AGENTS.md").exists())
        code, out = self.herr("check")
        self.assertEqual(code, 1)
        self.assertIn("placeholder", out)
        project = self.tmp / "HERR_PROJECT.md"
        text = project.read_text(encoding="utf-8")
        text = re.sub(r"`<[^`>]*command>`", lambda _m: f'`"{sys.executable}" -c "pass"`', text)
        text = re.sub(r"<[A-Za-z][^<>\n]*>", "Filled in", text)
        project.write_text(text, encoding="utf-8")
        # EVAL-0007: the copied CLAUDE.md and WORK_QUEUE.md still hold their template placeholders.
        code, out = self.herr("check")
        self.assertEqual(code, 1, out)
        self.assertIn("CLAUDE.md still has the template placeholder <Project name>", out)
        self.assertIn("WORK_QUEUE.md still has the template placeholder <what must become true>", out)
        self.assertNotIn("HERR_PROJECT.md still has", out)
        for name in ("CLAUDE.md", "WORK_QUEUE.md", ".claude/skills/herr-cycles/SKILL.md"):
            live = self.tmp / name
            live.write_text(re.sub(r"<[A-Za-z][^<>\n]*>", "Filled in", live.read_text(encoding="utf-8")),
                            encoding="utf-8")
        # EVAL-0022: a placeholder that spans two lines is still a placeholder.
        code, out = self.herr("check")
        self.assertEqual(code, 1, out)
        self.assertIn("WORK_QUEUE.md still has the template placeholder <files or", out)
        for name in ("CLAUDE.md", "WORK_QUEUE.md"):
            live = self.tmp / name
            live.write_text(re.sub(r"<[A-Za-z][^<>]*>", "Filled in", live.read_text(encoding="utf-8")),
                            encoding="utf-8")
        code, out = self.herr("check")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.herr("gates")[0], 0)

    def test_status_shows_a_handoff_note_while_one_exists(self):
        # EVAL-0021 (Q13): a stop's note has a named place and the next session's first command shows it.
        self.assertNotIn("HANDOFF", self.herr("status")[1])
        (self.tmp / "HANDOFF.md").write_text("Stopped: the migration needs the owner's yes.\n", encoding="utf-8")
        self.assertEqual(self.herr("status")[1].splitlines()[0], "HANDOFF.md exists: read it first.")

    def test_new_project_must_answer_each_section_the_template_asks_for(self):
        # EVAL-0020 (Q12), EVAL-0038 (Q4): the template asks, so check holds every new project to an answer.
        self.assertEqual(self.herr("init")[0], 0)
        project = self.tmp / "HERR_PROJECT.md"
        text = project.read_text(encoding="utf-8")
        for start, end, asked in (("## State outside the repository", "## Deployment target", "Settings kept outside git"),
                                  ("## Design notes", "## State outside the repository", "Where design notes"),
                                  ("## Deployment target", None, "production: no unless the owner says")):  # EVAL-0039 (Q5)
            with self.subTest(section=start):
                section = text[text.index(start):text.index(end) if end else len(text)]
                project.write_text(herr.ANGLE_PLACEHOLDER.sub("filled", text.replace(section, "")) + section,
                                   encoding="utf-8")
                code, out = self.herr("check")
                self.assertEqual(code, 1, out)
                self.assertIn(asked, out)

    def test_placeholder_is_matched_as_a_reader_would(self):
        # EVAL-0030: a rewrapped placeholder passed; a project's own code span holding <path> failed.
        self.assertEqual(self.herr("init")[0], 0)
        for name in ("HERR_PROJECT.md", "CLAUDE.md", "WORK_QUEUE.md", ".claude/skills/herr-cycles/SKILL.md"):
            live = self.tmp / name
            text = re.sub(r"`<[^`>]*command>`", lambda _m: f'`"{sys.executable}" -c "pass"`', live.read_text(encoding="utf-8"))
            live.write_text(re.sub(r"<[A-Za-z][^<>]*>", "Filled in", text), encoding="utf-8")
        claude, queue = self.tmp / "CLAUDE.md", self.tmp / "WORK_QUEUE.md"
        filled = claude.read_text(encoding="utf-8")
        claude.write_text(filled + "\nRun `tool --root <path>` or `make <command> now`.\n", encoding="utf-8")
        code, out = self.herr("check")
        self.assertEqual(code, 0, out)
        claude.write_text(filled + "\nBuild: `<command>`\n", encoding="utf-8")
        self.assertIn("CLAUDE.md still has the template placeholder <command>", self.herr("check")[1])
        # EVAL-0036 looked for the placeholder outside code spans too; that refused a project's own
        # prose (found by the challenger of round close-7), so it is withdrawn and this holds instead.
        for own in ("Pass the folder as <path>.", "Usage: mytool <command> [options]", "``tool <path>``"):
            claude.write_text(filled + f"\n{own}\n", encoding="utf-8")
            self.assertEqual(self.herr("check")[0], 0, own)
        claude.write_text(filled, encoding="utf-8")
        queue.write_text(queue.read_text(encoding="utf-8") + "\nScope: <files or area; what must not change>.\n",
                         encoding="utf-8")
        self.assertIn("WORK_QUEUE.md still has the template placeholder <files or area", self.herr("check")[1])

    def test_a_projects_own_notation_is_not_a_template_placeholder(self):
        self.herr("init", "--agents")
        (self.tmp / "CLAUDE.md").write_text("# Shop\n\nRun `npx vitest run <file>` for one test.\n",
                                            encoding="utf-8")
        (self.tmp / "WORK_QUEUE.md").write_text("# Work queue\n\n- [ ] **Q1 (light).** Fix <the login bug>.\n",
                                                encoding="utf-8")
        (self.tmp / "AGENTS.md").write_text("# Shop\n\nOne commit `Light: <what changed>`.\n", encoding="utf-8")
        errors = herr.template_placeholders_left(herr.Project(self.tmp))
        self.assertEqual(errors, [])

    def test_init_never_overwrites_and_copies_agents_on_request(self):
        mine = self.tmp / "CLAUDE.md"
        mine.write_bytes(b"# Our own instructions\r\n")
        code, out = self.herr("init", "--agents")
        self.assertEqual(code, 0)
        self.assertEqual(mine.read_bytes(), b"# Our own instructions\r\n")
        self.assertIn("kept   CLAUDE.md", out)
        self.assertTrue((self.tmp / "AGENTS.md").is_file())


class Validation(HerrTestCase):
    def write_ledger(self, rows: list[dict]) -> None:
        (self.tmp / "HERR_Cycles").mkdir(exist_ok=True)
        (self.tmp / "HERR_Cycles" / "ledger.jsonl").write_text(
            "".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")

    def errors(self) -> list[str]:
        return herr.validate(herr.Project(self.tmp))

    def test_unknown_type_bad_id_and_double_close(self):
        reg = {"type": "registered", "cycle": "EVAL-0001", "actor": "a"}
        out = {"type": "outcome", "cycle": "EVAL-0001", "outcome": "no-change", "gates": {}}
        self.write_ledger([{"type": "note", "cycle": "EVAL-0001"},
                           {"type": "registered", "cycle": "CYCLE-1"}, reg, out, out])
        errors = " ".join(self.errors())
        for expected in ("unknown type 'note'", "bad cycle ID 'CYCLE-1'", "EVAL-0001 closed twice"):
            self.assertIn(expected, errors)

    def test_duplicate_registration(self):
        reg = {"type": "registered", "cycle": "EVAL-0001"}
        self.write_ledger([reg, {"type": "outcome", "cycle": "EVAL-0001", "outcome": "no-change"}, reg])
        self.assertTrue(any("registered twice" in e for e in self.errors()))

    def test_outcome_without_registration(self):
        self.write_ledger([{"type": "outcome", "cycle": "EVAL-0001", "outcome": "no-change"}])
        self.assertTrue(any("unregistered" in e for e in self.errors()))

    def test_unknown_outcome_word(self):
        self.write_ledger([{"type": "registered", "cycle": "EVAL-0001"},
                           {"type": "outcome", "cycle": "EVAL-0001", "outcome": "great"}])
        self.assertTrue(any("unknown outcome" in e for e in self.errors()))

    def test_improved_without_passing_gates(self):
        self.write_ledger([{"type": "registered", "cycle": "EVAL-0001"},
                           {"type": "outcome", "cycle": "EVAL-0001", "outcome": "improved",
                            "gates": {"tests": "FAIL"}}])
        self.assertTrue(any("without every gate" in e for e in self.errors()))

    def test_every_open_cycle_is_named_by_status_and_register(self):
        # EVAL-0028 (Q15): after a merge, only the newest was shown.
        ids = ["EVAL-0001-aaa", "EVAL-0002-bbb", "EVAL-0003-ccc"]
        self.write_ledger([{"type": "registered", "cycle": c, "lever": "L" + c[-1]} for c in ids])
        with contextlib.redirect_stdout(io.StringIO()) as out:
            herr.main(["--root", str(self.tmp), "status"])
            herr.main(["--root", str(self.tmp), "--actor", "t", "register", "--target", "T", "--lever", "L",
                       "--prediction", "P", "--falsifier", "F"])
        self.assertIn("Open cycle: EVAL-0001-aaa (La); EVAL-0002-bbb (Lb); EVAL-0003-ccc (Lc)\n", out.getvalue())
        self.assertIn("EVAL-0001-aaa, EVAL-0002-bbb, EVAL-0003-ccc is still open", out.getvalue())

    def test_two_open_cycles_are_valid_since_a_merge_makes_them(self):
        # EVAL-0025: register refuses a second open cycle in a clone; a merge of two sessions has two.
        self.write_ledger([{"type": "registered", "cycle": "EVAL-0001"},
                           {"type": "registered", "cycle": "EVAL-0002"}])
        self.assertEqual(self.errors(), [])

    def test_bad_json(self):
        (self.tmp / "HERR_Cycles").mkdir()
        (self.tmp / "HERR_Cycles" / "ledger.jsonl").write_text("{not json\n", encoding="utf-8")
        self.assertTrue(any("not valid JSON" in e for e in self.errors()))


class SetupCheck(HerrTestCase):
    def test_ready_project_passes(self):
        code, out = self.herr("check")
        self.assertEqual(code, 0, out)

    def test_cycle_tool_section_leaves_gates_and_check_intact(self):
        # UPGRADING.md: a project with its own cycle tooling names it under '## Cycle tool'.
        path = self.tmp / "HERR_PROJECT.md"
        tool = "## Cycle tool\n\n| Step | Command |\n|---|---|\n| status | `npm run herr:status` |\n\n"
        path.write_text(path.read_text(encoding="utf-8").replace("## Hard stops", tool + "## Hard stops"),
                        encoding="utf-8")
        self.assertIn("## Cycle tool", path.read_text(encoding="utf-8"))
        code, out = self.herr("check")
        self.assertEqual(code, 0, out)
        self.assertEqual(list(herr.Project(self.tmp).gates()), ["tests"])

    def test_template_as_copied_is_refused(self):
        shutil.copy(BUNDLE / "templates" / "HERR_PROJECT.md", self.tmp / "HERR_PROJECT.md")
        code, out = self.herr("check")
        self.assertEqual(code, 1)
        self.assertIn("placeholder", out)

    def test_missing_files_are_reported(self):
        (self.tmp / "WORK_QUEUE.md").unlink()
        (self.tmp / "HERR_PROJECT.md").unlink()
        code, out = self.herr("check")
        self.assertEqual(code, 1)
        self.assertIn("HERR_PROJECT.md is missing", out)
        self.assertIn("WORK_QUEUE.md is missing", out)

    def test_status_reports_queue(self):
        code, out = self.herr("status")
        self.assertEqual(code, 0)
        self.assertIn("Next cycle number: EVAL-0001\n", out)
        self.assertIn("Open queue items: 1", out)


class BundleVersion(HerrTestCase):
    """EVAL-0017, kept by EVAL-0019: check sees a project file that names another bundle version."""

    def test_version_line_is_read_in_any_markdown_dress(self):
        # EVAL-0029 (Q16): a bold or listed line with a wrong version passed; v3.3.0 failed falsely.
        path = self.tmp / "HERR_PROJECT.md"
        text = path.read_text(encoding="utf-8")
        for line, code in (("HERR bundle version: 1.0.0", 1), ("**HERR bundle version:** 1.0.0", 1),
                           ("- HERR bundle version: 1.0.0", 1), ("herr bundle version: 1.0.0", 1),
                           ("HERR bundle version:", 1), (f"HERR bundle version: v{herr.VERSION}", 0),
                           (f"HERR bundle version: {herr.VERSION}.", 0), (f"**HERR bundle version:** {herr.VERSION}", 0)):
            with self.subTest(line=line):
                path.write_text(text.replace("Owner:", f"{line}\nOwner:"), encoding="utf-8")
                self.assertEqual(self.herr("check")[0], code)

    def test_project_file_naming_another_bundle_version_fails_check(self):
        path = self.tmp / "HERR_PROJECT.md"
        text = path.read_text(encoding="utf-8")
        path.write_text(text.replace("Owner:", f"HERR bundle version: {herr.VERSION}\nOwner:"), encoding="utf-8")
        self.assertEqual(self.herr("check")[0], 0)
        path.write_text(text.replace("Owner:", "HERR bundle version: 1.0.0\nOwner:"), encoding="utf-8")
        code, out = self.herr("check")
        self.assertEqual(code, 1, out)
        self.assertIn(f"names bundle 1.0.0, but Project_Instructions/ holds {herr.VERSION}", out)


class PublicSet(unittest.TestCase):
    def test_every_script_the_tests_load_is_published_with_them(self):
        # Release 3.4.0: mutation_check.py was not in the public set, so the published copy's own
        # suite would have failed and the publish been refused after writing.
        publisher = ROOT / "scripts" / "publish_public_bundle.py"
        if not publisher.exists():
            self.skipTest("the publisher is not part of this copy")
        public = load("publisher_under_test", publisher).PUBLIC_SET
        used = set(re.findall(r'"scripts" / "([\w.]+)"', Path(__file__).read_text(encoding="utf-8")))
        self.assertTrue(used)
        self.assertEqual(sorted(name for name in used if f"scripts/{name}" not in public), [])


class MutationCheck(unittest.TestCase):
    """EVAL-0034: the script that asks whether each rule is held is itself held."""

    SOURCE = ("class HerrError(Exception):\n    pass\n\n\ndef held(value):\n    if value < 0:\n"
              "        raise HerrError('negative')\n    return value\n\n\ndef unheld(errors):\n"
              "    errors.append('never'\n                  ' checked')\n    return errors\n")
    TEST = ("import sys, unittest\nsys.path.insert(0, 'Project_Instructions')\nimport herr\n\n\n"
            "class T(unittest.TestCase):\n    def test_negative(self):\n"
            "        with self.assertRaises(herr.HerrError):\n            herr.held(-1)\n"
            "        herr.unheld([])\n")

    def test_finds_each_rule_and_tells_held_from_unheld(self):
        check = load("mutation_check_under_test", ROOT / "scripts" / "mutation_check.py")
        spans = check.rules(self.SOURCE)
        self.assertEqual(spans, [(7, 7), (12, 13)])
        copy = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, copy, ignore_errors=True)
        (copy / "Project_Instructions").mkdir()
        (copy / "tests").mkdir()
        (copy / "tests" / "test_small.py").write_text(self.TEST, encoding="utf-8")
        lines = self.SOURCE.splitlines()
        self.assertEqual([check.held(copy, lines, span) for span in spans], [True, False])

    def test_finds_each_verdict_and_tells_held_from_unheld(self):
        # EVAL-0037: a verdict constant turned into a pass.
        check = load("mutation_check_under_test", ROOT / "scripts" / "mutation_check.py")
        source = ("def verdict(code):\n    return 'pass' if code == 0 else 'FAIL'\n\n\n"
                  "def label():\n    return 'not run'\n")
        test = ("import sys, unittest\nsys.path.insert(0, 'Project_Instructions')\nimport herr\n\n\n"
                "class T(unittest.TestCase):\n    def test_verdict(self):\n"
                "        self.assertEqual(herr.verdict(1), 'FAIL')\n        herr.label()\n")
        spans = check.verdicts(source)
        self.assertEqual(spans, [(2, 36, 42), (6, 11, 20)])
        copy = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, copy, ignore_errors=True)
        (copy / "Project_Instructions").mkdir()
        (copy / "tests").mkdir()
        (copy / "tests" / "test_small.py").write_text(test, encoding="utf-8")
        self.assertEqual([check.held(copy, source.splitlines(), span) for span in spans], [True, False])
        # The last mutant is the whole file with that one constant turned into a pass.
        self.assertEqual((copy / check.TARGET).read_text(encoding="utf-8"), source.replace("'not run'", '"pass"'))


class BundleIntegrity(unittest.TestCase):
    def test_bundle_verifier_passes(self):
        result = subprocess.run([sys.executable, str(ROOT / "scripts" / "verify_project_instruction_bundle.py")],
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_verifier_catches_an_over_budget_core(self):
        verifier = load("verifier_under_test", ROOT / "scripts" / "verify_project_instruction_bundle.py")
        original = verifier.word_count
        verifier.word_count = lambda name: 5000 if name == "HERR_CORE.md" else original(name)
        try:
            errors: list[str] = []
            with contextlib.redirect_stdout(io.StringIO()):
                verifier.check(errors)
        finally:
            verifier.word_count = original
        self.assertTrue(any("over its budget" in e for e in errors), errors)

    def test_method_scorecard_is_current_for_this_release(self):
        # HERR_SCORECARD.md §3: the maintaining repository scores every release. A published copy
        # carries no project file or scorecard, so it skips.
        if not (ROOT / "HERR_PROJECT.md").is_file():
            self.skipTest("no project file: a published copy of the bundle")
        project = herr.Project(ROOT)
        finals = herr.final_scores(project.rows(project.scores))
        complete = [r for r in finals if set(project.dimensions()) <= set(finals[r])]
        manifest = json.loads((BUNDLE / "HERR_BUNDLE.json").read_text(encoding="utf-8"))
        self.assertTrue(complete, "no complete scoring round")
        # A run opens and closes with rounds of its own (HERR_CYCLE.md §1 and §6), so the release's
        # round need not be the latest one; it must exist.
        self.assertIn(manifest["bundleVersion"], complete, "this release has no complete scoring round")
        self.assertEqual(herr.validate_scores(project), [])
        card = (ROOT / "SCORECARD.md").read_text(encoding="utf-8").replace("\r\n", "\n")
        self.assertEqual(card, herr.render_scorecard(project), "SCORECARD.md is stale")

    def test_herr_version_matches_manifest(self):
        manifest = json.loads((BUNDLE / "HERR_BUNDLE.json").read_text(encoding="utf-8"))
        self.assertEqual(herr.VERSION, manifest["bundleVersion"])

    def test_safety_floor_rules_are_present(self):
        core = (BUNDLE / "HERR_CORE.md").read_text(encoding="utf-8")
        for rule in ("Evidence first", "Verified means executed now", "Stay in scope",
                     "Secrets and personal data stay out", "Nothing destructive or irreversible",
                     "Disclose the remaining risk"):
            self.assertIn(rule, core)

    def test_every_high_risk_trigger_has_a_checklist(self):
        checklists = (BUNDLE / "HERR_CHECKLISTS.md").read_text(encoding="utf-8")
        for heading in ("## A. Authentication", "## B. Personal data", "## C. Database",
                        "## D. Public APIs", "## E. Dependencies", "## F. Release", "## G. Scores",
                        "## H. Integrations"):
            self.assertIn(heading, checklists)


if __name__ == "__main__":
    unittest.main()
