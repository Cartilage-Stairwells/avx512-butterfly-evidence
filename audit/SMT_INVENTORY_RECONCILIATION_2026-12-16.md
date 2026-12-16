# SMT inventory reconciliation — what each of the 42 rows rests on

**Date:** 2026-12-16 (2026-12-16T10:35Z)
**Status:** agent-reported. This reconciles provenance only. It revises no answer, no expectation
and no count in `SMT_TABLE_2026-12-16_v2.json`.

## 1. Why this exists

The table records 42 models. Some of those answers were reproduced on 2026-12-16 in this seat, some
by a collaborating session, and most were produced by the table run itself and have not been
reproduced since. Collapsing all three into "the table says unsat" overstates the evidence, so the
table below separates them.

| Provenance | Rows |
|---|---|
| Reproduced in **both** seats | 3 |
| Reproduced by the **collaborating session only** | 5 |
| Reproduced in **this seat only** | 0 |
| **Table run only** — not reproduced by either seat | 34 |
| **Total** | 42 |

The collaborating session's work is **independent analytical review plus its own solver runs on its
own host**. It is not reproduction of the sealed artifacts in this seat, and its results are recorded
here as reported, not as verified here.

## 2. The three rows decided on 2026-12-16, with timings

These were `NOT DECIDED` in the table run. All three now answer `unsat`, matching their sealed
headers.

| Model | This seat | Collaborating session |
|---|---|---|
| `neon_mont_mul_vec.smt2` | 4 lanes unsat, bit-blast seed 7, ~26 s per lane | 4 lanes unsat, 147 s total |
| `mutation_redc_wrong_p_equiv.smt2` | lane 0 unsat ~240 s under bit-blast and under `smt`; lanes 1–3 by byte-exact renaming; `mp2` on `P-1` control sat | lane 0 unsat, 292 s plain bit-blast; renaming checked |
| `mutation_redc_wrong_p.smt2` | lane 0 unsat **45 s** under `(then smt)` after bit-blast and default both timed out at 240 s; lanes 1–3 unsat; wrong-`NEG_INV` control sat | 4 lanes unsat, 62–65 s each, `smt` tactic |

Method note: every one of these used a **lane decomposition with a checked renaming transfer and a
negative control**, not a longer monolithic timeout. The `smt` tactic is what decided the last row;
bit-blast is the wrong engine for these obligations.

## 3. Full inventory

`ans` is the table's recorded answer. `repro` is who has re-run it since.

