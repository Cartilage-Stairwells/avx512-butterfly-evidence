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

## 5. Correction applied to the source document, 2026-12-16

`SMT_GENERATION_PROVENANCE_v2.md` §5.1 has now been corrected in place: the `Expected` column reads
`unsat` for `mutation_redc_wrong_p.smt2` and `mutation_redc_wrong_p_equiv.smt2`, and a correction
block after the table records the change and points here.

This does not replace the erratum. The **original wording is preserved in §1 of this file**, which
quotes the table as it stood, so the discrepancy remains auditable rather than silently overwritten.
The pre-correction hash is recorded as a comment in `SHA256SUMS_2026-12-16_SMT_GENERATION`:

```
pre-correction  57c2564f72ba1d551e3650e5100b4b33f92cf1e9b6216d09b6b7ec8790792a6a
```

What was **not** changed, deliberately:

- The JSON `counts` block still reads 25 of 28 proofs decided and 3 undecided.
- §5.1's outcome-count table still reads 39 of 42 decided, 0 contrary, 3 not decided.

Both describe the table run of 2026-12-16. The three formerly undecided rows have since been decided
`unsat` by lane decomposition, but moving those numbers is a curator act over another seat's record,
and is left to a pass that can do it deliberately. `SMT_INVENTORY_RECONCILIATION_2026-12-16.md`
records the current state so no reader has to infer it.
