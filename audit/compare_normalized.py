#!/usr/bin/env python3
"""Compare two SMT-LIB files on their assertion bodies, ignoring the query.

Why this exists
---------------
A byte hash against a sealed model always differs for any file whose query line was
substituted, because the query line is *part of the bytes*. So "the hash differs"
settles nothing about whether the assertions are the same formula. The comparison
that settles it is normalized: same assertion bodies, query excluded.

The exclusion criterion is a parse, not a line index. "Line 24" is true of the
current models and is not a rule; it would silently mis-compare a model that gained
a line. Here a top-level S-expression is dropped iff its head symbol is one of
QUERY_FORMS. Comments and whitespace are normalized away; nothing else is.

Usage
    python3 audit/compare_normalized.py A.smt2 B.smt2
    python3 audit/compare_normalized.py --self-test

Exit 0 identical bodies, 1 different, 2 usage/parse error.
"""
from __future__ import annotations

import re
import sys

QUERY_FORMS = {"check-sat", "check-sat-using", "check-sat-assuming", "exit"}


def strip_comments(text: str) -> str:
    """Remove `;` comments, respecting `|quoted symbols|` and "strings"."""
    out = []
    i = 0
    n = len(text)
    in_bar = False
    in_str = False
    while i < n:
        c = text[i]
        if in_str:
            out.append(c)
            if c == '"' and text[i - 1] != "\\":
                in_str = False
            i += 1
            continue
        if in_bar:
            out.append(c)
            if c == "|":
                in_bar = False
            i += 1
            continue
        if c == ";":
            while i < n and text[i] != "\n":
                i += 1
            continue
        if c == "|":
            in_bar = True
        elif c == '"':
            in_str = True
        out.append(c)
        i += 1
    return "".join(out)


def top_level_forms(text: str) -> list[str]:
    """Split into top-level S-expressions, whitespace-normalized."""
    text = strip_comments(text)
    forms: list[str] = []
    depth = 0
    start = None
    for i, c in enumerate(text):
        if c == "(":
            if depth == 0:
                start = i
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0 and start is not None:
                forms.append(" ".join(text[start : i + 1].split()))
                start = None
        elif depth == 0 and not c.isspace():
            # bare token at top level; keep it so nothing is silently dropped
            forms.append(c)
    if depth != 0:
        raise ValueError("unbalanced parentheses")
    return forms


def head(form: str) -> str:
    """Leading symbol of a top-level form.

    Must not rely on whitespace: `(check-sat)` has no space before its closing
    paren, and an earlier version of this function returned "check-sat)" for it,
    which silently defeated the exclusion. The self-test caught that; keep it.
    """
    if not form.startswith("("):
        return form
    m = re.match(r"[^\s()]+", form[1:].lstrip())
    return m.group(0) if m else ""


def assertions(path: str) -> list[str]:
    with open(path, encoding="utf-8") as f:
        forms = top_level_forms(f.read())
    return [f for f in forms if head(f) not in QUERY_FORMS]


def compare(a: str, b: str) -> int:
    fa, fb = assertions(a), assertions(b)
    if fa == fb:
        print(f"ASSERTIONS: IDENTICAL — {len(fa)} top-level form(s), query excluded")
        print(f"  {a}")
        print(f"  {b}")
        return 0
    print(f"ASSERTIONS: DIFFER — {len(fa)} vs {len(fb)} top-level form(s)")
    shown = 0
    for i, (x, y) in enumerate(zip(fa, fb)):
        if x != y:
            print(f"  form {i} differs:")
            print(f"    A: {x[:200]}")
            print(f"    B: {y[:200]}")
            shown += 1
            if shown >= 3:
                break
    if not shown and len(fa) != len(fb):
        print(f"  lengths differ: {len(fa)} vs {len(fb)}")
    return 1


def self_test() -> int:
    import tempfile, os

    base = "(set-logic QF_BV)\n(assert (= a b))\n"
    with tempfile.TemporaryDirectory() as d:
        p1 = os.path.join(d, "a.smt2")
        p2 = os.path.join(d, "b.smt2")
        p3 = os.path.join(d, "c.smt2")
        p4 = os.path.join(d, "d.smt2")
        open(p1, "w").write(base + "(check-sat)\n(exit)\n")
        open(p2, "w").write(base + "(check-sat-using (then simplify bit-blast))\n(exit)\n")
        open(p3, "w").write(base + "(assert (= a c))\n(check-sat)\n(exit)\n")
        # comment and whitespace only: must still be identical
        open(p4, "w").write("(set-logic   QF_BV) ; trailing comment\n\n(assert (= a b))\n(check-sat)\n")

        ok = True
        if compare(p1, p2) != 0:
            print("SELF-TEST FAIL: query substitution should compare identical")
            ok = False
        if compare(p1, p3) != 1:
            print("SELF-TEST FAIL: a changed assertion should compare different")
            ok = False
        if compare(p1, p4) != 0:
            print("SELF-TEST FAIL: comment/whitespace should not matter")
            ok = False
    print("SELF-TEST:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        sys.exit(self_test())
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    try:
        sys.exit(compare(sys.argv[1], sys.argv[2]))
    except (OSError, ValueError) as e:
        print(f"ERROR: {e}")
        sys.exit(2)
