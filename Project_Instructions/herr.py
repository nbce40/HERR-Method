#!/usr/bin/env python3
"""HERR 3.2 helper: register and close cycles, run the gates and check the setup.

Commands (run from anywhere; the project root is the parent of this file's folder):

  herr.py init [--agents]           copy the live files into the project; never overwrites
  herr.py check                     setup is complete: HERR_PROJECT.md filled, gates listed
  herr.py status                    open cycle, last outcomes, next ID, top of WORK_QUEUE.md
  herr.py register --target T --lever L --prediction P --falsifier F [--claim]
  herr.py gates                     run every gate in HERR_PROJECT.md, read exit codes
  herr.py close --outcome W --fired yes|no --measured M [--no-gates]
  herr.py correct --cycle EVAL-NNNN --note N
  herr.py validate                  the ledger and the score ledger are well formed
  herr.py score --dimension D --score N --evidence E [--gap G] [--reference R] --round R
  herr.py challenge --dimension D --score N --evidence E [--gap G] --round R
  herr.py scorecard [--check]       write SCORECARD.md from the score ledger, or check it is current

The ledger (HERR_Cycles/ledger.jsonl) is append-only and holds fields; the record file
(HERR_Cycles/EVAL-NNNN.md) is the one account of a cycle. Scores live in their own append-only file
(HERR_Cycles/scores.jsonl): per round and dimension, a self-score, then a challenge by another actor;
the lower one stands. Standard library only.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

VERSION = "3.2.0"
OUTCOMES = ("improved", "no-change", "worsened", "unmeasurable", "blocked")
TYPES = ("registered", "outcome", "correction")
SCORE_TYPES = ("self", "challenge")
CYCLE_ID = re.compile(r"^EVAL-\d{4,}$")
# An unfilled field: <...> in project files, [...] containing a letter in record files.
ANGLE_PLACEHOLDER = re.compile(r"<[A-Za-z][^<>\n]*>")
BRACKET_PLACEHOLDER = re.compile(r"\[[^\[\]\n]*[A-Za-z][^\[\]\n]*\](?!\()")
COMMENT = re.compile(r"<!--.*?-->", re.S)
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


def secret_shapes(text: str) -> list[str]:
    return [label for label, pattern in SECRET_SHAPES.items() if pattern.search(text)]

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
        self.ledger = self.cycles / "ledger.jsonl"
        self.scores = self.cycles / "scores.jsonl"
        self.scorecard = root / "SCORECARD.md"
        self.project_file = root / "HERR_PROJECT.md"
        self.queue = root / "WORK_QUEUE.md"

    # Ledger -----------------------------------------------------------------------------------

    def rows(self, path: Path | None = None) -> list[dict]:
        path = path or self.ledger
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

    def append(self, row: dict, path: Path | None = None) -> None:
        found = secret_shapes(json.dumps(row, ensure_ascii=False))
        if found:
            raise HerrError(f"the {row.get('type')} row holds what looks like a {found[0]}; store a "
                            "reference to the secret, never its value")
        self.cycles.mkdir(parents=True, exist_ok=True)
        lock = self.cycles / ".lock"
        try:
            handle = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError as exc:
            raise HerrError(f"{lock} exists: another herr.py is writing. If none is running, "
                            "delete the file and retry.") from exc
        try:
            with (path or self.ledger).open("a", encoding="utf-8", newline="\n") as out:
                out.write(json.dumps(row, ensure_ascii=False) + "\n")
        finally:
            os.close(handle)
            lock.unlink(missing_ok=True)

    def open_cycle(self, rows: list[dict]) -> dict | None:
        closed = {r["cycle"] for r in rows if r.get("type") == "outcome"}
        open_rows = [r for r in rows if r.get("type") == "registered" and r["cycle"] not in closed]
        return open_rows[-1] if open_rows else None

    def next_id(self, rows: list[dict]) -> str:
        cycles = [str(r.get("cycle", "")) for r in rows if r.get("type") == "registered"]
        cycles += self.claimed_elsewhere()
        numbers = [int(c.split("-")[1]) for c in cycles if CYCLE_ID.match(c)]
        return f"EVAL-{(max(numbers) + 1 if numbers else 1):04d}"

    # Git ----------------------------------------------------------------------------------------

    def git(self, *args: str) -> str | None:
        """Output of a git command run in the project root, or None outside a usable repository."""
        try:
            done = subprocess.run(["git", *args], cwd=self.root, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", check=False)
        except OSError:
            return None
        return done.stdout if done.returncode == 0 else None

    def claimed_elsewhere(self) -> list[str]:
        """Cycle IDs registered in any commit on any branch, so parallel worktrees never reuse one."""
        log = self.git("log", "--all", "--format=", "-p", "--unified=0", "--",
                       "HERR_Cycles/ledger.jsonl") or ""
        cycles = []
        for line in log.splitlines():
            if line.startswith("+{"):
                try:
                    row = json.loads(line[1:])
                except json.JSONDecodeError:
                    continue
                if row.get("type") == "registered":
                    cycles.append(str(row.get("cycle", "")))
        return cycles

    def untracked(self) -> list[str]:
        """Files git does not track (ignored files and HERR_Cycles/ aside): checks that list files
        through git do not read them, so a gate run does not cover them."""
        out = self.git("ls-files", "--others", "--exclude-standard") or ""
        return [path for path in out.splitlines() if path and not path.startswith("HERR_Cycles/")]

    def record_path(self, cycle: str) -> Path:
        return self.cycles / f"{cycle}.md"

    # Project file -----------------------------------------------------------------------------

    def gates(self) -> dict[str, str]:
        """Gate name to command, from the table under '## Gates' in HERR_PROJECT.md."""
        if not self.project_file.is_file():
            raise HerrError("HERR_PROJECT.md is missing; copy it from Project_Instructions/templates/")
        text = COMMENT.sub("", self.project_file.read_text(encoding="utf-8"))
        match = re.search(r"^## Gates\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
        if not match:
            raise HerrError("HERR_PROJECT.md has no '## Gates' section")
        gates: dict[str, str] = {}
        for line in match.group(1).splitlines():
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if len(cells) < 2 or not cells[1].startswith("`"):
                continue
            gates[cells[0]] = cells[1].strip("`").strip()
        if not gates:
            raise HerrError("HERR_PROJECT.md lists no gate commands under '## Gates'")
        return gates

    def dimensions(self) -> dict[str, str]:
        """Dimension name to what a score of 100 means, from '## Dimensions' in HERR_PROJECT.md.
        Empty when the project scores nothing."""
        if not self.project_file.is_file():
            return {}
        text = COMMENT.sub("", self.project_file.read_text(encoding="utf-8"))
        match = re.search(r"^## Dimensions\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
        found: dict[str, str] = {}
        for line in (match.group(1).splitlines() if match else []):
            if not line.strip().startswith("|"):
                continue
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if len(cells) < 2 or not cells[0] or not cells[1] or cells[0] == "Dimension" \
                    or set(cells[0]) <= set("-: "):
                continue
            found[cells[0]] = cells[1]
        return found


def run_gates(project: Project) -> dict[str, str]:
    gates = project.gates()

    def run(item: tuple[str, str]) -> tuple[str, int, str]:
        name, command = item
        done = subprocess.run(command, shell=True, cwd=project.root, capture_output=True,
                              text=True, errors="replace", check=False)
        return name, done.returncode, (done.stdout + done.stderr).strip()

    results: dict[str, str] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(gates)) as pool:
        for name, code, output in pool.map(run, gates.items()):
            results[name] = "pass" if code == 0 else "FAIL"
            print(f"  {name}: {results[name]} (exit {code})")
            if code != 0:
                for line in output.splitlines()[-10:]:
                    print(f"    {line}")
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
        template = COMMENT.sub("", (BUNDLE / source).read_text(encoding="utf-8"))
        text = COMMENT.sub("", live.read_text(encoding="utf-8"))
        for placeholder in sorted(set(ANGLE_PLACEHOLDER.findall(template)) - method):
            if placeholder in text:
                errors.append(f"{target} still has the template placeholder {placeholder}")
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
    if not project.queue.is_file():
        errors.append("WORK_QUEUE.md is missing; copy it from Project_Instructions/templates/")
    errors.extend(template_placeholders_left(project))
    errors.extend(validate(project) + validate_scores(project))
    for error in errors:
        print(f"ERROR: {error}")
    print("HERR setup: " + ("incomplete" if errors else "ready"))
    return 1 if errors else 0


def cmd_status(project: Project, _args) -> int:
    rows = project.rows()
    current = project.open_cycle(rows)
    print(f"Open cycle: {current['cycle'] + ' (' + current['lever'] + ')' if current else 'none'}")
    print(f"Next cycle ID: {project.next_id(rows)}")
    outcomes = [r for r in rows if r.get("type") == "outcome"][-5:]
    print("Last outcomes: " + (", ".join(f"{r['cycle']} {r['outcome']}" for r in outcomes) or "none"))
    if project.queue.is_file():
        items = [line.strip() for line in project.queue.read_text(encoding="utf-8").splitlines()
                 if line.lstrip().startswith("- [ ]")]
        print(f"Open queue items: {len(items)}")
        for item in items[:3]:
            print(f"  {item[:120]}")
    else:
        print("WORK_QUEUE.md: missing")
    scores = project.rows(project.scores)
    finals = final_scores(scores)
    if finals:
        last = list(finals)[-1]
        print(f"Scores, round {last}: " + ", ".join(f"{d} {v['score']}" for d, v in finals[last].items()))
        open_items = project.queue.is_file() and any(
            line.lstrip().startswith("- [ ]") for line in project.queue.read_text(encoding="utf-8").splitlines())
        # A gap a cycle has taken since the round stays taken until the next round rescores it.
        scored_at = max(str(r.get("at", "")) for r in scores if r.get("round") == last)
        taken = {r["dimension"] for r in rows if r.get("type") == "registered"
                 and r.get("dimension") and str(r.get("at", "")) >= scored_at}
        below = {d: v for d, v in finals[last].items() if v["score"] < 100 and d not in taken}
        if open_items:
            pass
        elif below:
            name = min(below, key=lambda d: below[d]["score"])
            print(f"Queue empty. Next gap: {name} ({below[name]['score']}): {below[name]['gap']}")
        elif taken:
            print(f"Queue empty. Every gap has a cycle since round {last}: score a new round next.")
    return 0


def cmd_register(project: Project, args) -> int:
    rows = project.rows()
    current = project.open_cycle(rows)
    if current:
        raise HerrError(f"{current['cycle']} is still open; close it before registering another")
    cycle = project.next_id(rows)
    fields = {"target": args.target, "lever": args.lever,
              "prediction": args.prediction, "falsifier": args.falsifier}
    for name, value in fields.items():
        if not value.strip():
            raise HerrError(f"--{name} is empty")
    row = {"type": "registered", "cycle": cycle, "at": now(), "actor": args.actor, **fields}
    if args.dimension:
        known_dimension(project, args.dimension)
        row["dimension"] = args.dimension
    record = project.record_path(cycle)
    if record.exists():
        raise HerrError(f"{record} already exists; the ledger and the records disagree")
    project.append(row)
    text = RECORD_TEMPLATE.format(**row)
    if args.dimension:
        text = text.replace("- **Lever:**", f"- **Dimension:** {args.dimension}\n- **Lever:**", 1)
    record.write_text(text, encoding="utf-8", newline="\n")
    print(f"Registered {cycle}. Fill in {record.relative_to(project.root).as_posix()} as you go.")
    if args.claim:
        ledger = project.ledger.relative_to(project.root).as_posix()
        if (project.git("add", "--", ledger) is None or project.git(
                "commit", "-m", f"Cycle {cycle} registered", "--", ledger) is None):
            raise HerrError(f"{cycle} is registered, but the claim commit failed; commit {ledger} "
                            "alone by hand before building")
        print(f"Claimed {cycle} in a commit that holds the ledger alone.")
    return 0


def cmd_gates(project: Project, _args) -> int:
    results = run_gates(project)
    passed = all(value == "pass" for value in results.values())
    print("Gates: " + ("all pass" if passed else "FAIL"))
    return 0 if passed else 1


def cmd_close(project: Project, args) -> int:
    rows = project.rows()
    current = project.open_cycle(rows)
    if not current:
        raise HerrError("no open cycle to close")
    cycle = current["cycle"]
    record = project.record_path(cycle)
    if not record.is_file():
        raise HerrError(f"{record} is missing")
    text = record.read_text(encoding="utf-8")
    unfilled = BRACKET_PLACEHOLDER.findall(text)
    if unfilled:
        raise HerrError(f"{record.name} still has unfilled fields: {', '.join(unfilled[:3])}")
    if not args.measured.strip():
        raise HerrError("--measured is empty")
    found = secret_shapes(text)
    if found:
        raise HerrError(f"{record.name} holds what looks like a {found[0]}; replace the value with a "
                        "reference before closing")
    if args.no_gates:
        if args.outcome != "blocked":
            raise HerrError("--no-gates is allowed only with --outcome blocked")
        gates: dict[str, str] = {}
    else:
        gates = run_gates(project)
        if args.outcome == "improved" and any(v != "pass" for v in gates.values()):
            raise HerrError("a gate failed, so the outcome cannot be 'improved'; fix it or record "
                            "the outcome as it is")
    row = {"type": "outcome", "cycle": cycle, "at": now(), "actor": args.actor,
           "outcome": args.outcome, "falsifierFired": args.fired == "yes",
           "measured": args.measured, "gates": gates,
           "record": record.relative_to(project.root).as_posix()}
    project.append(row)
    with record.open("a", encoding="utf-8", newline="\n") as out:
        gate_text = ", ".join(f"{k} {v}" for k, v in gates.items()) or "not run (blocked)"
        untracked = project.untracked() if gates else []
        if untracked:
            gate_text += f" ({len(untracked)} untracked file(s) not read by git-listed checks)"
        out.write(f"\n## Outcome\n\n**{args.outcome}**; falsifier fired: {args.fired}. "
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
    registered: set[str] = set()
    closed: set[str] = set()
    for number, row in enumerate(rows, 1):
        kind, cycle = row.get("type"), str(row.get("cycle", ""))
        where = f"ledger row {number}"
        for label in secret_shapes(json.dumps(row, ensure_ascii=False)):
            errors.append(f"{where}: holds what looks like a {label}")
        if kind not in TYPES:
            errors.append(f"{where}: unknown type {kind!r}")
            continue
        if not CYCLE_ID.match(cycle):
            errors.append(f"{where}: bad cycle ID {cycle!r}")
            continue
        if kind == "registered":
            if cycle in registered:
                errors.append(f"{where}: {cycle} registered twice")
            if registered - closed:
                errors.append(f"{where}: {cycle} registered while {sorted(registered - closed)[0]} is open")
            registered.add(cycle)
        elif cycle not in registered:
            errors.append(f"{where}: {kind} for unregistered {cycle}")
        elif kind == "outcome":
            if cycle in closed:
                errors.append(f"{where}: {cycle} closed twice")
            closed.add(cycle)
            if row.get("outcome") not in OUTCOMES:
                errors.append(f"{where}: unknown outcome {row.get('outcome')!r}")
            gates = row.get("gates") or {}
            if row.get("outcome") == "improved" and (not gates or any(v != "pass" for v in gates.values())):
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
    if any(r.get("type") == "self" and r["round"] == args.round and r["dimension"] == args.dimension
           for r in rows):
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
    own = [r for r in rows if r.get("type") == "self" and r["round"] == args.round
           and r["dimension"] == args.dimension]
    if not own:
        raise HerrError(f"{args.dimension} has no self-score in round {args.round} to challenge")
    if own[0]["actor"] == args.actor:
        raise HerrError("the challenger must be a different actor from the self-scorer "
                        "(set --actor or HERR_ACTOR)")
    if any(r.get("type") == "challenge" and r["round"] == args.round
           and r["dimension"] == args.dimension for r in rows):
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
        for label in secret_shapes(json.dumps(row, ensure_ascii=False)):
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
    init = sub.add_parser("init")
    init.add_argument("--agents", action="store_true", help="also copy AGENTS.md for other agents")
    sub.add_parser("check")
    sub.add_parser("status")
    reg = sub.add_parser("register")
    for name in ("target", "lever", "prediction", "falsifier"):
        reg.add_argument(f"--{name}", required=True)
    reg.add_argument("--claim", action="store_true",
                     help="commit the ledger alone, so parallel worktrees see the cycle ID")
    reg.add_argument("--dimension", help="the scorecard dimension this cycle aims to raise")
    sub.add_parser("gates")
    close = sub.add_parser("close")
    close.add_argument("--outcome", required=True, choices=OUTCOMES)
    close.add_argument("--fired", required=True, choices=("yes", "no"))
    close.add_argument("--measured", required=True)
    close.add_argument("--no-gates", action="store_true")
    correct = sub.add_parser("correct")
    correct.add_argument("--cycle", required=True)
    correct.add_argument("--note", required=True)
    sub.add_parser("validate")
    for name in ("score", "challenge"):
        scoring = sub.add_parser(name)
        scoring.add_argument("--dimension", required=True)
        scoring.add_argument("--score", required=True, type=int)
        scoring.add_argument("--evidence", required=True)
        scoring.add_argument("--gap")
        scoring.add_argument("--round", required=True, help="the release or label this round scores")
        if name == "score":
            scoring.add_argument("--reference", help="the change that raised the score")
    card = sub.add_parser("scorecard")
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
