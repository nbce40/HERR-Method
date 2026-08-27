#!/usr/bin/env python3
"""Validate HERR bundle 2.3.3 release integrity and cross-layer coherence."""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "Project_Instructions"
VERSION = "2.3.3"
ESSENTIAL = {
    "README.md", "HERR_BUNDLE.json", "00_HERR_IMPROVING_LOOP.md",
    "01_HERR_AI_DEVELOPMENT_INSTRUCTIONS.md", "04_HERR_SCORECARD_AND_QUALITY_GATES.md",
    "07_HERR_LIVING_SCORECARD_TEMPLATE.md", "08_HERR_GOAL_TEMPLATE.md",
    "09_HERR_IMPROVING_LOOP_INSTANCE_TEMPLATE.md", "10_HERR_EVAL_CYCLE_TEMPLATE.md",
    "11_HERR_RUN_REPORT_TEMPLATE.md", "12_HERR_CYCLE_LEDGER_TEMPLATE.jsonl",
    "13_HERR_LEDGER_SCHEMA.json", "14_HERR_CHANGE_TYPE_REGISTRY.json",
    "15_HERR_DATA_HANDLING.md", "16_HERR_HOST_ADAPTERS.md", "AGENTS.md.template",
    "CLAUDE.md.template", "CHANGELOG.md", "UPGRADING.md", "LICENSE", "herr.py",
    "verify_herr_adoption.py", "skills/herr-cycles/SKILL.md",
}
TRIGGER_FILES = ["README.md", "00_HERR_IMPROVING_LOOP.md", "01_HERR_AI_DEVELOPMENT_INSTRUCTIONS.md", "skills/herr-cycles/SKILL.md"]
# Only the method-structural patterns live here. They name this method's own files, so they are
# safe to publish. The private project names belong to the other half of the check and are
# themselves the thing being protected, so they are read from a file kept outside the tree
# (cycle EVAL-0024) and are absent from a published copy of this repository.
FORBIDDEN_PROJECT_LEAKS = {
    "method evolution script": re.compile(r"Run_HERR_Method_Evolution_Loop"),
    "method evolution history": re.compile(r"HERR_Evolution_\d+"),
}
PRIVATE_LEAK_TERMS = ROOT / ".herr-private-leak-terms"
LIVE_PATHS = {"HERR_GOAL.md", "HERR_IMPROVING_LOOP.md", "LIVING_SCORECARD.md", "HERR_PLAYBOOK.md", "HERR_Cycles/cycle-ledger.jsonl"}


def private_leak_patterns(errors: list[str]) -> dict[str, re.Pattern[str]]:
    """Private project names to reject, one regex per line, read from outside the tree.

    Absence is reported rather than assumed. The failure mode that matters is not a published
    copy running without the list, which has no private names to leak; it is a maintainer
    losing the file and keeping the reassurance that the check is running.
    """
    if not PRIVATE_LEAK_TERMS.is_file():
        return {}
    reported = len(errors)
    patterns: dict[str, re.Pattern[str]] = {}
    # This is the one file a maintainer edits outside the repository's own tooling, and it has to
    # hold non-ASCII, so an "ANSI" or UTF-16 save is the expected accident rather than an exotic
    # one. Report it and carry on: an unreadable list must not take the whole run down with it.
    try:
        contents = PRIVATE_LEAK_TERMS.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        errors.append(f"{PRIVATE_LEAK_TERMS.name} cannot be read as UTF-8: {exc}")
        return {}
    for number, line in enumerate(contents.splitlines(), 1):
        term = line.strip()
        if not term or term.startswith("#"):
            continue
        try:
            patterns[term] = re.compile(term, re.I)
        except re.error as exc:
            # An unreadable term must be reported, never silently skipped and never fatal:
            # a pattern that does not compile is a check the maintainer believes is running.
            errors.append(f"{PRIVATE_LEAK_TERMS.name} line {number} is not a valid pattern: {exc}")
    if not patterns and len(errors) == reported:
        # A file that exists but defines nothing disables the check while the run still passes,
        # which is worse than no file at all: absence is reported, a silent emptying was not.
        errors.append(f"{PRIVATE_LEAK_TERMS.name} exists but defines no terms; remove it or fill it")
    return patterns


