"""Tests for the HERR 3.0 bundle and its helper, herr.py. Standard library only."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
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
        path = self.tmp / "HERR_Cycles" / "ledger.jsonl"
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]

    def set_gate(self, command: str) -> None:
        (self.tmp / "HERR_PROJECT.md").write_text(project_file(f"| tests | `{command}` |"), encoding="utf-8")


class CycleLifecycle(HerrTestCase):
    def test_full_cycle_is_recorded_and_valid(self):
        cycle = self.register()
        self.assertEqual(cycle, "EVAL-0001")
        self.fill_record(cycle)
        code, out = self.herr("close", "--outcome", "improved", "--fired", "no", "--measured", "0 of 3")
        self.assertEqual(code, 0, out)
        rows = self.ledger()
        self.assertEqual([r["type"] for r in rows], ["registered", "outcome"])
        self.assertEqual(rows[1]["gates"], {"tests": "pass"})
        self.assertIn("## Outcome", (self.tmp / "HERR_Cycles" / f"{cycle}.md").read_text(encoding="utf-8"))
        self.assertEqual(self.herr("validate")[0], 0)
        self.assertEqual(self.register(), "EVAL-0002")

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

    def test_no_gates_only_for_blocked(self):
        cycle = self.register()
        self.fill_record(cycle)
        self.assertEqual(self.herr("close", "--outcome", "no-change", "--fired", "no",
                                   "--measured", "m", "--no-gates")[0], 1)
        self.assertEqual(self.herr("close", "--outcome", "blocked", "--fired", "no",
                                   "--measured", "owner decision", "--no-gates")[0], 0)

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
    """Parallel worktrees and git-listed checks: cycle IDs are unique across branches, a claim commit
    holds the ledger alone, and files git does not track are reported at close."""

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

    def test_id_registered_on_another_branch_is_not_reused(self):
        self.git("checkout", "-q", "-b", "other")
        self.assertEqual(self.register(), "EVAL-0001")
        self.git("add", "HERR_Cycles/ledger.jsonl")
        self.git("commit", "-q", "-m", "claim")
        self.git("checkout", "-q", "main")
        self.assertFalse((self.tmp / "HERR_Cycles" / "ledger.jsonl").exists())
        self.assertEqual(self.register(), "EVAL-0002")

    def test_claim_commits_the_ledger_alone(self):
        (self.tmp / "other.txt").write_text("someone else's work\n", encoding="utf-8")
        self.git("add", "other.txt")
        code, out = self.herr("register", "--target", "T", "--lever", "L", "--prediction", "P",
                              "--falsifier", "F", "--claim")
        self.assertEqual(code, 0, out)
        files = self.git("show", "--name-only", "--format=", "HEAD").split()
        self.assertEqual(files, ["HERR_Cycles/ledger.jsonl"])
        self.assertIn("A  other.txt", self.git("status", "--short"))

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
        self.assertIn("**Dimension:** Safety", (self.tmp / "HERR_Cycles" / "EVAL-0001.md").read_text(encoding="utf-8"))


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

    def test_claim_outside_a_repository_says_the_commit_failed(self):
        if herr.Project(self.tmp).git("rev-parse", "--git-dir") is not None:
            self.skipTest("the temporary folder lies inside a git repository")
        self.assertIn("claim commit failed", self.refused(
            "register", "--target", "T", "--lever", "L", "--prediction", "P", "--falsifier", "F", "--claim"))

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
        code, out = self.herr("check")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.herr("gates")[0], 0)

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

    def test_overlapping_open_cycles(self):
        self.write_ledger([{"type": "registered", "cycle": "EVAL-0001"},
                           {"type": "registered", "cycle": "EVAL-0002"}])
        self.assertTrue(any("is open" in e for e in self.errors()))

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
        self.assertIn("Next cycle ID: EVAL-0001", out)
        self.assertIn("Open queue items: 1", out)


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
        self.assertEqual(complete[-1], manifest["bundleVersion"], "the latest round is not this release")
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
                        "## D. Public APIs", "## E. Dependencies", "## F. Release", "## G. Scores"):
            self.assertIn(heading, checklists)


if __name__ == "__main__":
    unittest.main()
