# `neon_mont_mul_vec.smt2` decided: sound lane decomposition

**Date:** 2026-12-16 (2026-12-17T~07:30Z)
**Status:** agent-reported; the three structural premises are checked mechanically by
`audit/verify_lane_decomposition.py`, and the result is reproducible from the sealed model.
**Scope:** one row of `SMT_TABLE_2026-12-16_v2.json`. Nothing else in that table is changed.

## 1. What was undecided

`SMT_TABLE_2026-12-16_v2.json` records `neon_mont_mul_vec.smt2` as `NOT DECIDED`: z3 timed out at
120 s on 2026-12-16, and an independent harness reached the same three undecided rows at 120 s and
again at 360 s. A longer timeout is not an argument, so the row stayed open.

## 2. The observation that settles it

The model's whole claim is

```
(assert (not (and C0 C1 C2 C3)))
```

where each `Ci` is one lane's REDC correctness obligation. The four `Ci` are **variable-disjoint**:
lane *i* is defined only from `a{i}`, `b{i}`, and its own intermediates (`prod_i`, `m_i`, `mp_i`,
`t_i`, `ge_mask_i`, `sub_i`, `out_i`). No lane reads another lane's symbols.

A conjunction of variable-disjoint conjuncts is unsatisfiable as soon as **any one** conjunct is
unsatisfiable. So deciding a single lane decides the model, and the monolithic bit-blast is not
required. That is the whole method; it is a logical argument, not a solver tuning trick.

## 3. The premises, checked rather than assumed

`audit/verify_lane_decomposition.py` refuses to run the solver unless all three hold:

| Check | Result |
|---|---|
| The top-level claim is exactly `(not (and C0 C1 C2 C3))`, with nothing beyond the four lane conjuncts | PASS |
| Each generated lane file's claim is byte-identical to its sealed conjunct | PASS |
| No lane file references another lane's symbols | PASS |

The third check is the one that matters. If a lane did read another lane's variable, the conjunction
would not be separable and the conclusion would be unsound. The script exits non-zero and prints
`SHAPE:` rather than reporting a verdict.

## 4. Result

z3 5.5.0, tactic `(then simplify bit-blast (using-params sat :random_seed 7))`, 300 s budget:

| Lane | Answer | Wall time |
|---|---|---|
| 0 | unsat | ~26 s |
| 1 | unsat | ~26 s |
| 2 | unsat | ~26 s |
| 3 | unsat | ~26 s |

**`neon_mont_mul_vec.smt2` is unsat**, which matches the expectation recorded in its header. Any one
lane suffices; all four were run so the result does not rest on a claim of symmetry between lanes.

The single-lane obligation costs about 26 s against a 120 s timeout on the four-lane model. The
decomposition is not merely a smaller instance: it removes the cross-lane bit-blast blow-up that was
the actual obstacle.

## 5. Negative controls (the result is not vacuous)

A green verdict from a checker that cannot go red is worth nothing. Two controls were run:

| Control | Expected | Observed |
|---|---|---|
| `NEG_INV` changed from `#x77ffffff` to `#x77fffffe` (wrong Montgomery inverse) | must not be unsat | all four lanes `sat` → `RESULT: sat` |
| A cross-lane conjunct `(= a0 a1)` inserted into the claim | decomposition must be refused | `SHAPE: the claim contains material beyond the four lane conjuncts; the decomposition would be unsound`, exit non-zero |

The first control shows the verifier distinguishes a true obligation from a broken one. The second
shows it will not certify a shape it is not entitled to certify.

## 6. What this establishes, and what it does not

**Establishes:** `neon_mont_mul_vec.smt2` is unsatisfiable, in this solver build, by a sound
decomposition of its own sealed bytes.

**Does not establish:**

- Anything about the other two undecided rows (`mutation_redc_wrong_p.smt2`,
  `mutation_redc_wrong_p_equiv.smt2`). They remain `NOT DECIDED`. This file does not touch them, and
  their separate status is unchanged.
- A second-solver corroboration of this row. The answer is z3's, on this build; it is not
  cross-checked against bitwuzla, which is recorded elsewhere as unable to parse the unary `and` in
  two sibling models.
- Any change to the sealed model. `neon_mont_mul_vec.smt2` is unmodified; only a verdict about it is
  added here.
- A claim that the table's `counts` block has been updated. It has not. This document is evidence
  that a later table revision may cite; it is not itself a table revision.

## 7. Reproduce

```
python3 audit/verify_lane_decomposition.py --timeout 300
```

Writes `audit/lane_decomposition_2026-12-16/` (the four lane models and `results.json`) and exits 0
only when every lane is decided unsat.
