#!/usr/bin/env python3
"""HERR 3.3 helper: set up a project, register and close cycles, run the gates, keep the scorecard.

`herr.py --help` lists the commands. The ledger is append-only and holds fields, one file per cycle
under HERR_Cycles/ledger/ so that parallel sessions never write the same file; the
record HERR_Cycles/EVAL-NNNN.md is the one account of a cycle; HERR_Cycles/scores.jsonl holds a
self-score and an independent challenge per round and dimension, the lower standing.
Standard library only.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import hashlib
import json
import os
import random
import re
import subprocess
import sys
from pathlib import Path

VERSION = "3.4.1"
OUTCOMES = ("improved", "no-change", "worsened", "unmeasurable", "blocked")
TYPES = ("registered", "outcome", "correction")
SCORE_TYPES = ("self", "challenge")
# A number for reading order and a random suffix, so two sessions that cannot see each other never
# pick the same ID. IDs without a suffix were issued before EVAL-0012 and stay valid.
CYCLE_ID = re.compile(r"^EVAL-\d{4,}(-[a-z0-9]{3})?$")
SUFFIX_LETTERS = "abcdefghjkmnpqrstuvwxyz23456789"
# An unfilled field: <...> in project files, [...] containing a letter in record files.
ANGLE_PLACEHOLDER = re.compile(r"<[A-Za-z][^<>\n]*>")
BRACKET_PLACEHOLDER = re.compile(r"\[[^\[\]\n]*[A-Za-z][^\[\]\n]*\](?!\()")
COMMENT = re.compile(r"<!--.*?-->", re.S)
# A gate row: | name | `command` | and, optionally, a third cell that is empty or a path in backticks.
GATE_ROW = re.compile(r"^\|\s*([^|`]+?)\s*\|\s*`(.+)`\s*\|$")
GATE_WITH_NEEDS = re.compile(r"^\|\s*([^|`]+?)\s*\|\s*`(.+?)`\s*\|\s*(?:`([^|`]*)`)?\s*\|$")
# Credential shapes that must never reach a record or a ledger (HERR_CORE.md §2.4). Store a reference,
# such as the name of the secret's variable or vault entry, never the value.
SECRET_SHAPES = {
    "private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "cloud access key": re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    "GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}"),
    "API secret key": re.compile(r"\bsk-[A-Za-z0-9_-]{20,}|\b[rs]k_(?:live|test)_[A-Za-z0-9]{16,}"),
    "Slack token": re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}"),
    "GitLab token": re.compile(r"\bglpat-[A-Za-z0-9_-]{20,}"),
    "Google API key": re.compile(r"\bAIza[0-9A-Za-z_-]{35}"),
    "fine-grained GitHub token": re.compile(r"\bgithub_pat_[A-Za-z0-9_]{22,}"),
    "npm token": re.compile(r"\bnpm_[A-Za-z0-9]{36}"),
    "JWT": re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
    "Bearer token": re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/-]{20,}"),
    "credential in a URL": re.compile(r"\b[a-z][a-z0-9+.-]*://[^\s/:@]+:[^\s/@<]{4,}@"),
    # A secret key name, alone, ending a longer name (DB_PASSWORD) or quoted as a JSON key, then a value
    # of twelve or more characters with a digit and no placeholder or pattern syntax in it.
    "assigned secret": re.compile(
        r"(?i)(?<![A-Za-z])(?:password|passwd|pwd|secret|api[_-]?key|access[_-]?key|token)"
        r"[\"']?\s*[:=]\s*[\"']?(?=[^\s'\"<>\[\](){}\\]*\d)[^\s'\"<>\[\](){}\\]{12,}"),
}


# The 'assigned secret' and URL shapes are guesses from the form of a line, so code is not scanned for
# them. A line that says `herr:allow` is the project's word that a look-alike on it is no secret: in a
# record or ledger field that excuses a guess only, in an added line anything but a private key.
GUESSED = ("assigned secret", "credential in a URL")


def secret_shapes(text: str, guesses: bool = True) -> list[str]:
    found = {label for line in text.split("\n") for label, pattern in SECRET_SHAPES.items()
             if (guesses or label not in GUESSED) and pattern.search(line) and not (
                 "herr:allow" in line and (label in GUESSED if guesses else label != "private key"))}
    return [label for label in SECRET_SHAPES if label in found]


def row_secrets(row: dict) -> list[str]:
    """Shapes in a ledger row: its keys, and each field with its key, so a value under a secret-named
    key or a token used as a key is seen. Fields are not joined: that refused ordinary sentences."""
    return secret_shapes("\n".join([" ".join(map(str, row)), *(f"{key}: {value}" for key, value in row.items())]))

RECORD_TEMPLATE = """# {cycle}: {lever}

Registered {at} by {actor}.

- **Target:** {target}
- **Lever:** {lever}
- **Prediction:** {prediction}
- **Falsifier:** {falsifier}

## Change

[What changed, and why it is the smallest change that tests the prediction.]

## Measurement

[The falsifier as measured: the command or method and its result.]

## Proof that the check can fail

[How a new check was broken once and seen to fail, or "No new check."]

## Lesson