def load_herr():
    path = BUNDLE / "herr.py"
    spec = importlib.util.spec_from_file_location("herr_bundle_runtime", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load Project_Instructions/herr.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read(path: Path, errors: list[str]) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        errors.append(f"{path.relative_to(ROOT)} cannot be read as UTF-8: {exc}")
        return ""


def validate_skill(text: str, errors: list[str]) -> None:
    if not text.startswith("---\n") or text.count("---\n") < 2:
        errors.append("herr-cycles skill has invalid YAML frontmatter boundaries")
        return
    frontmatter = text.split("---\n", 2)[1]
    if not re.search(r"(?m)^name:\s+herr-cycles\s*$", frontmatter):
        errors.append("herr-cycles skill must declare name: herr-cycles")
    description = re.search(r"(?m)^description:\s+(.+)$", frontmatter)
    if not description or "machine-learning" not in description.group(1):
        errors.append("herr-cycles description must state the ML-eval trigger boundary")
    if "[replace" in text.lower() or "project gates:" in text.lower():
        errors.append("herr-cycles skill duplicates or placeholders project gate configuration")


def validate_links(relative: str, text: str, errors: list[str]) -> None:
    base = (BUNDLE / relative).parent
    for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", text):
        target = target.strip().split("#", 1)[0]
        if not target or re.match(r"^[a-z]+://", target, re.I) or target.startswith("#"):
            continue
        if "[" in target or "<" in target:
            continue
        if not (base / target).resolve().exists():
            errors.append(f"Project_Instructions/{relative} has broken relative link {target!r}")


def validate_root_readme_contents(canonical: list[str], errors: list[str]) -> None:
    """Every canonical file must appear in the root README's bundle-contents table.

    The table drifted behind the manifest once already (escalation ME-002, cycle EVAL-0006). A
    numeric range such as `07`-`09` counts as representing the files it covers.
    """
    text = read(ROOT / "README.md", errors)
    marker = "## What the copied bundle contains"
    if marker not in text:
        errors.append(f"root README has no {marker!r} section")
        return
    table = text.split(marker, 1)[1].split("\n## ", 1)[0]
    ranges = [(int(low), int(high)) for low, high in re.findall(r"`(\d{2})`\s*[–-]\s*`(\d{2})`", table)]
    for name in canonical:
        if f"`{name}`" in table:
            continue
        number = re.match(r"(\d{2})_", Path(name).name)
        if number and any(low <= int(number.group(1)) <= high for low, high in ranges):
            continue
        errors.append(f"root README bundle-contents table omits canonical file {name}")


def main() -> int:
    errors: list[str] = []
    try:
        manifest = json.loads(read(BUNDLE / "HERR_BUNDLE.json", errors))
    except json.JSONDecodeError as exc:
        manifest = {}
        errors.append(f"HERR_BUNDLE.json invalid JSON: {exc}")
    if manifest.get("bundleVersion") != VERSION:
        errors.append(f"manifest bundleVersion must be {VERSION}")
    if manifest.get("ledgerSchemaVersion") != 2:
        errors.append("manifest ledgerSchemaVersion must be 2")
    canonical = manifest.get("canonicalFiles")
    if not isinstance(canonical, list) or len(canonical) != len(set(canonical)):
        errors.append("manifest canonicalFiles must be a unique array")
        canonical = []
    missing_manifest = ESSENTIAL - set(canonical)
    if missing_manifest:
        errors.append(f"manifest omits essential files: {', '.join(sorted(missing_manifest))}")

    texts: dict[str, str] = {}
    for relative in canonical:
        path = BUNDLE / relative
        if not path.is_file():
            errors.append(f"missing canonical file: Project_Instructions/{relative}")
        else:
            texts[relative] = read(path, errors)
            if path.suffix in {".md", ".template"} or path.name == "SKILL.md":
                validate_links(relative, texts[relative], errors)

    readme = texts.get("README.md", "")
    for live_path in LIVE_PATHS:
        if live_path not in readme:
            errors.append(f"README does not name live path {live_path}")
    for relative in TRIGGER_FILES:
        text = texts.get(relative, "").lower()
        if "run eval 30 cycles" not in text and "run 30 eval cycles" not in text:
            errors.append(f"Project_Instructions/{relative} does not route the 30-cycle trigger")

    combined = "\n".join(texts.values())
    private = private_leak_patterns(errors)
    for label, pattern in {**FORBIDDEN_PROJECT_LEAKS, **private}.items():
        match = pattern.search(combined)
        if match:
            errors.append(f"bundle leaks {label}: {match.group(0)!r}")

    protocol = texts.get("00_HERR_IMPROVING_LOOP.md", "")
    for term in ("baseline-established", "gap-closed", "minimum meaningful change", "uncertainty", "change disposition", "resource-budget", "recover", "cycle-abandoned", "locked"):
        if term.lower() not in protocol.lower():
            errors.append(f"protocol lacks required concept {term!r}")
    if "commit the cycle" in protocol.lower():
        errors.append("protocol assumes commit authorization")

    for relative in ("00_HERR_IMPROVING_LOOP.md", "01_HERR_AI_DEVELOPMENT_INSTRUCTIONS.md", "02_HERR_ENGINEERING_CONTROLS.md", "03_HERR_TASK_BRIEF_TEMPLATE.md", "04_HERR_SCORECARD_AND_QUALITY_GATES.md", "06_HERR_CHANGE_REPORT_TEMPLATE.md", "07_HERR_LIVING_SCORECARD_TEMPLATE.md", "08_HERR_GOAL_TEMPLATE.md", "09_HERR_IMPROVING_LOOP_INSTANCE_TEMPLATE.md", "10_HERR_EVAL_CYCLE_TEMPLATE.md", "11_HERR_RUN_REPORT_TEMPLATE.md", "15_HERR_DATA_HANDLING.md", "16_HERR_HOST_ADAPTERS.md"):
        if VERSION not in texts.get(relative, ""):
            errors.append(f"Project_Instructions/{relative} does not declare release {VERSION}")

    try:
        registry = json.loads(texts.get("14_HERR_CHANGE_TYPE_REGISTRY.json", ""))
    except json.JSONDecodeError as exc:
        registry = {}
        errors.append(f"change-type registry invalid JSON: {exc}")
    change_types = registry.get("changeTypes", [])
    ids = [item.get("id") for item in change_types if isinstance(item, dict)]
    if len(ids) < 13 or len(ids) != len(set(ids)):
        errors.append("change-type registry must contain at least 13 unique IDs")
    for item in change_types:
        if not isinstance(item, dict):
            continue
        for relative, phrase in item.get("phrases", {}).items():
            if phrase not in texts.get(relative, ""):
                errors.append(f"{item.get('id')} missing {phrase!r} in {relative}")

    try:
        schema = json.loads(texts.get("13_HERR_LEDGER_SCHEMA.json", ""))
    except json.JSONDecodeError as exc:
        schema = {}
        errors.append(f"ledger schema invalid JSON: {exc}")
    for definition in ("meta", "runStarted", "registered", "outcome", "cycleAbandoned", "runClosed", "correction"):
        if definition not in schema.get("$defs", {}):
            errors.append(f"ledger schema lacks $defs.{definition}")

    # The repository root carries the MIT grant so a visitor and GitHub's own detection can see it,
    # while the bundle keeps its copy because Project_Instructions/ is what an adopting project
    # copies. Two copies that nothing compares will eventually disagree (cycle EVAL-0033).
    # HERR_BUNDLE.json shipped releasedAt 2026-08-27 against a CHANGELOG dating 2.3.2 to 2026-08-28,
    # wrong for two releases with every gate green, because nothing compared them (cycle EVAL-0029).
    heading = re.search(r"(?m)^## (\S+) [—-] (\d{4}-\d{2}-\d{2})\s*$", texts.get("CHANGELOG.md", ""))
    if not heading:
        errors.append("CHANGELOG.md has no dated release heading to check releasedAt against")
    else:
        version, date = heading.group(1), heading.group(2)
        if version != VERSION:
            errors.append(f"CHANGELOG.md's top entry is {version}, not the released {VERSION}")
        if manifest.get("releasedAt") != date:
            errors.append(f"manifest releasedAt {manifest.get('releasedAt')!r} disagrees with "
                          f"CHANGELOG.md's top entry dated {date}")
    root_license = ROOT / "LICENSE"
    bundle_license = texts.get("LICENSE", "")
    if not root_license.is_file():
        errors.append("LICENSE is missing from the repository root; the published copy would show no licence")
    elif read(root_license, errors) != bundle_license:
        errors.append("LICENSE at the repository root differs from Project_Instructions/LICENSE")
    validate_root_readme_contents(canonical, errors)
    validate_skill(texts.get("skills/herr-cycles/SKILL.md", ""), errors)
    try:
        herr = load_herr()
    except Exception as exc:  # noqa: BLE001 - release verifier reports import failure
        errors.append(f"cannot import ledger runtime: {exc}")
    else:
        ledger_errors = herr.validate_ledger_file(BUNDLE / "12_HERR_CYCLE_LEDGER_TEMPLATE.jsonl", check_stale=False)
        errors.extend(f"ledger template: {item}" for item in ledger_errors)

    for path in (ROOT / "HERR_Loop_AI_Software_Development_Process.md", ROOT / "Engineering_Controls_For_AI_Assisted_Software_Development.md"):
        long_text = read(path, errors)
        for term in ("run eval 30 cycles", "baseline-established", "gap-closed", "scope-complete", "cycle-ledger", "minimum meaningful change", "outcome feedback"):
            if term.lower() not in long_text.lower():
                errors.append(f"{path.name} is not synchronized; missing {term!r}")
        # Keyword presence cannot see a rule drifting semantically, which is how the `improved`
        # rule in the process guide came to contradict 00 §6.10 and herr.py for two releases
        # (GAP-LONGFORM-TRIPWIRE-DRIFT, cycle EVAL-0021). Assert the qualification wherever the
        # rule is stated at all, so the exception cannot silently disappear from a layer again.
        flat = re.sub(r"\s+", " ", long_text)
        if "no tripwire worsens" in flat and "declare as an accepted cost" not in flat:
            errors.append(
                f"{path.name} states the improved rule without the declared-cost qualification; "
                "it must match 00_HERR_IMPROVING_LOOP.md §6.10 and herr.py"
            )

    if private:
        state = f"{len(private)} term(s) from {PRIVATE_LEAK_TERMS.name}"
    elif PRIVATE_LEAK_TERMS.is_file():
        # Present but yielding nothing is not the same as absent, and saying "absent" here would be
        # the precise false reassurance this check exists to avoid.
        state = f"{PRIVATE_LEAK_TERMS.name} present but no usable terms, see errors below"
    else:
        state = f"not configured ({PRIVATE_LEAK_TERMS.name} absent)"
    print(f"private-name check: {state}")

    if errors:
        print("HERR bundle verification: FAIL")
        for item in errors:
            print(f"ERROR: {item}")
        return 1
    print(f"HERR bundle verification: PASS ({len(canonical)} canonical files, bundle {VERSION})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
