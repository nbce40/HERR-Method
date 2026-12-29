#!/usr/bin/env python3
"""Remove each refusal in herr.py, and flip each gate verdict, in turn; fail unless a test then fails.

`refusal_coverage.py` shows that a rule's line ran under the tests. This shows that a test would
notice the rule gone: each `raise HerrError` and `errors.append` statement is replaced with `pass` in
a copy of the repository and the suite is run there; each string constant `FAIL` or `not run` is
replaced with `pass` the same way. It runs the suite once per rule, so it is run on
demand and at scoring rounds, not as a gate. Standard library only.

Usage: python scripts/mutation_check.py
"""

from __future__ import annotations

import ast
import concurrent.futures
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = Path("Project_Instructions") / "herr.py"


def rules(source: str) -> list[tuple[int, int]]:
    """(first line, last line) of each refusal and validation statement."""
    found = []
    for node in ast.walk(ast.parse(source)):
        text = ast.get_source_segment(source, node) or ""
        if (isinstance(node, ast.Raise) and text.startswith("raise HerrError")) or (
                isinstance(node, ast.Expr) and text.startswith("errors.append")):
            found.append((node.lineno, node.end_lineno))
    return sorted(found)


def verdicts(source: str) -> list[tuple[int, int, int]]:
    """(line, first column, end column) of each verdict constant that could be turned into a pass."""
    return sorted((node.lineno, node.col_offset, node.end_col_offset) for node in ast.walk(ast.parse(source))
                  if isinstance(node, ast.Constant) and node.value in ("FAIL", "not run"))


def suite_passes(copy: Path) -> bool:
    try:
        done = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=copy,
                              capture_output=True, check=False, timeout=900)
    except subprocess.TimeoutExpired:
        return False  # a mutant that hangs the suite is noticed, too
    return done.returncode == 0


def held(copy: Path, lines: list[str], span: tuple[int, ...]) -> bool:
    first, last = span[0], span[1]
    if len(span) == 3:  # a verdict constant: (line, first column, end column)
        raw = lines[first - 1].encode("utf-8")  # ast counts columns in bytes
        mutant = lines[:first - 1] + [(raw[:span[1]] + b'"pass"' + raw[span[2]:]).decode("utf-8")] + lines[first:]
    else:
        indent = lines[first - 1][:len(lines[first - 1]) - len(lines[first - 1].lstrip())]
        mutant = lines[:first - 1] + [indent + "pass"] + lines[last:]
    (copy / TARGET).write_text("\n".join(mutant) + "\n", encoding="utf-8", newline="\n")
    return not suite_passes(copy)


def main() -> int:
    source = (ROOT / TARGET).read_text(encoding="utf-8")
    lines, spans = source.splitlines(), [*rules(source), *verdicts(source)]
    if not suite_passes(ROOT):  # otherwise a broken suite reads as every rule held
        print("mutation check: the suite does not pass unmutated; fix that first")
        return 1
    workers = max(1, (os.cpu_count() or 2) - 1)
    with tempfile.TemporaryDirectory() as scratch:
        copies = []
        for number in range(workers):
            copies.append(Path(scratch) / str(number))
            shutil.copytree(ROOT, copies[-1], ignore=shutil.ignore_patterns(".git", "__pycache__"))
        share = [spans[number::workers] for number in range(workers)]
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
            results = pool.map(lambda pair: [(span, held(pair[0], lines, span)) for span in pair[1]],
                               zip(copies, share))
            unheld = sorted(span for batch in results for span, ok in batch if not ok)
    for span in unheld:
        print(f"UNHELD herr.py:{span[0]}: {lines[span[0] - 1].strip()[:90]}")
    print(f"mutation check: {len(spans) - len(unheld)} of {len(spans)} rules and verdicts held by a failing test")
    return 1 if unheld else 0


if __name__ == "__main__":
    sys.exit(main())