[One line, or "None."]
"""


class HerrError(Exception):
    """A refusal with a message for the user."""


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Project:
    def __init__(self, root: Path):
        self.root = root
        self.cycles = root / "HERR_Cycles"
        self.ledger = self.cycles / "ledger.jsonl"  # one shared file: read, never written since EVAL-0012
        self.ledger_dir = self.cycles / "ledger"  # one file per cycle
        self.scores = self.cycles / "scores.jsonl"
        self.scorecard = root / "SCORECARD.md"
        self.project_file = root / "HERR_PROJECT.md"
        self.queue = root / "WORK_QUEUE.md"

    # Ledger -----------------------------------------------------------------------------------

    def rows(self, path: Path | None = None) -> list[dict]:
        """The rows of one file, or by default the whole ledger: the shared file of earlier versions,
        then each cycle's file, ordered by when its first row was written."""
        if path is None:
            files = [self.rows(file) for file in sorted(self.ledger_dir.glob("*.jsonl"))]
            files.sort(key=lambda rows: str(rows[0].get("at", "")) if rows else "")
            return self.rows(self.ledger) + [row for rows in files for row in rows]
        if not path.is_file():
            return []
        rows = []
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise HerrError(f"{path.name} line {number} is not valid JSON: {exc}") from exc
        return rows

    def cycle_file(self, cycle: str) -> Path:
        return self.ledger_dir / f"{cycle}.jsonl"

    def append(self, row: dict, path: Path | None = None) -> None:
        path = path or self.cycle_file(row["cycle"])
        found = row_secrets(row)
        if found:
            raise HerrError(f"the {row.get('type')} row holds what looks like a {found[0]}; store a "
                            "reference to the secret, never its value")
        path.parent.mkdir(parents=True, exist_ok=True)
        lock = self.cycles / ".lock"
        try:
            handle = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError as exc:
            raise HerrError(f"{lock} exists: another herr.py is writing. If none is running, "
                            "delete the file and retry.") from exc
        try:
            with path.open("a", encoding="utf-8", newline="\n") as out:
                out.write(json.dumps(row, ensure_ascii=False) + "\n")
        finally:
            os.close(handle)
            lock.unlink(missing_ok=True)

    def open_cycles(self, rows: list[dict]) -> list[dict]:
        closed = {r["cycle"] for r in rows if r.get("type") == "outcome"}
        return [r for r in rows if r.get("type") == "registered" and r["cycle"] not in closed]

    def open_cycle(self, rows: list[dict]) -> dict | None:
        return (self.open_cycles(rows) or [None])[-1]

    def next_id(self, rows: list[dict]) -> str:
        cycles = [str(r.get("cycle", "")) for r in rows if r.get("type") == "registered"]
        numbers = [int(c.split("-")[1]) for c in cycles if CYCLE_ID.match(c)]
        return f"EVAL-{(max(numbers) + 1 if numbers else 1):04d}-{''.join(random.choices(SUFFIX_LETTERS, k=3))}"

    # Git ----------------------------------------------------------------------------------------

    def git(self, *args: str) -> str | None:
        """Output of a git command run in the project root, or None outside a usable repository."""
        try:
            done = subprocess.run(["git", "-c", "core.quotePath=false", *args], cwd=self.root,
                                  capture_output=True, check=False)
        except OSError:
            return None
        # Decoded here, not by subprocess, which would turn a carriage return into a line break.
        return done.stdout.decode("utf-8", errors="replace") if done.returncode == 0 else None

    def untracked(self) -> list[str]:
        """Files git does not track (ignored files and HERR_Cycles/ aside): checks that list files
        through git do not read them, so a gate run does not cover them."""
        out = self.git("ls-files", "--others", "--exclude-standard") or ""
        return [path for path in out.splitlines() if path and not path.startswith("HERR_Cycles/")]

    def added_secrets(self) -> list[str] | None:
        """'file: shape' for each token shape in a line the working tree adds to the last commit, in
        tracked and untracked files; None outside a git repository. The value is never printed."""
        options = ("--unified=0", "--no-color", "--no-ext-diff", "--no-textconv", "--text",
                   "--src-prefix=a/", "--dst-prefix=b/")
        diff = self.git("diff", "HEAD", *options)
        if diff is None and self.git("rev-parse", "--git-dir") is not None:  # no commit yet
            parts = (self.git("diff", "--cached", *options), self.git("diff", *options))
            diff = None if None in parts else "".join(parts)
        if diff is None:  # a repository git will not read must not pass for a clean one
            inside = any((folder / ".git").exists() for folder in (self.root, *self.root.parents))
            return ["git could not read this repository"] if inside else None
        texts: dict[str, list[str]] = {}
        name, header = "", True
        for line in diff.split("\n"):  # not splitlines: a carriage return must not end an added line
            if line.startswith("diff --git "):
                header = True
            elif line.startswith("@@"):
                header = False
            elif header and line.startswith("+++ b/"):
                name = line[6:]
            elif not header and line.startswith("+"):  # an added line, whatever it begins with
                texts.setdefault(name, []).append(line[1:])
        # Files the scan does not read are named by the gate run: git hides a flagged file's changes.
        # Listed for the whole repository, as the diff is, and with -z so no name is quoted or split.
        whole = ("-z", "--full-name", ":/")
        self.unscanned = [item[2:] for item in self.git("ls-files", "-v", *whole).split("\0") if item[:1].islower() or item[:1] == "S"]
        top = Path(self.git("rev-parse", "--show-toplevel").strip())
        for name in filter(None, self.git("ls-files", "--others", "--exclude-standard", *whole).split("\0")):
            file = top / name
            if file.is_file() and file.stat().st_size < 1_000_000:
                texts[name] = file.read_text(encoding="utf-8", errors="replace").splitlines()
            elif file.is_file():
                self.unscanned.append(name)
        found = [f"{name}: {label}" for name, lines in texts.items() for line in lines
                 for label in secret_shapes(line, guesses=False)]
        return sorted(set(found))

    def record_path(self, cycle: str) -> Path:
        return self.cycles / f"{cycle}.md"

    # Project file -----------------------------------------------------------------------------

    def section(self, heading: str) -> str | None:
        text = COMMENT.sub("", self.project_file.read_text(encoding="utf-8"))
        match = re.search(rf"^## {heading}\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
        return match.group(1) if match else None

    def gates(self) -> dict[str, str]:
        """Gate name to command, from the table under '## Gates' in HERR_PROJECT.md."""
        if not self.project_file.is_file():
            raise HerrError("HERR_PROJECT.md is missing; copy it from Project_Instructions/templates/")
        body = self.section("Gates")
        if body is None:
            raise HerrError("HERR_PROJECT.md has no '## Gates' section")
        gates = {name: command for name, command, _needs in self.gate_rows(body)}
        if not gates:
            raise HerrError("HERR_PROJECT.md lists no gate commands under '## Gates'")
        return gates

    def gate_rows(self, body: str) -> list[tuple[str, str, str]]:
        """Each gate row as (name, command, needed path). The command is everything between its
        backticks, so a pipe in it is part of the command and not a column edge."""
        rows: list[tuple[str, str, str]] = []
        for line in filter(None, map(str.strip, body.splitlines())):
            if not line.startswith("|") and not ("|" in line and "`" in line):
                continue  # prose; a row that lost its leading bar is caught below
            if "`" not in line and (cells(line)[0].lower() == "gate" or set(line) <= set("|-: ")):
                continue  # the header and its rule
            match = GATE_WITH_NEEDS.match(line) or GATE_ROW.match(line)
            if not match and "`" in line:
                raise HerrError(f"the gate row {line!r} cannot be read: it needs a bar at each end, a plain "
                                "name, and a third cell that is empty or a path in backticks")
            if not match:
                raise HerrError(f"the gate row {line!r} has no command in backticks, so it cannot run")
            name = match.group(1)
            if name in {row[0] for row in rows}:
                raise HerrError(f"the gate {name!r} is listed twice under '## Gates'; name each gate once")
            command, needs = match.group(2).strip(), (match.group(3) if match.lastindex == 3 else "").strip()
            if not command:
                raise HerrError(f"the gate {name!r} has a blank command, which would pass without checking anything")
            if re.search(r"[*?\[]|^[/\\]|^\w:|(^|[/\\])\.\.([/\\]|$)", needs):
                raise HerrError(f"the gate {name!r} needs {needs!r}: name one path inside the project, no wildcard")
            rows.append((name, command, needs))
        return rows

    def gate_needs(self) -> dict[str, str]:
        """Gate name to the path it needs, from the optional third column: a gate whose needed path is
        absent, such as a file kept out of git, cannot run in this checkout."""
        return {name: needs for name, _command, needs in self.gate_rows(self.section("Gates") or "") if needs}

    def gates_hash(self, paths: bool = True) -> str:
        """A fingerprint of everything that decides what the gates check: the rows with their commands
        and needed paths, the order and the timeout. A cycle that changes it must say why."""
        rows = self.gate_rows(self.section("Gates") or "")
        state = [rows, [paths and bool(needs) and (self.root / needs).exists() for *_, needs in rows],
                 self.gate_setting("Order"), self.gate_setting("Timeout")]
        return hashlib.sha256(json.dumps(state).encode("utf-8")).hexdigest()[:16]

    def gate_setting(self, name: str) -> str | None:
        """The value of a 'Name: value' line under '## Gates' (Order: sequential, Timeout: seconds)."""
        match = re.search(rf"^{name}\s*[:=]\s*(\S+)", self.section("Gates") or "", re.M | re.I)
        return match.group(1).lower() if match else None

    def dimensions(self) -> dict[str, str]:
        """Dimension name to what 100 means, from '## Dimensions'; empty when nothing is scored."""
        body = (self.section("Dimensions") if self.project_file.is_file() else None) or ""
        return {c[0]: c[1] for c in (cells(line) for line in body.splitlines() if line.strip().startswith("|"))
                if len(c) >= 2 and c[0] and c[1] and c[0] != "Dimension" and not set(c[0]) <= set("-: ")}

    def targets(self) -> dict[str, str]:
        """Dimension name to its target, from the optional third column: the score at which the owner
        wants no more gap-driven cycles. A dimension without one aims at 100."""
        body = (self.section("Dimensions") if self.project_file.is_file() else None) or ""
        rows = (cells(line) for line in body.splitlines() if line.strip().startswith("|"))
        return {c[0]: c[2] for c in rows if len(c) >= 3 and c[0] in self.dimensions() and c[2]}

    def open_items(self) -> list[str] | None:
        """Unticked WORK_QUEUE.md items, or None when the file is missing."""
        if not self.queue.is_file():
            return None
        return [line.strip() for line in self.queue.read_text(encoding="utf-8").splitlines()
                if line.lstrip().startswith("- [ ]")]


def cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


GATE_TIMEOUT = 900  # seconds; a project sets its own with a 'Timeout: N' line under '## Gates'


def run_gates(project: Project) -> dict[str, str]:
    """Gate name to pass, FAIL or 'not run'. A gate runs in parallel with the others unless the project
    says 'Order: sequential'; it fails when it outlives the timeout; it is not run, and reported so,
    when the path it needs is absent from this checkout."""
    gates = project.gates()
    needs = project.gate_needs()
    timeout = project.gate_setting("Timeout") or str(GATE_TIMEOUT)
    if not timeout.isdigit() or int(timeout) < 1:
        raise HerrError(f"'Timeout: {timeout}' under '## Gates' is not a whole number of seconds")
    timeout = int(timeout)
    order = project.gate_setting("Order") or "parallel"
    if order not in ("sequential", "parallel"):
        raise HerrError(f"'Order: {order}' under '## Gates' is neither sequential nor parallel")
    workers = 1 if order == "sequential" else len(gates)

    def run(item: tuple[str, str]) -> tuple[str, object, str]:
        name, command = item
        if name in needs and not (project.root / needs[name]).exists():
            return name, None, ""
        # Its own process group, so a timeout ends the whole gate and not only the shell.
        group = {"start_new_session": True} if os.name == "posix" else {}
        process = subprocess.Popen(command, shell=True, cwd=project.root, stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, text=True, errors="replace", **group)
        try:
            output = process.communicate(timeout=timeout)[0]
            return name, process.returncode, output.strip()
        except subprocess.TimeoutExpired:
            if group:
                os.killpg(process.pid, 9)
            elif os.name == "nt":  # kill() ends only the shell there; taskkill /T ends what it started
                try:
                    subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True,
                                   check=False, timeout=30)
                except (OSError, subprocess.TimeoutExpired):
                    pass  # kill() below still ends the shell
            process.kill()
            process.stdout.close()  # never read on: a child the gate detached may hold the pipe open
            process.wait()
            return name, f"timeout after {timeout} s", ""

    results: dict[str, str] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        for name, code, output in pool.map(run, gates.items()):
            if code is None:
                results[name] = "not run"
                print(f"  {name}: not run ({needs[name]} is absent from this checkout)")
                continue
            results[name] = "pass" if code == 0 else "FAIL"
            print(f"  {name}: {results[name]} (exit {code})")
            if code != 0:
                for line in output.splitlines()[-10:]:
                    print(f"    {line}")
    added = project.added_secrets()
    if added is not None:
        results["added secrets"] = "FAIL" if added else "pass"
        print(f"  added secrets: {results['added secrets']}" + "".join(f"\n    {item}" for item in added))
        if getattr(project, "unscanned", None):
            print("    not scanned: " + ", ".join(sorted(project.unscanned)))
    untracked = project.untracked()
    if untracked:
        print(f"  NOTE: {len(untracked)} untracked file(s) that checks listing files through git do "
              f"not read; stage them if they belong to this change: {', '.join(untracked[:5])}")
    return results


