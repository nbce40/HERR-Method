#!/usr/bin/env python3
"""Verify that an adopting project is configured for HERR bundle 2.3.4."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from herr import BUNDLE_VERSION, READABLE_BUNDLE_VERSIONS, unresolved_placeholders, validate_ledger_file


REQUIRED_FILES = [
    "Project_Instructions/HERR_BUNDLE.json",
    "Project_Instructions/00_HERR_IMPROVING_LOOP.md",
    "Project_Instructions/01_HERR_AI_DEVELOPMENT_INSTRUCTIONS.md",
    "Project_Instructions/13_HERR_LEDGER_SCHEMA.json",
    "Project_Instructions/15_HERR_DATA_HANDLING.md",
    "Project_Instructions/herr.py",
    "HERR_GOAL.md",
    "HERR_IMPROVING_LOOP.md",
    "LIVING_SCORECARD.md",
    "HERR_PLAYBOOK.md",
    "HERR_Cycles/cycle-ledger.jsonl",
]
REQUIRED_DIRS = ["HERR_Cycles/cycles", "HERR_Cycles/runs"]
CUSTOMIZED_FILES = ["HERR_GOAL.md", "HERR_IMPROVING_LOOP.md", "LIVING_SCORECARD.md"]
STABLE_IDS = {
    "TERM": re.compile(r"\bTERM-[A-Z0-9][A-Z0-9_-]*\b"),
    "GAP": re.compile(r"\bGAP-[A-Z0-9][A-Z0-9_-]*\b"),
    "GATE": re.compile(r"\bGATE-[A-Z0-9][A-Z0-9_-]*\b"),
    "TRIP": re.compile(r"\bTRIP-[A-Z0-9][A-Z0-9_-]*\b"),
    "APP": re.compile(r"\bAPP-[A-Z0-9][A-Z0-9_-]*\b"),
}


def check_unique_table_ids(text: str, prefix: str, errors: list[str], path: str) -> None:
    pattern = STABLE_IDS[prefix]
    ids: list[str] = []
    for line in text.splitlines():
        if not line.lstrip().startswith("|"):
            continue
        match = pattern.search(line)
        if match:
            ids.append(match.group(0))
    duplicates = sorted({value for value in ids if ids.count(value) > 1})
    if duplicates:
        errors.append(f"{path} repeats {prefix} IDs in registry rows: {', '.join(duplicates)}")


def verify_version_control(project_root: Path, errors: list[str]) -> None:
    try:
        result = subprocess.run(
            ["git", "-C", str(project_root), "rev-parse", "--is-inside-work-tree"],
            capture_output=True, text=True, timeout=5, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        result = None
    if result and result.returncode == 0 and result.stdout.strip() == "true":
        return
    if (project_root / ".hg").is_dir():
        return
    instance = project_root / "HERR_IMPROVING_LOOP.md"
    text = instance.read_text(encoding="utf-8") if instance.is_file() else ""
    if re.search(r"(?im)^Version-control system:\s*(?!git\b|mercurial\b)\S.+$", text) and re.search(r"(?im)^Version-control status command:\s*`[^`]+`", text):
        return
    errors.append("project has no verified Git/Mercurial repository or configured equivalent status command")


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("project_root", nargs="?", type=Path, default=Path.cwd())
    args = cli.parse_args()
    project_root = args.project_root.resolve()
    errors: list[str] = []

    for relative in REQUIRED_FILES:
        if not (project_root / relative).is_file():
            errors.append(f"missing required file: {relative}")
    for relative in REQUIRED_DIRS:
        if not (project_root / relative).is_dir():
            errors.append(f"missing required directory: {relative}")

    bundle_path = project_root / "Project_Instructions" / "HERR_BUNDLE.json"
    if bundle_path.is_file():
        try:
            manifest = json.loads(bundle_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            errors.append(f"HERR_BUNDLE.json is invalid: {exc}")
        else:
            if manifest.get("bundleVersion") != BUNDLE_VERSION:
                errors.append(f"bundle manifest version must be {BUNDLE_VERSION}")

    live_texts: dict[str, str] = {}
    for relative in CUSTOMIZED_FILES:
        path = project_root / relative
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        live_texts[relative] = text
        first_line = text.splitlines()[0].strip() if text.splitlines() else ""
        if first_line.endswith("— TEMPLATE"):
            errors.append(f"{relative} still identifies itself as TEMPLATE")
        if f"HERR bundle version: {BUNDLE_VERSION}" not in text:
            errors.append(f"{relative} does not declare HERR bundle version {BUNDLE_VERSION}")
        placeholders = unresolved_placeholders(text)
        if placeholders:
            preview = ", ".join(repr(value) for value in placeholders[:5])
            errors.append(f"{relative} has unresolved fields: {preview}{' ...' if len(placeholders) > 5 else ''}")

    instance = live_texts.get("HERR_IMPROVING_LOOP.md", "")
    scorecard = live_texts.get("LIVING_SCORECARD.md", "")
    for prefix in ("TERM", "GATE", "TRIP"):
        if not STABLE_IDS[prefix].search(instance):
            errors.append(f"HERR_IMPROVING_LOOP.md has no configured {prefix}-* ID")
        check_unique_table_ids(instance, prefix, errors, "HERR_IMPROVING_LOOP.md")
    for prefix in ("TERM", "GAP", "APP"):
        if not STABLE_IDS[prefix].search(scorecard):
            errors.append(f"LIVING_SCORECARD.md has no configured {prefix}-* ID")
    for required_phrase in ("Minimum meaningful change", "Uncertainty", "Resource limits", "Evidence and retention", "Checkpoint authorization"):
        if required_phrase.lower() not in instance.lower():
            errors.append(f"HERR_IMPROVING_LOOP.md is missing {required_phrase!r}")
    if "locked denominator" not in scorecard.lower() or "scoring anchors" not in scorecard.lower():
        errors.append("LIVING_SCORECARD.md must lock applicability and define project scoring anchors")

    ledger = project_root / "HERR_Cycles" / "cycle-ledger.jsonl"
    if ledger.is_file():
        ledger_errors = validate_ledger_file(ledger)
        errors.extend(f"cycle-ledger.jsonl: {item}" for item in ledger_errors)
        try:
            first = json.loads(next(line for line in ledger.read_text(encoding="utf-8").splitlines() if line.strip()))
        except (StopIteration, json.JSONDecodeError):
            pass
        else:
            if first.get("ledgerId") == "LEDGER-TEMPLATE" or first.get("eventId") == "EVT-00000000000000000000000000000000":
                errors.append("cycle ledger is still the distributable template; run herr.py init-ledger")
            # The ledger is append-only history: its meta row records the bundle that created it and
            # is never rewritten on upgrade. Live state files are migrated and are checked by
            # equality above; the ledger is checked for readability.
            if first.get("bundleVersion") not in READABLE_BUNDLE_VERSIONS:
                errors.append(f"cycle ledger meta bundleVersion {first.get('bundleVersion')!r} is not readable by bundle {BUNDLE_VERSION}")

    verify_version_control(project_root, errors)

    if errors:
        print(f"HERR adoption verification: FAIL ({project_root})")
        for item in errors:
            print(f"ERROR: {item}")
        return 1
    print(f"HERR adoption verification: PASS ({project_root}, bundle {BUNDLE_VERSION})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
