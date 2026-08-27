r"""Synchronize both long-form HERR DOCX files with the current bundle release.

Idempotent: every insertion is guarded by a marker check, so re-running changes nothing. The
previous release script, sync_docx_v2.py, was a one-off patcher for the 2.0.0 additions and is not
re-runnable; this one is written to be, because the DOCX layer fell two releases behind while no
safe way existed to catch it up (gap GAP-DOCX-STALE, cycle EVAL-0011).

Usage: python scripts/sync_docx_v2_2.py [--check]
    --check reports what would change and exits 1 if anything is missing.
"""

from __future__ import annotations

import sys
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
DOCS = [
    ROOT / "HERR_Loop_AI_Software_Development_Process.docx",
    ROOT / "HERR_Method_for_AI_Assisted_Software_Development.docx",
]

VERSION_LINE = "Version 2.3.3 | 2026-08-28 | Reusable methodology and project instruction set"
# The cover version line's character formatting, recovered from the pre-2.0.0 committed document.
# It is set explicitly rather than inherited, because the 2.0.0 release script assigned
# `paragraph.text`, which in python-docx clears every run and writes one bare run — the formatting
# was silently lost and both guides shipped an unstyled title-page version line from 2.0.0 until
# cycle EVAL-0012. Colour and size match the sibling cover paragraphs; 21 half-points is 10.5pt.
VERSION_LINE_FONT = "Calibri"
VERSION_LINE_COLOR = "59636E"
VERSION_LINE_HALF_POINTS = 21

GAP_CLOSED_BULLET = (
    "gap-closed — the registered gap closes on evidence through a lever with no numeric "
    "target, while the target term does not move meaningfully; like baseline-established it does "
    "not count toward exhaustion or lever parking, and it requires the change to be retained and "
    "the closure recorded in the living scorecard."
)
PREDICTION_SCOPE = (
    "Prediction held is judged against the target term's prediction, never against the registered "
    "falsifier as a whole, matching every other rule applied at the same step. A falsifier clause "
    "covering a secondary term is informative rather than disqualifying, and a fired secondary "
    "clause is recorded on the cycle record rather than dropped."
)
DECLARED_TRIPWIRE_COST = (
    "A lever that is known in advance to degrade an invariant the cycle also registers names that "
    "tripwire in the registration as an accepted cost, with a reason and a gap carrying the "
    "remaining work. A degradation declared that way does not disqualify a positive outcome; one "
    "that was not declared still does. The declaration must precede the first remedy edit, while "
    "the result is still unknown, and it can never cover every registered tripwire."
)
IMPROVED_BULLET = (
    "improved — measured movement exceeds the registered threshold after uncertainty, all "
    "registered gates pass and no tripwire worsens that the registration did not declare as an "
    "accepted cost."
)
SCOPE_COMPLETE = (
    "A run that finished the work it registered, below its cycle budget, with no abandoned cycle "
    "and nothing left unresolved, stops as scope-complete. It describes the run rather than the "
    "project, so a run may be scope-complete while the goal is still far off. It never describes a "
    "run that ran out of evidence, moved nothing or is waiting on a human."
)
# Paragraphs whose text is corrected in place when it falls behind, rather than inserted once and
# left. Keyed by an opening phrase stable across revisions. Added in EVAL-0019 because the
# scope-complete summary needed updating, and a marker-guarded insert can only add, never amend.
UPDATABLE = {
    "A run that finished the work it registered": lambda: SCOPE_COMPLETE,
    "improved — measured movement exceeds": lambda: IMPROVED_BULLET,
}
CHECKPOINT_AUTHORIZATION = (
    "Adoption also records who authorizes a cycle's checkpoint, what that authorization covers and "
    "what it excludes. A registration requires a resolvable checkpoint reference while committing "
    "needs separate authority, so the two hold together only once that decision is written down."
)


def version_run_is_styled(paragraph) -> bool:
    """True when the cover version run carries its own font, colour and size."""
    if not paragraph.runs:
        return False
    properties = paragraph.runs[0]._r.find(qn("w:rPr"))
    if properties is None:
        return False
    fonts = properties.find(qn("w:rFonts"))
    color = properties.find(qn("w:color"))
    size = properties.find(qn("w:sz"))
    return (
        fonts is not None and fonts.get(qn("w:ascii")) == VERSION_LINE_FONT
        and color is not None and color.get(qn("w:val")) == VERSION_LINE_COLOR
        and size is not None and size.get(qn("w:val")) == str(VERSION_LINE_HALF_POINTS)
    )


def style_version_run(paragraph) -> None:
    """Stamp the cover version run with the title block's character formatting."""
    run = paragraph.runs[0]
    run.font.name = VERSION_LINE_FONT
    run.font.size = Pt(VERSION_LINE_HALF_POINTS / 2)
    run.font.color.rgb = RGBColor.from_string(VERSION_LINE_COLOR)


def paragraph_index(document, predicate) -> int | None:
    for index, paragraph in enumerate(document.paragraphs):
        if predicate(paragraph):
            return index
    return None