# Commands -------------------------------------------------------------------------------------

BUNDLE = Path(__file__).resolve().parent
# Bundle file to the project path init copies it to.
LIVE_FILES = {
    "templates/HERR_PROJECT.md": "HERR_PROJECT.md",
    "templates/WORK_QUEUE.md": "WORK_QUEUE.md",
    "CLAUDE.md.template": "CLAUDE.md",
    "skills/herr-cycles/SKILL.md": ".claude/skills/herr-cycles/SKILL.md",
}


def template_placeholders_left(project: Project) -> list[str]:
    """Placeholders from the bundle's templates still standing in the live files init copied. Only
    the template's own placeholders count, so a project's own <file> notation is never flagged, and
    neither is notation the method itself uses (anything in HERR_CORE.md, such as <what changed>)."""
    method = set(ANGLE_PLACEHOLDER.findall((BUNDLE / "HERR_CORE.md").read_text(encoding="utf-8")))
    errors: list[str] = []
    for source, target in {**LIVE_FILES, "AGENTS.md.template": "AGENTS.md"}.items():
        live = project.root / target
        if target == "HERR_PROJECT.md" or not live.is_file() or not (BUNDLE / source).is_file():
            continue
        # Whitespace is normalised, so a placeholder may span lines or be rewrapped; one the template
        # writes as a whole code span counts only while it still is one (`tool <path>` is the project's).
        template, text = (re.sub(r"\s+", " ", COMMENT.sub("", file.read_text(encoding="utf-8")))
                          for file in (BUNDLE / source, live))
        for placeholder in sorted(set(re.findall(r"`<[A-Za-z][^<>]*>`|<[A-Za-z][^<>]*>", template))):
            if placeholder.strip("`") not in method and placeholder in text:
                errors.append(f"{target} still has the template placeholder {placeholder.strip('`')}")
    return errors


