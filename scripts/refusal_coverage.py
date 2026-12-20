#!/usr/bin/env python3
"""Run the test suite and fail unless every refusal and validation in herr.py ran under it.

A refusal (`raise HerrError`) or a validation (`errors.append`) that no test reaches is a rule nobody
has seen hold. This script runs `tests/` under a line tracer and exits 1 when a test fails or when any
such line in `Project_Instructions/herr.py` was never executed. Standard library only.

Usage: python scripts/refusal_coverage.py
"""

from __future__ import annotations

import os
import sys
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = os.path.normcase(str(ROOT / "Project_Instructions" / "herr.py"))
MARKERS = ("raise HerrError", "errors.append")


def main() -> int:
    hit: set[int] = set()

    def trace(frame, event, _arg):
        if os.path.normcase(frame.f_code.co_filename) != TARGET:
            return None
        if event == "line":
            hit.add(frame.f_lineno)
        return trace

    sys.settrace(trace)
    threading.settrace(trace)
    try:
        suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"))
        result = unittest.TextTestRunner(verbosity=1).run(suite)
    finally:
        sys.settrace(None)
        threading.settrace(None)

    lines = Path(TARGET).read_text(encoding="utf-8").splitlines()
    rules = [(n, text.strip()) for n, text in enumerate(lines, 1) if any(m in text for m in MARKERS)]
    missed = [(n, text) for n, text in rules if n not in hit]
    for number, text in missed:
        print(f"UNTESTED herr.py:{number}: {text[:90]}")
    print(f"refusal coverage: {len(rules) - len(missed)} of {len(rules)} rules executed by the tests")
    return 0 if result.wasSuccessful() and not missed else 1


if __name__ == "__main__":
    sys.exit(main())
