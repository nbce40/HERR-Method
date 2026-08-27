#!/usr/bin/env python3
"""Materialize the publishable HERR bundle from this private repository.

The private repository stays the source of truth. The public repository is a published artefact of
it, the way the rendered DOCX are artefacts of the Markdown, and it is produced here rather than
maintained by hand (cycle EVAL-0025).

Every safety property below fails closed. Publication is the one operation in this repository that
cannot be taken back, so a check that cannot be performed is a refusal, never a pass:

1. Every declared public path exists.
2. The private terms file is present and usable. Publishing without the denylist is refused even
   though verifying without it is allowed: a verifier that cannot check reports; a publisher that
   cannot check must not publish.
3. No private term appears anywhere in the materialized set, including inside the .docx, which are
   zip archives a plain text scan would walk straight past.
4. No declared path is, or lies under, the private remainder.
5. The materialized set passes the bundle verifier and the full test suite standing alone.

Usage: python scripts/publish_public_bundle.py --check
       python scripts/publish_public_bundle.py --out DIR       (create, refuses a non-empty DIR)
       python scripts/publish_public_bundle.py --update DIR    (sync into an existing clone)
"""

from __future__ import annotations

import argparse
import importlib.util
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

# The public set. Directories are copied whole, minus the noise in PRUNE.
PUBLIC_SET = [
    "Project_Instructions",
    "tests",
    ".github",
    "scripts/verify_project_instruction_bundle.py",
    "scripts/verify_docx_structure.py",
    "scripts/sync_docx_v2_2.py",
    "scripts/publish_public_bundle.py",
    "README.md",
    "LICENSE",
    ".gitattributes",
    "HERR_Loop_AI_Software_Development_Process.md",
    "Engineering_Controls_For_AI_Assisted_Software_Development.md",
    "HERR_Loop_AI_Software_Development_Process.docx",
    "HERR_Method_for_AI_Assisted_Software_Development.docx",
]

# The private remainder. A declared public path may not be, or lie under, any of these. Prefixes
# ending in a dash cover the dated render folders.
PRIVATE_PATHS = [
    "Evolution_Cycles",
    "GOAL.md",
    "LIVING_SCORECARD.md",
    "HERR_METHOD_PLAYBOOK.md",
    "HERR_Method_Improving_Loop.md",
    "HERR_Method_Evolution_Loop.md",
    "KIMI_SANDBOX_SETUP.md",
    "Run_HERR_Method_Evolution_Loop.ps1",
    "kimi-sandbox",
    ".herr-private-leak-terms",
    ".gitignore",
]
PRIVATE_PREFIXES = ["rendered_", "HERR_Evolution_"]

PRUNE_DIRS = {"__pycache__", ".git"}
PRUNE_SUFFIXES = {".pyc"}

# The public repository needs its own ignore file. The private one names the terms file and the
# sandbox, neither of which exists downstream, and copying it would publish that vocabulary.
PUBLIC_GITIGNORE = """__pycache__/
*.pyc
Thumbs.db
desktop.ini
.DS_Store
"""

# Text-ish suffixes are read directly; .docx are opened as archives. Anything else is reported as
# unscannable rather than waved through.
TEXT_SUFFIXES = {".py", ".md", ".json", ".jsonl", ".yml", ".yaml", ".txt", ".template",
                 ".gitattributes", ".cfg", ".toml", ""}
ARCHIVE_SUFFIXES = {".docx", ".pptx", ".xlsx", ".zip"}


