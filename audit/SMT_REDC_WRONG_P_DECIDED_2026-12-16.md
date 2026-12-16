# `mutation_redc_wrong_p.smt2` decided: unsat — all three undecided rows now closed

**Date:** 2026-12-16 (2026-12-17T~09:10Z)
**Status:** agent-reported. Lane 0 decided by solver, lanes 1–3 transferred by a byte-exact renaming
identity that is checked, one negative control. The claim shape is checked, not assumed.

## 1. The row

`mutation_redc_wrong_p.smt2` is the direct mutation control: the REDC `vmlal` uses `P+1` instead of
`P`. Its sealed header calls it **output-EQUIVALENT** ("absorbed by the low word") and says
`Expected result: unsat`. `SMT_TABLE_2026-12-16_v2.json` records it `NOT DECIDED`: z3 timed out at
120 s, twice, on two harnesses. A lane split with bit-blast also timed out at 240 s on 2026-12-16.

## 2. What actually decided it: the tactic, not the budget

The same lane that timed out under bit-blast answers in **45 s** under `(then smt)`.

| Lane 0, tactic | Answer | Wall |
|---|---|---|
| `(then smt)` | **unsat** | **45 s** |
| `(then simplify bit-blast sat)` | timeout | 240 s |
| default `(check-sat)` | timeout | 240 s |

This is the reusable finding. On these REDC obligations the bit-blast path is the wrong tool: the
obligation is dominated by a 32×32 multiply through a modular inverse, and z3's `smt` tactic hands
that structure to the arithmetic engine instead of blasting it into clauses. Earlier attempts on this
row, mine and others', spent their whole budget in bit-blast.

## 3. Result

All four lanes **unsat**. Lanes 1–3 are byte-identical to lane 0 after substituting `_0 → _i`,
`a0 → a{i}`, `b0 → b{i}` (verified True for i = 1, 2, 3), so one decided lane carries all four by a
bijective renaming — a checked argument, not an assumption of symmetry.

**`mutation_redc_wrong_p.smt2` is unsat**, matching its sealed header.

## 4. Negative control

With `NEG_INV` changed to `#x77fffffe`, lane 0 answers **sat**. The check can go red, so the unsat
above is not vacuous.

## 5. Consequence: the table has no undecided rows left

The three rows recorded `NOT DECIDED` in `SMT_TABLE_2026-12-16_v2.json` are now all decided, each by
a checked method with a negative control:

| Row | Was | Now | Evidence |
|---|---|---|---|
| `neon_mont_mul_vec.smt2` | NOT DECIDED | unsat | `86d52b2` (D27, erratum `b9347bd`) |
| `mutation_redc_wrong_p_equiv.smt2` | NOT DECIDED | unsat | `b9347bd` (D28) |
| `mutation_redc_wrong_p.smt2` | NOT DECIDED | unsat | this record |

**The table itself is not revised here.** Its `counts` block still reads 25 of 28 proofs decided and
3 undecided. This is evidence a later revision may cite. Anyone revising it should carry the erratum
in `SMT_GENERATION_PROVENANCE_v2_ERRATUM.md` at the same time.

## 6. What this does not establish

- No second-solver corroboration. All three answers are z3 5.5.0 on this build.
- No source change to the proving system, and no edit to any sealed model.
- The `smt` tactic's advantage is measured on these three REDC obligations only; it is not a general
  claim about the rest of the bundle.
- These results are about the sealed SMT models, not about the Rust kernels beyond what those models
  encode.

## 7. Reproduce

```
python3 audit/verify_lane_split_v2.py --model audit/mutation_redc_wrong_p.smt2 --timeout 300
```

One lane at a time. The script requires all four lanes unsat before printing a verdict.