def cmd_init(project: Project, args) -> int:
    files = dict(LIVE_FILES)
    if args.agents:
        files["AGENTS.md.template"] = "AGENTS.md"
    for source, target in files.items():
        destination = project.root / target
        if destination.exists():
            print(f"  kept   {target} (exists; compare it with Project_Instructions/{source})")
            continue
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes((BUNDLE / source).read_bytes())
        print(f"  copied {target}")
    print("Next: fill in every <...> placeholder, keep CLAUDE.md to one screen, then run "
          "`python Project_Instructions/herr.py check`.")
    return 0


def cmd_check(project: Project, _args) -> int:
    errors: list[str] = []
    if not project.project_file.is_file():
        errors.append("HERR_PROJECT.md is missing; copy it from Project_Instructions/templates/")
    else:
        text = COMMENT.sub("", project.project_file.read_text(encoding="utf-8"))
        for placeholder in sorted(set(ANGLE_PLACEHOLDER.findall(text))):
            errors.append(f"HERR_PROJECT.md still has the placeholder {placeholder}")
        try:
            project.gates()
        except HerrError as exc:
            errors.append(str(exc))
        # The line in any Markdown dress (bold, a list item, a leading v); the number alone is compared.
        named = re.search(r"(?im)^[^\w\n]*HERR bundle version[^\w\n]*v?([\d.]*\d|)", text)
        if named and named.group(1) != VERSION:
            errors.append(f"HERR_PROJECT.md names bundle {named.group(1) or '(none)'}, but Project_Instructions/ holds "
                          f"{VERSION}; follow UPGRADING.md, then update the line")
    if not project.queue.is_file():
        errors.append("WORK_QUEUE.md is missing; copy it from Project_Instructions/templates/")
    for name, target in project.targets().items():
        if not (target.isascii() and target.isdigit() and 1 <= int(target) <= 100):
            errors.append(f"HERR_PROJECT.md: the target {target!r} of {name} is not a number from 1 to 100")
    errors.extend(template_placeholders_left(project))
    errors.extend(validate(project) + validate_scores(project))
    for error in errors:
        print(f"ERROR: {error}")
    print("HERR setup: " + ("incomplete" if errors else "ready"))
    return 1 if errors else 0