def load_verifier():
    """Reuse the bundle verifier's terms loader rather than reimplementing the parse."""
    path = ROOT / "scripts" / "verify_project_instruction_bundle.py"
    spec = importlib.util.spec_from_file_location("bundle_verifier_for_publish", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load scripts/verify_project_instruction_bundle.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def walk(path: Path):
    """Every file under path, pruned, or path itself when it is a file."""
    if path.is_file():
        yield path
        return
    for item in sorted(path.rglob("*")):
        if item.is_dir():
            continue
        if any(part in PRUNE_DIRS for part in item.parts):
            continue
        if item.suffix in PRUNE_SUFFIXES:
            continue
        yield item


def declared_files(errors: list[str]) -> list[Path]:
    """Resolve PUBLIC_SET to concrete files, reporting anything declared but missing."""
    files: list[Path] = []
    for relative in PUBLIC_SET:
        source = ROOT / relative
        if not source.exists():
            errors.append(f"declared public path does not exist: {relative}")
            continue
        files.extend(walk(source))
    return files


def check_private_overlap(errors: list[str]) -> None:
    """Property 4: a declared path may not be, or lie under, the private remainder."""
    private = {Path(name) for name in PRIVATE_PATHS}
    for relative in PUBLIC_SET:
        parts = Path(relative).parts
        for depth in range(1, len(parts) + 1):
            candidate = Path(*parts[:depth])
            if candidate in private:
                errors.append(f"declared public path {relative} lies under private path {candidate}")
            if any(candidate.name.startswith(prefix) for prefix in PRIVATE_PREFIXES):
                errors.append(f"declared public path {relative} lies under private path {candidate}")


README_SECTION = "## Method repository versus project instance"


def check_readme_section(files: list[Path], errors: list[str]) -> None:
    """Property 6: the README section describing this repository must be true where it is published.

    That section named six root files that exist only in the maintaining repository, so every
    published copy asserted six things about itself that were false (cycle EVAL-0026). Rewording
    alone leaves the next editor free to put the names back, so the names are checked here.
    """
    readme = ROOT / "README.md"
    if not readme.is_file():
        errors.append("README.md is missing, so its claims cannot be checked")
        return
    text = readme.read_text(encoding="utf-8")
    if README_SECTION not in text:
        errors.append(f"README.md has no {README_SECTION!r} section to check")
        return
    section = text.split(README_SECTION, 1)[1].split(chr(10) + "## ", 1)[0]
    published = {path.relative_to(ROOT).as_posix() for path in files}
    for candidate in re.findall(r"`([^`" + chr(10) + r"]+)`", section):
        value = candidate.strip().rstrip("/")
        if not value or not re.match(r"^[\w.][\w./-]*$", value):
            continue
        if value in published or any(name.startswith(value + "/") for name in published):
            continue
        errors.append(f"README.md {README_SECTION!r} names {candidate!r}, which the published set "
                      "does not contain; the published copy would assert something false about itself")


def scan_text(text: str, patterns: dict, where: str, errors: list[str]) -> None:
    for label, pattern in patterns.items():
        match = pattern.search(text)
        if match:
            errors.append(f"{where} contains a private name matching {label}: {match.group(0)!r}")


def scan_file(path: Path, patterns: dict, errors: list[str]) -> None:
    """Property 3, including archive interiors and the file's own name."""
    relative = path.relative_to(ROOT).as_posix()
    scan_text(relative, patterns, f"the path {relative}", errors)
    suffix = path.suffix.lower()
    if suffix in ARCHIVE_SUFFIXES:
        try:
            with zipfile.ZipFile(path) as archive:
                for entry in archive.namelist():
                    scan_text(entry, patterns, f"{relative}!{entry} (entry name)", errors)
                    with archive.open(entry) as handle:
                        body = handle.read().decode("utf-8", errors="ignore")
                    scan_text(body, patterns, f"{relative}!{entry}", errors)
        except (OSError, zipfile.BadZipFile) as exc:
            errors.append(f"{relative} could not be opened as an archive to scan: {exc}")
        return
    if suffix in TEXT_SUFFIXES:
        try:
            scan_text(path.read_text(encoding="utf-8"), patterns, relative, errors)
        except (OSError, UnicodeDecodeError) as exc:
            errors.append(f"{relative} could not be read to scan: {exc}")
        return
    errors.append(f"{relative} has suffix {suffix!r}, which this publisher cannot scan; "
                  "add it to TEXT_SUFFIXES or ARCHIVE_SUFFIXES before publishing")


# Never touched by an update: version control is the target's own, and the bytecode is noise.
PRESERVE_IN_TARGET = {".git", "__pycache__"}


def materialize(files: list[Path], out: Path) -> None:
    for source in files:
        target = out / source.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    (out / ".gitignore").write_text(PUBLIC_GITIGNORE, encoding="utf-8")


def prune(files: list[Path], out: Path) -> list[str]:
    """Remove what the target holds and the private repository no longer declares.

    An update that only ever adds lets the public repository keep files the private one has dropped,
    which is drift in the one direction nothing checks (cycle EVAL-0032).
    """
    declared = {(out / source.relative_to(ROOT)).resolve() for source in files}
    declared.add((out / ".gitignore").resolve())
    removed = []
    for item in sorted(out.rglob("*"), reverse=True):
        if any(part in PRESERVE_IN_TARGET for part in item.relative_to(out).parts):
            continue
        if item.is_dir():
            if not any(item.iterdir()):
                item.rmdir()
            continue
        if item.resolve() not in declared:
            removed.append(item.relative_to(out).as_posix())
            item.unlink()
    return removed


def run_gates(out: Path, errors: list[str]) -> None:
    """Property 5: the produced set must stand on its own."""
    for label, command in (
        ("bundle verifier", [sys.executable, "scripts/verify_project_instruction_bundle.py"]),
        ("test suite", [sys.executable, "-m", "unittest", "discover", "-s", "tests"]),
    ):
        result = subprocess.run(command, cwd=out, capture_output=True, text=True, check=False)
        if result.returncode != 0:
            tail = (result.stdout + result.stderr).strip().splitlines()[-3:]
            errors.append(f"materialized set fails the {label}: {' | '.join(tail)}")


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true", help="verify without writing anything")
    cli.add_argument("--out", type=Path, help="new directory to materialize the public set into")
    cli.add_argument("--update", type=Path, help="existing published clone to sync the public set into")
    args = cli.parse_args()
    if args.out is not None and args.update is not None:
        cli.error("pass --out or --update, not both")
    if not args.check and args.out is None and args.update is None:
        cli.error("pass --check, --out DIR or --update DIR")

    errors: list[str] = []
    verifier = load_verifier()

    # Property 2. The verifier tolerates an absent list; a publisher must not.
    patterns = verifier.private_leak_patterns(errors)
    if not patterns:
        errors.append(f"refusing to publish: no usable private-name list in "
                      f"{verifier.PRIVATE_LEAK_TERMS.name}. Publication cannot be taken back, so a "
                      "scan that cannot run is a refusal.")

    check_private_overlap(errors)
    files = declared_files(errors)
    check_readme_section(files, errors)

    if patterns:
        for source in files:
            scan_file(source, patterns, errors)

    if errors:
        print("HERR bundle publication: REFUSED")
        for item in errors:
            print(f"ERROR: {item}")
        return 1

    print(f"declared public set resolves to {len(files)} files, "
          f"scanned against {len(patterns)} private term(s)")

    if args.check:
        print("HERR bundle publication: READY (nothing written)")
        return 0

    updating = args.update is not None
    out = (args.update if updating else args.out).resolve()
    if updating:
        if not out.is_dir():
            print("HERR bundle publication: REFUSED")
            print(f"ERROR: {out} is not a directory; --update syncs an existing published clone")
            return 1
        if not (out / ".git").is_dir():
            # Without this, --update would happily overwrite any directory the user names.
            print("HERR bundle publication: REFUSED")
            print(f"ERROR: {out} has no .git; --update expects the published clone, not a scratch copy")
            return 1
    elif out.exists() and any(out.iterdir()):
        print("HERR bundle publication: REFUSED")
        print(f"ERROR: {out} exists and is not empty; use --update to sync an existing clone")
        return 1
    out.mkdir(parents=True, exist_ok=True)
    materialize(files, out)
    removed = prune(files, out) if updating else []
    run_gates(out, errors)
    if errors:
        # Leaving a half-written tree behind is its own hazard: it looks like a finished publish and
        # nothing downstream knows the gates refused it. Remove what this run created.
        if updating:
            # The clone is version-controlled, so the operator can see and revert what changed.
            print("HERR bundle publication: REFUSED after writing")
            for item in errors:
                print(f"ERROR: {item}")
            print(f"{out} was modified; inspect with git and revert there")
            return 1
        shutil.rmtree(out, ignore_errors=True)
        print("HERR bundle publication: REFUSED after materializing")
        for item in errors:
            print(f"ERROR: {item}")
        print(f"removed the incomplete output at {out}")
        return 1
    for name in removed:
        print(f"  pruned {name}, no longer declared")
    verb = "SYNCED" if updating else "WROTE"
    print(f"HERR bundle publication: {verb} {len(files) + 1} files to {out}"
          + (f", pruned {len(removed)}" if removed else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
