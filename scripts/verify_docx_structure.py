r"""
Structural QA for the HERR method DOCX (Playbook Rule 14).

Reports paragraph and table counts and any TRUE orphan heading: a heading
immediately followed by a heading of the same or higher level with no body
(paragraph text or table) between them. Headings followed by a table or body
text are correct and are not flagged.

Usage: python scripts/verify_docx_structure.py [docx]
"""
import sys
import docx
from docx.oxml.ns import qn

DOCX = sys.argv[1] if len(sys.argv) > 1 else r"C:\dev\Dev Method\HERR_Method_for_AI_Assisted_Software_Development.docx"


def heading_level(p):
    name = (p.style.name if p.style else "") or ""
    if name.startswith("Heading "):
        tail = name.split()[1]
        return int(tail) if tail.isdigit() else 9
    return None


def main():
    d = docx.Document(DOCX)
    pmap = {p._p: p for p in d.paragraphs}

    seq = []  # ('h', level, text) | ('body',) | ('tbl',)
    for el in d.element.body:
        if el.tag == qn("w:p"):
            p = pmap.get(el)
            if p is None:
                continue
            lvl = heading_level(p)
            if lvl is not None:
                seq.append(("h", lvl, p.text.strip()))
            elif p.text.strip():
                seq.append(("body",))
        elif el.tag == qn("w:tbl"):
            seq.append(("tbl",))

    orphans = []
    for i, item in enumerate(seq):
        if item[0] == "h" and i + 1 < len(seq):
            nxt = seq[i + 1]
            if nxt[0] == "h" and nxt[1] <= item[1]:
                orphans.append(item[2])

    print("paragraphs =", len(d.paragraphs))
    print("tables     =", len(d.tables))
    print("headings   =", sum(1 for s in seq if s[0] == "h"))
    print("TRUE_ORPHANS =", orphans if orphans else "NONE")
    sys.exit(1 if orphans else 0)


if __name__ == "__main__":
    main()