def insert_after(document, index: int, text: str, style: str):
    """Insert a new paragraph directly after paragraphs[index], keeping list style."""
    anchor = document.paragraphs[index]
    paragraph = document.add_paragraph(text, style=style)
    anchor._p.addnext(paragraph._p)
    return paragraph


def plan(document) -> list[str]:
    """Names of the changes this document still needs."""
    body = "\n".join(p.text for p in document.paragraphs)
    missing = []
    if VERSION_LINE not in body:
        missing.append("version line")
    else:
        index = paragraph_index(document, lambda p: p.text.strip() == VERSION_LINE)
        if index is not None and not version_run_is_styled(document.paragraphs[index]):
            missing.append("version line formatting")
    if "gap-closed" not in body:
        missing.append("gap-closed bullet")
    if "Prediction held is judged against the target term" not in body:
        missing.append("predictionHeld scope")
    if "who authorizes a cycle's checkpoint" not in body:
        missing.append("checkpoint authorization")
    if "names that tripwire in the registration as an accepted cost" not in body:
        missing.append("declared tripwire cost")
    if "stops as scope-complete" not in body:
        missing.append("scope-complete")
    for opening, current in UPDATABLE.items():
        index = paragraph_index(document, lambda p, o=opening: p.text.strip().startswith(o))
        if index is not None and document.paragraphs[index].text.strip() != current():
            missing.append(f"updated text for {opening[:32]}...")
    return missing


def synchronize(path: Path) -> list[str]:
    document = Document(path)
    applied = []

    index = paragraph_index(document, lambda p: p.text.strip().startswith("Version 2."))
    if index is not None:
        paragraph = document.paragraphs[index]
        if paragraph.text.strip() != VERSION_LINE:
            for run in paragraph.runs[1:]:
                run._r.getparent().remove(run._r)
            if paragraph.runs:
                paragraph.runs[0].text = VERSION_LINE
            applied.append("version line")
        if paragraph.runs and not version_run_is_styled(paragraph):
            style_version_run(paragraph)
            applied.append("version line formatting")

    body = "\n".join(p.text for p in document.paragraphs)

    if "gap-closed" not in body:
        anchor = paragraph_index(document, lambda p: p.text.strip().startswith("baseline-established"))
        if anchor is None:
            raise RuntimeError(f"{path.name}: no baseline-established bullet to anchor to")
        insert_after(document, anchor, GAP_CLOSED_BULLET, document.paragraphs[anchor].style.name)
        applied.append("gap-closed bullet")

    if "Prediction held is judged against the target term" not in body:
        anchor = paragraph_index(document, lambda p: p.text.strip().startswith("Every remedy also records whether"))
        if anchor is None:
            raise RuntimeError(f"{path.name}: no disposition paragraph to anchor to")
        insert_after(document, anchor - 1, PREDICTION_SCOPE, "Body Text")
        applied.append("predictionHeld scope")

    if "who authorizes a cycle's checkpoint" not in body:
        anchor = paragraph_index(document, lambda p: p.text.strip().startswith("Runs and cycles are claimed atomically"))
        if anchor is None:
            raise RuntimeError(f"{path.name}: no atomic-claim paragraph to anchor to")
        insert_after(document, anchor - 1, CHECKPOINT_AUTHORIZATION, "Body Text")
        applied.append("checkpoint authorization")

    if "names that tripwire in the registration as an accepted cost" not in body:
        anchor = paragraph_index(document, lambda p: p.text.strip().startswith("Prediction held is judged"))
        if anchor is None:
            raise RuntimeError(f"{path.name}: no prediction-scope paragraph to anchor to")
        insert_after(document, anchor, DECLARED_TRIPWIRE_COST, "Body Text")
        applied.append("declared tripwire cost")

    if "stops as scope-complete" not in body:
        anchor = paragraph_index(document, lambda p: p.text.strip().startswith("Every remedy also records whether"))
        if anchor is None:
            raise RuntimeError(f"{path.name}: no disposition paragraph to anchor to")
        insert_after(document, anchor, SCOPE_COMPLETE, "Body Text")
        applied.append("scope-complete")

    for opening, current in UPDATABLE.items():
        index = paragraph_index(document, lambda p, o=opening: p.text.strip().startswith(o))
        if index is not None and document.paragraphs[index].text.strip() != current():
            paragraph = document.paragraphs[index]
            for run in paragraph.runs[1:]:
                run._r.getparent().remove(run._r)
            if paragraph.runs:
                paragraph.runs[0].text = current()
            applied.append(f"updated text for {opening[:32]}...")

    if applied:
        document.save(path)
    return applied


def main() -> int:
    check_only = "--check" in sys.argv
    outstanding = 0
    for path in DOCS:
        if not path.is_file():
            print(f"MISSING {path.name}")
            outstanding += 1
            continue
        if check_only:
            missing = plan(Document(path))
            print(f"{path.name}: {'up to date' if not missing else 'missing ' + ', '.join(missing)}")
            outstanding += len(missing)
        else:
            applied = synchronize(path)
            print(f"{path.name}: {'no change needed' if not applied else 'applied ' + ', '.join(applied)}")
    return 1 if check_only and outstanding else 0


if __name__ == "__main__":
    raise SystemExit(main())
