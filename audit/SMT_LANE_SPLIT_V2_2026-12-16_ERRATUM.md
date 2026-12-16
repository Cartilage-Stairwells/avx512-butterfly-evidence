# Erratum — the wall-time figures and the contention inference in `SMT_LANE_SPLIT_V2_2026-12-16.md`

**Date:** 2026-12-16 (2026-12-17T~09:30Z)
**Status:** agent-reported. The correction below was measured by a second party on the sealed bytes and
hash-verified here; the original file is left byte-intact and its seal still verifies.

## 1. What was wrong

§3 reports lane 0 decided by `(then simplify bit-blast sat)` and by `(then smt)` at "~4 m" each, and
infers that "each lane needs on the order of one core for about four minutes".

Both figures came from a run in which **four tactics executed concurrently** — one process each, four at
once. The ~4 m is contended wall time, not the cost of the model. The surrounding sentence, which
contrasts "the four-process run failing" with "a single-process run" succeeding, also misdescribes the
method: both runs were four-way concurrent. The variable that separated the deciding runs from the
timing-out ones was **the tactic**, not the process count.

## 2. The measurement that corrects it

Second party, 2026-12-16, on the sealed bytes, one process at a time:

| Run | Command | Answer | Wall time |
|---|---|---|---|
| sealed `eq0.smt2`, its own recorded command | `(then simplify bit-blast (using-params sat :random_seed 7))` | **no result** | timeout at 580 s |
| sealed `eq0.smt2`, line 24 replaced | `(check-sat-using (then smt))` | **unsat** | 17 s |
| P−1 control, scratch file | `(then smt)` | sat | < 1 s |

## 3. The variant is byte-bound, and that was verified here

The `smt` variant is a deterministic transform of the sealed file, so its identity is checkable. Reproduced
from the sealed bytes (sealed SHA-256 `68ade6cf…`, matching `SHA256SUMS_2026-12-16_LANE_SPLIT_V2`), the
transform yields SHA-256

```
9a0b23b86ce914ee1b12a4552745b790e7397b2b0f7341dc4f4f35ae989b6480
```

identical to the value the second party reported, with a diff of exactly line 24. The 17 s unsat therefore
attaches to the sealed artifact and not to an unverified local copy. This supersedes the open question
recorded in the reconciliation about a local `equiv_lanes/` path.

## 4. Corrected statement

- The `smt` tactic decides `eq0.smt2` in tens of seconds, single process.
- The sealed command as recorded does **not** decide it within 580 s.
- The "~4 m" figures are withdrawn as a measure of the model's cost; they are contended wall time.
- "One core for about four minutes" is withdrawn.
- Guidance to run one lane at a time stands, but tactic choice dominates process count.

## 5. One open observation, stated as open

This seat's deciding bit-blast run used `(then simplify bit-blast sat)` — **without** the
`(using-params sat :random_seed 7)` that the sealed file carries — and decided under contention. The
sealed seed-7 form did not decide at 580 s uncontended. Two bit-blast invocations on the same bytes
behaved differently, in the direction of the seeded form being worse. That is one observation, not a
conclusion: no controlled comparison was run, and none is claimed.

## 6. What this does not change

The unsat verdicts stand. Everything here is still z3 5.5.0, so this is not second-solver corroboration.
The row stays OPEN / UNVERIFIED.
