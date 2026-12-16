#!/usr/bin/env python3
"""Emit a solver-neutral variant of a lane model.

"check-sat-using" is a z3 extension, not SMT-LIB; cvc5 and bitwuzla reject it at
parse time. The tactic belongs in the run record, not in the file. This replaces
exactly the check-sat line and refuses if anything else would change."""
import sys
from pathlib import Path

src, out = Path(sys.argv[1]), Path(sys.argv[2])
orig = src.read_text()
lines = orig.splitlines(keepends=True)
hits = [i for i, l in enumerate(lines) if l.lstrip().startswith("(check-sat-using")]
if len(hits) != 1:
    raise SystemExit(f"expected one check-sat-using line, found {len(hits)}")
lines[hits[0]] = "(check-sat)\n"
new = "".join(lines)
a, b = orig.splitlines(), new.splitlines()
if len(a) != len(b) or sum(x != y for x, y in zip(a, b)) != 1:
    raise SystemExit("refusing: transform changed more than one line")
out.write_text(new)
print(f"{src.name}: one line changed")