def cmd_status(project: Project, _args) -> int:
    rows = project.rows()
    handoff = project.root / "HANDOFF.md"
    if handoff.is_file():  # a stopped session's note to the next one (HERR_CORE.md §4)
        print("HANDOFF.md exists: read it first.")  # named, not echoed: its text is not scanned
    print("Open cycle: " + ("; ".join(f"{r['cycle']} ({r['lever']})" for r in project.open_cycles(rows)) or "none"))
    print(f"Next cycle number: {project.next_id(rows)[:-4]}")
    outcomes = [r for r in rows if r.get("type") == "outcome"][-5:]
    fired = lambda r: " (falsifier fired)" if r.get("falsifierFired") and r["outcome"] == "improved" else ""
    print("Last outcomes: " + (", ".join(f"{r['cycle']} {r['outcome']}{fired(r)}" for r in outcomes) or "none"))
    items = project.open_items()
    print("WORK_QUEUE.md: missing" if items is None else f"Open queue items: {len(items)}")
    for item in (items or [])[:3]:
        print(f"  {item[:120]}")
    scores = project.rows(project.scores)
    finals = final_scores(scores)
    if finals:
        last = list(finals)[-1]
        print(f"Scores, round {last}: " + ", ".join(f"{d} {v['score']}" for d, v in finals[last].items()))
        # A gap a cycle has taken since the round stays taken until the next round rescores it.
        scored_at = max(str(r.get("at", "")) for r in scores if r.get("round") == last)
        taken = {r["dimension"] for r in rows if r.get("type") == "registered"
                 and r.get("dimension") and str(r.get("at", "")) >= scored_at}
        targets = {d: int(t) for d, t in project.targets().items() if t.isascii() and t.isdigit()}
        short = {d: v for d, v in finals[last].items() if v["score"] < targets.get(d, 100)}
        unscored = set(project.dimensions()) - set(finals[last])
        below = {d: v for d, v in short.items() if d not in taken}
        if items:
            pass
        elif unscored:
            print(f"Queue empty. Round {last} is not complete: {', '.join(sorted(unscored))} has no "
                  "challenged score yet.")
        elif not short:
            print("Queue empty and every dimension is at its target: the run ends.")
        elif below:
            name = min(below, key=lambda d: below[d]["score"])
            print(f"Queue empty. Next gap: {name} ({below[name]['score']}): {below[name]['gap']}")
        elif taken:
            print(f"Queue empty. Every gap has a cycle since round {last}: score a new round next.")
    return 0


def cmd_register(project: Project, args) -> int:
    rows = project.rows()
    current = ", ".join(r["cycle"] for r in project.open_cycles(rows))
    if current:
        raise HerrError(f"{current} is still open; close it before registering another")
    cycle = project.next_id(rows)
    fields = {"target": args.target, "lever": args.lever,
              "prediction": args.prediction, "falsifier": args.falsifier}
    for name, value in fields.items():
        if not value.strip():
            raise HerrError(f"--{name} is empty")
    row = {"type": "registered", "cycle": cycle, "at": now(), "actor": args.actor, **fields}
    if project.project_file.is_file():
        row["gatesHash"], row["gateTable"] = project.gates_hash(), project.gates_hash(paths=False)
        earlier = [r for r in rows if r.get("type") == "registered" and r.get("gatesHash")][-1:]
        # Weakened between cycles is seen too. The table alone is compared where the earlier row has it:
        # a needed path present in one clone and absent in another is not a changed table.
        field = "gateTable" if earlier and "gateTable" in earlier[0] else "gatesHash"
        if earlier and earlier[0][field] != row[field]:
            row["gatesChangedSince"] = earlier[0]["cycle"]
    if args.dimension:
        known_dimension(project, args.dimension)
        row["dimension"] = args.dimension
    record = project.record_path(cycle)
    stray = sorted(project.cycles.glob(f"{cycle[:-4]}*.md"))
    if stray:
        raise HerrError(f"{stray[0]} already exists; the ledger and the records disagree")
    project.append(row)
    text = RECORD_TEMPLATE.format(**row)
    if args.dimension:
        text = text.replace("- **Lever:**", f"- **Dimension:** {args.dimension}\n- **Lever:**", 1)
    record.write_text(text, encoding="utf-8", newline="\n")
    print(f"Registered {cycle}. Fill in {record.relative_to(project.root).as_posix()} as you go.")
    if "gatesChangedSince" in row:
        print(f"Note: the gate table is not the one {row['gatesChangedSince']} was registered under.")
    return 0


def cmd_gates(project: Project, _args) -> int:
    results = run_gates(project)
    passed = gates_hold(results)
    skipped = [name for name, value in results.items() if value == "not run"]
    print("Gates: " + ("FAIL" if not passed else f"pass, {', '.join(skipped)} not run" if skipped
                       else "all pass"))
    return 0 if passed else 1


def gates_hold(results: dict) -> bool:
    """No gate failed and at least one of the project's own ran: 'not run' is neither a pass nor a
    failure, and the built-in secret scan alone does not make a gate run."""
    ran = [value for name, value in results.items() if name != "added secrets"]
    return "pass" in ran and all(value in ("pass", "not run") for value in results.values())


