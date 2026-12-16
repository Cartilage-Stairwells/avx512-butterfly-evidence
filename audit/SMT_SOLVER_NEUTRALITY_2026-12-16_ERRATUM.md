# Erratum — `SMT_SOLVER_NEUTRALITY_2026-12-16.md`: "end in" should be "contain"

**Date:** 2026-12-16 (2026-12-17T~11:00Z)
**Status:** agent-reported; raised by a second party verifying the tree, re-measured here

## 1. The wording error

§1 of the neutrality record says all 42 sealed models "end in a plain `(check-sat)`".
Measured at this revision:

| Property | Count |
|---|---|
| contain a line that is exactly `(check-sat)` | 42 |
| **end** with `(check-sat)` | **0** |

Every sealed model is followed by `(exit)`. The survey command tested containment
(`grep -qx`), and the prose upgraded that to "end in", which the measurement does not support.

Corrected statement: all 42 contain a plain `(check-sat)` line and none contains
`check-sat-using`. A tool that inspects the last line of a sealed model would get the wrong
answer from the original sentence.

The conclusion is unaffected: the sealed models are solver-neutral, and the z3 tactic in the
11 lane models is the reason a non-z3 solver could not run them as published.

## 2. Housekeeping in the same revision

`audit/__pycache__/verify_lane_split_v2.cpython-311.pyc` was tracked. It is Python bytecode,
regenerable, and not reproducible across interpreter versions, so it does not belong in a
sealed evidence tree. Untracked here and covered by a new `.gitignore`. No manifest listed it,
so no seal was affected.
