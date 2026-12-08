"""Deduplicate bookmark ids/names left behind by docxtpl's loop rendering.

docxtpl already renumbers ``wp:docPr`` ids after rendering (template.py's
``fix_docpr_ids``), because a Jinja ``{% for %}`` loop in the template body
duplicates whatever markup sits inside it verbatim on every iteration,
collisions and all. It does not do the same for ``w:bookmarkStart`` /
``w:bookmarkEnd``. A template whose repeated block (e.g. one "job" row)
carries a Word bookmark — easy to pick up unintentionally from a Google
Docs export — ends up with the same bookmark id *and name* repeated once
per loop iteration in the rendered document.

Duplicate bookmark names make the OOXML invalid (ECMA-376 requires them to
be document-unique) and collide as duplicate PDF named destinations when
the DOCX is converted to PDF; at least one ATS resume parser resolves that
collision by dropping whichever entry's destination got overwritten.
"""

from __future__ import annotations

from docx.document import Document
from docx.oxml.ns import qn

_BOOKMARK_START = qn("w:bookmarkStart")
_BOOKMARK_END = qn("w:bookmarkEnd")
_ID = qn("w:id")
_NAME = qn("w:name")


def dedupe_bookmarks(document: Document) -> None:
    """Renumber bookmark ids and rename duplicate bookmark names in place."""
    next_id = 0
    open_ids: dict[str, list[str]] = {}
    seen_names: dict[str, int] = {}

    for element in document.element.body.iter(_BOOKMARK_START, _BOOKMARK_END):
        old_id = element.get(_ID)
        if element.tag == _BOOKMARK_START:
            new_id = str(next_id)
            next_id += 1
            element.set(_ID, new_id)
            open_ids.setdefault(old_id, []).append(new_id)

            name = element.get(_NAME)
            dup_count = seen_names.get(name, 0)
            seen_names[name] = dup_count + 1
            if dup_count:
                element.set(_NAME, f"{name}_dup{dup_count}")
        else:
            stack = open_ids.get(old_id)
            if stack:
                element.set(_ID, stack.pop())