def cmd_close(project: Project, args) -> int:
    rows = project.rows()
    closed = {r["cycle"] for r in rows if r.get("type") == "outcome"}
    open_rows = {r["cycle"]: r for r in rows if r.get("type") == "registered" and r["cycle"] not in closed}
    if not open_rows:
        raise HerrError("no open cycle to close")
    if args.cycle not in (None, *open_rows) or (len(open_rows) > 1 and not args.cycle):
        raise HerrError("say which open cycle to close with --cycle, and close only your own: "
                        + ", ".join(open_rows))
    current = open_rows[args.cycle or next(iter(open_rows))]
    cycle = current["cycle"]
    record = project.record_path(cycle)
    lost = not record.is_file()
    if lost:
        if not (args.no_gates and args.outcome == "blocked"):
            raise HerrError(f"{record} is missing; restore it, or end the cycle with "
                            "`close --outcome blocked --fired no --no-gates --measured \"record lost\"`")
        relative = record.relative_to(project.root).as_posix()
        if project.git("cat-file", "-e", f"HEAD:{relative}") is not None:
            raise HerrError(f"{record.name} is committed; restore it with `git checkout -- {relative}`")
    # A lost record is replaced only once every other check has passed, after the outcome row.
    stub = (f"# {cycle}: {current.get('lever', '')}\n\nRegistered {current.get('at')} by "
            f"{current.get('actor')}.\n\n- **Target:** {current.get('target', '')}\n- **Prediction:** "
            f"{current.get('prediction', '')}\n- **Falsifier:** {current.get('falsifier', '')}\n\nThe record "
            "written at registration was lost before it was committed; this one was written at close.\n")
    text = stub if lost else record.read_text(encoding="utf-8")
    unfilled = [] if lost else BRACKET_PLACEHOLDER.findall(text)
    if unfilled:
        raise HerrError(f"{record.name} still has unfilled fields: {', '.join(unfilled[:3])}")
    if not args.measured.strip():
        raise HerrError("--measured is empty")
    despite = args.outcome == "improved" and args.fired == "yes"
    if despite and not (args.despite or "").strip():
        raise HerrError("the falsifier fired, so the prediction was wrong; record the outcome as it is, or "
                        "say with --despite \"<reason>\" why the target improved all the same")
    found = secret_shapes(text)
    if found:
        raise HerrError(f"{record.name} holds what looks like a {found[0]}; replace the value with a "
                        "reference before closing")
    if args.no_gates:
        if args.outcome != "blocked":
            raise HerrError("--no-gates is allowed only with --outcome blocked")
        gates: dict[str, str] = {}
    else:
        project.gates()
        changed = current.get("gatesHash") not in (None, project.gates_hash())
        if changed and not (args.gates_changed or "").strip():
            if current.get("gateTable") == project.gates_hash(paths=False):
                raise HerrError("a gate's needed path was present when this cycle was registered and is absent "
                                "here, or the reverse, so the gates that can run differ; the table itself is "
                                "unchanged. If that is expected in this checkout, close with --gates-changed "
                                "\"<which path and why>\"")
            raise HerrError("the gate table in HERR_PROJECT.md changed since this cycle was registered; "
                            "a change must not weaken the gates that judge it. If the change is meant, "
                            "close with --gates-changed \"<what changed and why>\"")
        gates = run_gates(project)
        if args.outcome == "improved" and not gates_hold(gates):
            raise HerrError("a gate failed or none ran, so the outcome cannot be 'improved'; fix it or "
                            "record the outcome as it is")
    row = {"type": "outcome", "cycle": cycle, "at": now(), "actor": args.actor,
           "outcome": args.outcome, "falsifierFired": args.fired == "yes",
           "measured": args.measured, "gates": gates,
           "record": record.relative_to(project.root).as_posix()}
    if not args.no_gates and changed:
        row["gatesChanged"] = args.gates_changed
    if despite:
        row["despite"] = args.despite
    if lost:
        row["recordLost"] = True
    project.append(row)
    if lost:
        record.write_text(stub, encoding="utf-8", newline="\n")
    with record.open("a", encoding="utf-8", newline="\n") as out:
        gate_text = ", ".join(f"{k} {v}" for k, v in gates.items()) or "not run (blocked)"
        untracked = project.untracked() if gates else []
        if untracked:
            gate_text += f" ({len(untracked)} untracked file(s) not read by git-listed checks)"
        if "gatesChanged" in row:
            gate_text += f". The gate table changed during this cycle: {args.gates_changed}"
        fired = args.fired + (f" (improved all the same: {args.despite})" if despite else "")
        out.write(f"\n## Outcome\n\n**{args.outcome}**; falsifier fired: {fired}. "
                  f"Measured: {args.measured}\n\nGates at close: {gate_text}.\n")
    print(f"Closed {cycle} as {args.outcome}.")
    return 0


def cmd_correct(project: Project, args) -> int:
    rows = project.rows()
    if not any(r.get("type") == "registered" and r.get("cycle") == args.cycle for r in rows):
        raise HerrError(f"{args.cycle} is not in the ledger")
    project.append({"type": "correction", "cycle": args.cycle, "at": now(),
                    "actor": args.actor, "note": args.note})
    print(f"Correction appended for {args.cycle}.")
    return 0