| Model | Expected | ans | table solver | repro |
|---|---|---|---|---|
| `avx512_add_op.smt2` | unsat | unsat | bitwuzla | table run only |
| `avx512_fused_butterfly_pair0.smt2` | unsat | unsat | bitwuzla | collaborating session only |
| `avx512_fused_butterfly_pair1.smt2` | unsat | unsat | bitwuzla | collaborating session only |
| `avx512_fused_butterfly_pair2.smt2` | unsat | unsat | bitwuzla | collaborating session only |
| `avx512_fused_butterfly_pair3.smt2` | unsat | unsat | bitwuzla | collaborating session only |
| `avx512_fused_butterfly_pair4.smt2` | unsat | unsat | bitwuzla | collaborating session only |
| `avx512_fused_butterfly_pair5.smt2` | unsat | unsat | bitwuzla | table run only |
| `avx512_fused_butterfly_pair6.smt2` | unsat | unsat | bitwuzla | table run only |
| `avx512_fused_butterfly_pair7.smt2` | unsat | unsat | bitwuzla | table run only |
| `avx512_sub_op.smt2` | unsat | unsat | bitwuzla | table run only |
| `mont_mul_16_pair0.smt2` | unsat | unsat | bitwuzla | table run only |
| `mont_mul_16_pair1.smt2` | unsat | unsat | bitwuzla | table run only |
| `mont_mul_16_pair2.smt2` | unsat | unsat | bitwuzla | table run only |
| `mont_mul_16_pair2_even.smt2` | unsat | unsat | z3 | table run only |
| `mont_mul_16_pair2_odd.smt2` | unsat | unsat | z3 | table run only |
| `mont_mul_16_pair3.smt2` | unsat | unsat | bitwuzla | table run only |
| `mont_mul_16_pair4.smt2` | unsat | unsat | bitwuzla | table run only |
| `mont_mul_16_pair5.smt2` | unsat | unsat | bitwuzla | table run only |
| `mont_mul_16_pair6.smt2` | unsat | unsat | bitwuzla | table run only |
| `mont_mul_16_pair7.smt2` | unsat | unsat | bitwuzla | table run only |
| `mont_mul_16_subtraction_form.smt2` | unsat | unsat | bitwuzla | table run only |
| `mutation_add_cmpgt.smt2` | sat | sat | bitwuzla | table run only |
| `mutation_add_vcgt.smt2` | sat | sat | bitwuzla | table run only |
| `mutation_fused_blend_swapped.smt2` | sat | sat | bitwuzla | table run only |
| `mutation_no_underflow_32lane.smt2` | sat | sat | bitwuzla | table run only |
| `mutation_redc_m_zero.smt2` | sat | sat | bitwuzla | table run only |
| `mutation_redc_no_cond_sub.smt2` | sat | sat | bitwuzla | table run only |
| `mutation_redc_wrong_neg_inv.smt2` | sat | sat | bitwuzla | table run only |
| `mutation_redc_wrong_p.smt2` | unsat | **TIMEOUT** | z3 | both seats |
| `mutation_redc_wrong_p_equiv.smt2` | unsat | **TIMEOUT** | z3 | both seats |
| `mutation_redc_wrong_p_final.smt2` | sat | sat | bitwuzla | table run only |
| `mutation_redc_wrong_p_lemma1.smt2` | unsat | unsat | bitwuzla | table run only |
| `mutation_redc_wrong_p_lemma2.smt2` | unsat | unsat | bitwuzla | table run only |
| `mutation_sub_blend_swapped.smt2` | sat | sat | bitwuzla | table run only |
| `mutation_sub_bsl_swapped.smt2` | sat | sat | bitwuzla | table run only |
| `mutation_wrong_mu.smt2` | sat | sat | bitwuzla | table run only |
| `mutation_wrong_mu_32lane.smt2` | sat | sat | bitwuzla | table run only |
| `mutation_wrong_p.smt2` | sat | sat | bitwuzla | table run only |
| `mutation_wrong_p_32lane.smt2` | sat | sat | bitwuzla | table run only |
| `neon_add_op.smt2` | unsat | unsat | bitwuzla | table run only |
| `neon_mont_mul_vec.smt2` | unsat | **TIMEOUT** | z3 | both seats |
| `neon_sub_op.smt2` | unsat | unsat | bitwuzla | table run only |

## 4. Second-solver status: unresolved

Every answer in the table is **one solver on one build** — bitwuzla for the bulk, z3 where
bitwuzla's parser rejects the input. Nothing in this bundle has been corroborated by a second
engine.

| Attempt | Result |
|---|---|
| bitwuzla 0.11.1 on `mutation_redc_wrong_p_equiv`, full model, 120 s | `unknown` |
| bitwuzla 0.11.1 on lane 0 of the equiv and NEON models, 240 s | `unknown` |
| cvc5 1.5.0 on equiv lane 0, 240 s | `unknown` |

`unknown` is a **timeout, not a refutation**. These results neither confirm nor contradict any
answer, and they must not be counted as corroboration in either direction.

The reason is structural, not budgetary: both alternative solvers bitblast, and this cvc5 build
offers no propagation engine (`--bv-solver` accepts only `bitblast` and `bitblast-internal`). What
does provide a non-`smt`-tactic check is the two-lemma decomposition in
`SMT_SECOND_SOLVER_2026-12-16.md`, where both lemmas are bit-blast provable. That removes
tactic-dependence but is still z3.

## 5. Correction carried with this reconciliation

`SMT_GENERATION_PROVENANCE_v2.md` §5.1 now reads `unsat` in its `Expected` column for both
`mutation_redc_*` rows, matching the sealed headers, the JSON table and
`SMT_GENERATION_PROVENANCE_v2_ERRATUM.md`. The pre-correction hash is recorded in
`SHA256SUMS_2026-12-16_SMT_GENERATION`, and the original wording is preserved in the erratum rather
than overwritten.

**Not done here:** the JSON `counts` block still reads 25 of 28 proofs decided and 3 undecided, and
§5.1's outcome-count table still reads 39 of 42. Both describe the table run and are a curator pass.

## 6. Overall status

**OPEN / UNVERIFIED.** The mathematical obligations have decided z3 results and the three formerly
undecided rows are now closed by checked decomposition. Independent solver corroboration is still
outstanding, and 34 of 42 rows have not been reproduced by either seat since the table run.
