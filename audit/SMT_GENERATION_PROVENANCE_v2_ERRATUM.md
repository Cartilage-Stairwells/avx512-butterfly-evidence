# Erratum — `SMT_GENERATION_PROVENANCE_v2.md` carries a wrong expectation for two rows

**Date:** 2026-12-16 (2026-12-17T~09:10Z)
**Corrects:** `audit/SMT_GENERATION_PROVENANCE_v2.md` §5.1, "The three not decided" table.
The file is left byte-intact; this is the correction of record.

## 1. The conflict

§5.1 lists the three undecided rows with an `Expected` column:

| Model | Doc says Expected | Model header says | `SMT_TABLE_2026-12-16_v2.json` says |
|---|---|---|---|
| `neon_mont_mul_vec.smt2` | `unsat` | `unsat` | `unsat` |
| `mutation_redc_wrong_p.smt2` | **`sat`** | `unsat` | `unsat` |
| `mutation_redc_wrong_p_equiv.smt2` | **`sat`** | `unsat` | `unsat` |

Two rows disagree. The headers and the JSON table agree with each other; the provenance prose is the
outlier.

## 2. Root cause

The expectation was derived from the `mutation_` filename prefix, on the rule that a mutation control
should be **caught** and therefore answer `sat`.

That rule is right for a mutation that changes behaviour. It is wrong for these two, which are
deliberately **output-equivalent**: the `+1` on `P` is absorbed by the low word, so the mutated
schedule produces identical `t`, `ge`, `out`. A mutation that is not caught leaves the claim true, so
the claim answers `unsat`.

The same doc records this exact defect being fixed once already. §5.2 finding 2 says
`mutation_redc_wrong_p_lemma1/2` "were expected `sat` because their names begin with `mutation_`, but
they are lemmas asserting universally quantified invariants, so `unsat` is the correct answer", and
concludes "the expectations are now explicit rather than derived from a filename." That fix was
applied to the JSON table and not to this prose table.

## 3. Which side is right, settled empirically

`unsat`. Both rows have since been decided:

| Row | Answer | Evidence |
|---|---|---|
| `mutation_redc_wrong_p_equiv.smt2` | unsat | `b9347bd`, `SMT_LANE_SPLIT_V2_2026-12-16.md` |
| `mutation_redc_wrong_p.smt2` | unsat | `SMT_REDC_WRONG_P_DECIDED_2026-12-16.md` |

The equivalence row also agrees with 200,049 canonical input pairs computed in exact integer
arithmetic (0 differing) and with the mechanism: `mp ≡ 0 (mod 2^32)`, and `0 ≤ m < 2^32`, so
`mp + m` cannot carry into the high word.

`mutation_redc_wrong_p_final.smt2` is expected `sat` and does answer `sat`. That is the model where
the mutation *is* caught. It is a different model from the two above and must not be folded in with
them.

## 4. Consequence for readers

A summary that quotes §5.1 without checking the headers will report these two rows as "expected sat",
which reads as a contradiction with a `NOT DECIDED` verdict and invites the conclusion that the row
should have been sat all along. A collaborating session did exactly that on 2026-12-16.

Any future table revision should correct §5.1 in the same pass, and derive expectations from the
model headers rather than from filenames.