def validate(project: Project) -> list[str]:
    errors: list[str] = []
    try:
        rows = project.rows()
    except HerrError as exc:
        return [str(exc)]
    for file in sorted(project.ledger_dir.glob("*.jsonl")):
        if any(row.get("cycle") != file.stem for row in project.rows(file)):
            errors.append(f"ledger/{file.name}: holds a row for another cycle")
    registered: set[str] = set()
    closed: set[str] = set()
    # A row is never edited, so a correction that says herr:allow is how a guessed shape in it is excused.
    allowed = {str(row.get("cycle")) for row in rows
               if row.get("type") == "correction" and "herr:allow" in str(row.get("note", ""))}
    for number, row in enumerate(rows, 1):
        kind, cycle = row.get("type"), str(row.get("cycle", ""))
        where = f"ledger row {number}"
        for label in row_secrets(row):
            if label in GUESSED and cycle in allowed:
                continue
            errors.append(f"{where}: holds what looks like a {label}; if it is none, say so with "
                          f"`correct --cycle {cycle} --note \"herr:allow <why>\"`" if label in GUESSED
                          else f"{where}: holds what looks like a {label}")
        if kind not in TYPES:
            errors.append(f"{where}: unknown type {kind!r}")
            continue
        if not CYCLE_ID.match(cycle):
            errors.append(f"{where}: bad cycle ID {cycle!r}")
            continue
        if kind == "registered":
            if cycle in registered:
                errors.append(f"{where}: {cycle} registered twice")
            registered.add(cycle)
            if "-" in cycle[5:] and not row.get("gatesHash") and project.project_file.is_file():
                errors.append(f"{where}: {cycle} has no gatesHash, so a changed gate table would go unseen")
        elif cycle not in registered:
            errors.append(f"{where}: {kind} for unregistered {cycle}")
        elif kind == "outcome":
            if cycle in closed:
                errors.append(f"{where}: {cycle} closed twice")
            closed.add(cycle)
            if row.get("outcome") not in OUTCOMES:
                errors.append(f"{where}: unknown outcome {row.get('outcome')!r}")
            gates = row.get("gates") or {}
            if row.get("outcome") == "improved" and not gates_hold(gates):
                errors.append(f"{where}: {cycle} is 'improved' without every gate passing")
    return errors


# Scores -----------------------------------------------------------------------------------------

def known_dimension(project: Project, name: str) -> None:
    dimensions = project.dimensions()
    if name not in dimensions:
        raise HerrError(f"{name!r} is not a dimension in HERR_PROJECT.md; known: "
                        + (", ".join(dimensions) or "none (add a '## Dimensions' table)"))


def final_scores(rows: list[dict]) -> dict[str, dict[str, dict]]:
    """Round to dimension to the standing score: the lower of self and challenge. Only dimensions
    whose challenge is in are listed; rounds keep the order they first appear in."""
    selfs = {(r["round"], r["dimension"]): r for r in rows if r.get("type") == "self"}
    finals: dict[str, dict[str, dict]] = {}
    for row in rows:
        if row.get("type") != "challenge":
            continue
        own = selfs.get((row["round"], row["dimension"]))
        if not own:
            continue
        standing = row if row["score"] <= own["score"] else own
        finals.setdefault(row["round"], {})[row["dimension"]] = {
            "score": standing["score"], "self": own["score"], "challenge": row["score"],
            "gap": standing.get("gap", ""), "reference": own.get("reference", "")}
    return finals


def previous_final(rows: list[dict], round_: str, dimension: str) -> int | None:
    finals = final_scores(rows)
    earlier = [r for r in finals if r != round_ and dimension in finals[r]]
    return finals[earlier[-1]][dimension]["score"] if earlier else None


def find(rows: list[dict], kind: str, round_: str, dimension: str) -> list[dict]:
    return [r for r in rows if r.get("type") == kind and r.get("round") == round_
            and r.get("dimension") == dimension]


def score_row(project: Project, args, kind: str) -> dict:
    known_dimension(project, args.dimension)
    if not 0 <= args.score <= 100:
        raise HerrError("--score must be between 0 and 100")
    if not args.evidence.strip():
        raise HerrError("--evidence is empty: a score without evidence is not a score")
    if args.score < 100 and not (args.gap or "").strip():
        raise HerrError("--gap is required below 100: name what keeps the dimension from 100")
    if not args.round.strip():
        raise HerrError("--round is empty")
    row = {"type": kind, "round": args.round, "dimension": args.dimension, "score": args.score,
           "at": now(), "actor": args.actor, "evidence": args.evidence}
    if args.gap:
        row["gap"] = args.gap
    return row


def cmd_score(project: Project, args) -> int:
    rows = project.rows(project.scores)
    row = score_row(project, args, "self")
    if find(rows, "self", args.round, args.dimension):
        raise HerrError(f"{args.dimension} already has a self-score in round {args.round}")
    before = previous_final(rows, args.round, args.dimension)
    if before is not None and args.score > before and not (args.reference or "").strip():
        raise HerrError(f"{args.dimension} rises from {before} to {args.score}: --reference must name "
                        "the change that raised it (a commit, cycle ID or release)")
    if args.reference:
        row["reference"] = args.reference
    project.append(row, project.scores)
    print(f"Self-scored {args.dimension} {args.score} in round {args.round}. A different actor "
          "now challenges it with `herr.py challenge`.")
    return 0


def cmd_challenge(project: Project, args) -> int:
    rows = project.rows(project.scores)
    row = score_row(project, args, "challenge")
    own = find(rows, "self", args.round, args.dimension)
    if not own:
        raise HerrError(f"{args.dimension} has no self-score in round {args.round} to challenge")
    if own[0]["actor"] == args.actor:
        raise HerrError("the challenger must be a different actor from the self-scorer "
                        "(set --actor or HERR_ACTOR)")
    if find(rows, "challenge", args.round, args.dimension):
        raise HerrError(f"{args.dimension} is already challenged in round {args.round}")
    project.append(row, project.scores)
    standing = min(args.score, own[0]["score"])
    print(f"Challenged {args.dimension}: self {own[0]['score']}, challenge {args.score}; {standing} stands.")
    return 0


