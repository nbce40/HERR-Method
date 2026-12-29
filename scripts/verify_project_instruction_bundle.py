#!/usr/bin/env python3
"""Verify the HERR bundle: manifest, version, links, placeholders, size budgets and leaks."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "Project_Instructions"
TEXT_SUFFIXES = {".md", ".template", ".json", ".py"}
# Only the method-structural patterns live here; they are safe to publish. Private project names
# are read from a file kept outside the tree and absent from a published copy.
FORBIDDEN_PROJECT_LEAKS = {
    "method evolution script": re.compile(r"Run_HERR_Method_Evolution_Loop"),
    "method evolution history": re.compile(r"HERR_Evolution_\d+"),
    "private IP address": re.compile(r"\b(?:192\.168|10\.\d{1,3})\.\d{1,3}\.\d{1,3}\b"),
}
PRIVATE_LEAK_TERMS = ROOT / ".herr-private-leak-terms"
LINK = re.compile(r"\[[^\]]*\]\(([^)#\s]+)(?:#[^)]*)?\)")
WORDS = re.compile(r"\S+")


def private_leak_patterns(errors: list[str]) -> dict[str, re.Pattern[str]]:
    """Private project names to reject, one regex per line, read from outside the tree."""
    if not PRIVATE_LEAK_TERMS.is_file():
        return {}
    reported = len(errors)
    try:
        contents = PRIVATE_LEAK_TERMS.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        errors.append(f"{PRIVATE_LEAK_TERMS.name} cannot be read as UTF-8: {exc}")
        return {}
    patterns: dict[str, re.Pattern[str]] = {}
    for number, line in enumerate(contents.splitlines(), 1):
        term = line.strip()
        if not term or term.startswith("#"):
            continue
        try:
            patterns[term] = re.compile(term, re.I)
        except re.error as exc:
            errors.append(f"{PRIVATE_LEAK_TERMS.name} line {number} is not a valid pattern: {exc}")
    if not patterns and len(errors) == reported:
        errors.append(f"{PRIVATE_LEAK_TERMS.name} exists but defines no terms; remove it or fill it")
    return patterns


def manifest(errors: list[str]) -> dict:
    try:
        return json.loads((BUNDLE / "HERR_BUNDLE.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"HERR_BUNDLE.json cannot be read: {exc}")
        return {}


def bundle_files() -> set[str]:
    return {p.relative_to(BUNDLE).as_posix() for p in BUNDLE.rglob("*")
            if p.is_file() and "__pycache__" not in p.parts}


def word_count(relative: str) -> int:
    return len(WORDS.findall((BUNDLE / relative).read_text(encoding="utf-8")))


def check(errors: list[str]) -> None:
    data = manifest(errors)
    if not data:
        return
    version = data.get("bundleVersion", "")
    declared = set(data.get("canonicalFiles", []))
    present = bundle_files()
    for name in sorted(declared - present):
        errors.append(f"manifest names {name}, which is missing")
    for name in sorted(present - declared):
        errors.append(f"{name} is in the bundle but not in the manifest")

    changelog = (BUNDLE / "CHANGELOG.md").read_text(encoding="utf-8")
    top = re.search(r"^## (\S+) — (\S+)", changelog, re.M)
    if not top or top.group(1) != version or top.group(2) != data.get("releasedAt"):
        errors.append("the top CHANGELOG heading does not match bundleVersion and releasedAt")

    prose = sorted(n for n in declared & present if Path(n).suffix in {".md", ".template"})
    for name in prose:
        text = (BUNDLE / name).read_text(encoding="utf-8")
        found = re.search(r"(?:HERR bundle version|Version):\s*(\d+\.\d+\.\d+)", text)
        if found and found.group(1) != version:
            errors.append(f"{name} declares version {found.group(1)}, not {version}")
        for target in LINK.findall(text):
            if "://" in target:
                continue
            if not (BUNDLE / Path(name).parent / target).exists():
                errors.append(f"{name} links to {target}, which does not exist")

    budgets = data.get("budgets", {})
    core = word_count("HERR_CORE.md")
    if core > budgets.get("coreWords", 0):
        errors.append(f"HERR_CORE.md has {core} words, over its budget of {budgets.get('coreWords')}")
    # The changelog is history, not instruction: the owner took it out of the count on 2026-12-22.
    total = sum(word_count(n) for n in prose if n != "CHANGELOG.md")
    if total > budgets.get("bundleWords", 0):
        errors.append(f"the bundle's prose has {total} words, over its budget of {budgets.get('bundleWords')}")

    patterns = dict(FORBIDDEN_PROJECT_LEAKS)
    patterns.update(private_leak_patterns(errors))
    for name in sorted(present):
        if Path(name).suffix not in TEXT_SUFFIXES and Path(name).name != "LICENSE":
            continue
        text = (BUNDLE / name).read_text(encoding="utf-8")
        for label, pattern in patterns.items():
            if pattern.search(text):
                errors.append(f"{name} contains a private or project-specific term ({label})")

    print(f"bundle {version}: {len(present)} files, core {core} words, prose {total} words")


def main() -> int:
    errors: list[str] = []
    check(errors)
    for error in errors:
        print(f"ERROR: {error}")
    print("HERR bundle verification: " + ("FAILED" if errors else "passed"))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
