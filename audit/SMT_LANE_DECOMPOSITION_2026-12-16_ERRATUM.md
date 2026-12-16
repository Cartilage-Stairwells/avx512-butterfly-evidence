# Erratum — the implication in `SMT_LANE_DECOMPOSITION_2026-12-16.md` is stated backwards

**Date:** 2026-12-16 (2026-12-17T~08:30Z)
**Corrects:** `audit/SMT_LANE_DECOMPOSITION_2026-12-16.md` §2 and the docstring of
`audit/verify_lane_decomposition.py`. Both are left byte-intact; this file is the correction of record.
**Independently identified by:** a second party reading the session log alone, without access to this
repository, on 2026-12-16. Their words: the writeup "says 'any one lane settles the model', but a
single unsat lane only shows that one conjunct always holds."

## 1. The error

The record said:

> A conjunction of variable-disjoint conjuncts is unsatisfiable as soon as any one conjunct is
> unsatisfiable. So deciding a single lane decides the model.

That is inverted. The model is `(assert (not Φ))` with `Φ = (and C0 C1 C2 C3)`.

| Step | Correct statement |
|---|---|
| Model is unsat | ⟺ `Φ` is **valid** (true under every assignment) |
| `Φ` valid | ⟺ **every** `Ci` is valid |
| Lane model `(assert (not Ci))` is unsat | ⟺ `Ci` is valid |
| So | every lane must come back unsat. **One is not enough.** |
| And | an *unsatisfiable* `Ci` would make `(not Φ)` satisfiable, i.e. the model **sat** — the opposite of what the old sentence implied |

The sentence "any one lane suffices" is wrong in both directions. The conjunction's validity
decomposes into the validity of each conjunct; it does not collapse to one.

## 2. Why the published verdict still stands

The verdict was never computed from that sentence. `verify_lane_decomposition.py` required
`all(decided)` across all four lanes, and all four lanes were in fact run and came back `unsat` on
2026-12-16. Every `Ci` is therefore valid, so `Φ` is valid, so the model is unsat.

What was wrong is the *reason given*, and one message string: the script prints
`"unsat — the whole model is unsat (any one lane suffices)"`, which should read "every lane
obligation holds". The behaviour was sound; the prose was not.

## 3. The two shapes need opposite per-lane checks

Reading this through exposed a second gap: a lane split is only sound in one direction per shape.

| Shape | Claim | Model unsat ⟺ | Lane model to build | Must be |
|---|---|---|---|---|
| A | `(not (and C0..C3))` — e.g. `neon_mont_mul_vec` | every `Ci` valid | `(assert (not Ci))` | **unsat**, all four |
| B | `(or D0..D3)` — e.g. `mutation_redc_wrong_p_equiv` | every `Di` unsatisfiable | `(assert Di)` | **unsat**, all four |

Applying shape A's check to a shape B model, or vice versa, proves nothing. `verify_lane_split_v2.py`
detects the shape and applies the matching check.

## 4. Why the negative controls did not catch this

They could not. Both controls test *outcomes*: a wrong `NEG_INV` must not come out unsat, and a
cross-lane conjunct must be refused. Both passed. Neither can see a sentence.

The lesson is narrow and worth recording: a mutation control catches a wrong result, not a wrong
reason. A written implication needs its own review, and the cheapest effective review is a second
party who is given the claim and not the code.

## 5. What is unchanged

The sealed model, the four lane results, both negative controls, the seals, and the verdict
`neon_mont_mul_vec.smt2` is unsat. Only the stated justification is corrected.