def render_scorecard(project: Project) -> str:
    rows = project.rows(project.scores)
    finals = final_scores(rows)
    dimensions = project.dimensions()
    complete = [r for r in finals if set(dimensions) <= set(finals[r])]
    lines = ["# Scorecard", "",
             "<!-- Generated by `herr.py scorecard` from HERR_Cycles/scores.jsonl. Do not edit. -->", ""]
    if not complete:
        lines.append("No complete round yet: every dimension needs a self-score and a challenge.")
        return "\n".join(lines) + "\n"
    current = complete[-1]
    previous = complete[-2] if len(complete) > 1 else None
    lines += [f"Round **{current}**" + (f", against round {previous}." if previous else ", the first."),
              "Each score is the lower of the self-score and an independent challenge. The gap is what keeps",
              "the dimension from 100: it is the reference for the next improvement.", "",
              "| Dimension | Score | Change | Self / challenge | Gap | Reference |",
              "|---|---|---|---|---|---|"]
    for name in dimensions:
        now_ = finals[current][name]
        before = finals[previous][name]["score"] if previous and name in finals[previous] else None
        change = "new" if before is None else f"{now_['score'] - before:+d}"
        cell = lambda text: (text or "").replace("|", "/").replace("\n", " ")
        lines.append(f"| {name} | {now_['score']} | {change} | {now_['self']} / {now_['challenge']} | "
                     f"{cell(now_['gap']) or 'None.'} | {cell(now_['reference']) or '-'} |")
    return "\n".join(lines) + "\n"


def cmd_scorecard(project: Project, args) -> int:
    text = render_scorecard(project)
    if args.check:
        current = project.scorecard.read_text(encoding="utf-8") if project.scorecard.is_file() else ""
        if current.replace("\r\n", "\n") != text:
            print("SCORECARD.md is out of date: run `herr.py scorecard`")
            return 1
        print("SCORECARD.md is current")
        return 0
    project.scorecard.write_text(text, encoding="utf-8", newline="\n")
    print(f"Wrote {project.scorecard.name}")
    return 0


def validate_scores(project: Project) -> list[str]:
    try:
        rows = project.rows(project.scores)
    except HerrError as exc:
        return [str(exc)]
    errors: list[str] = []
    seen: dict[tuple, dict] = {}
    for number, row in enumerate(rows, 1):
        where = f"scores row {number}"
        for label in row_secrets(row):
            errors.append(f"{where}: holds what looks like a {label}")
        kind, key = row.get("type"), (row.get("round"), row.get("dimension"))
        if kind not in SCORE_TYPES:
            errors.append(f"{where}: unknown type {kind!r}")
            continue
        score = row.get("score")
        if not isinstance(score, int) or not 0 <= score <= 100:
            errors.append(f"{where}: score {score!r} is not an integer from 0 to 100")
        if not str(row.get("evidence", "")).strip():
            errors.append(f"{where}: no evidence")
        if (kind, key) in seen:
            errors.append(f"{where}: a second {kind} for {key[1]} in round {key[0]}")
        if kind == "challenge":
            own = seen.get(("self", key))
            if not own:
                errors.append(f"{where}: challenge before any self-score for {key[1]} in round {key[0]}")
            elif own.get("actor") == row.get("actor"):
                errors.append(f"{where}: {key[1]} in round {key[0]} was challenged by its own scorer")
        seen[(kind, key)] = row
    return errors


def cmd_validate(project: Project, _args) -> int:
    errors = validate(project) + validate_scores(project)
    for error in errors:
        print(f"ERROR: {error}")
    print("Ledgers: " + ("invalid" if errors else "valid"))
    return 1 if errors else 0


def main(argv: list[str] | None = None) -> int:
    cli = argparse.ArgumentParser(prog="herr.py", description=f"HERR {VERSION} helper")
    cli.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1],
                     help="project root (default: the parent of Project_Instructions/)")
    cli.add_argument("--actor", default=os.environ.get("HERR_ACTOR", "agent"))
    sub = cli.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init", help="copy the live files into the project; never overwrites")
    init.add_argument("--agents", action="store_true", help="also copy AGENTS.md for other agents")
    sub.add_parser("check", help="check the setup is complete")
    sub.add_parser("status", help="open cycle, outcomes, queue, scores and the next gap")
    reg = sub.add_parser("register", help="open a cycle: target, lever, prediction, falsifier")
    for name in ("target", "lever", "prediction", "falsifier"):
        reg.add_argument(f"--{name}", required=True)
    reg.add_argument("--dimension", help="the scorecard dimension this cycle aims to raise")
    sub.add_parser("gates", help="run every gate in HERR_PROJECT.md, read exit codes")
    close = sub.add_parser("close", help="run the gates and record the outcome")
    close.add_argument("--outcome", required=True, choices=OUTCOMES)
    close.add_argument("--fired", required=True, choices=("yes", "no"))
    close.add_argument("--measured", required=True)
    close.add_argument("--no-gates", action="store_true")
    close.add_argument("--cycle", help="the cycle to close; required when a merge left several open")
    close.add_argument("--despite", help="required for improved with --fired yes: why the target "
                       "improved although the prediction was wrong")
    close.add_argument("--gates-changed", help="required when the gate table changed since "
                       "registration: what changed and why")
    correct = sub.add_parser("correct", help="append a correction; never edit the ledger")
    correct.add_argument("--cycle", required=True)
    correct.add_argument("--note", required=True)
    sub.add_parser("validate", help="check both ledgers are well formed")
    for name in ("score", "challenge"):
        scoring = sub.add_parser(name, help=f"record a {name} for one dimension in a round")
        scoring.add_argument("--dimension", required=True)
        scoring.add_argument("--score", required=True, type=int)
        scoring.add_argument("--evidence", required=True)
        scoring.add_argument("--gap")
        scoring.add_argument("--round", required=True, help="the release or label this round scores")
        if name == "score":
            scoring.add_argument("--reference", help="the change that raised the score")
    card = sub.add_parser("scorecard", help="write SCORECARD.md, or --check it is current")
    card.add_argument("--check", action="store_true")
    args = cli.parse_args(argv)
    project = Project(args.root.resolve())
    handler = globals()[f"cmd_{args.command}"]
    try:
        return handler(project, args)
    except HerrError as exc:
        print(f"REFUSED: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
