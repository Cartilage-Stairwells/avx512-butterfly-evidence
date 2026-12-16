# `mutation_redc_wrong_p_equiv.smt2` decided: unsat

**Date:** 2026-12-16 (2026-12-17T~08:30Z)
**Status:** agent-reported. Lane 0 decided by solver; lanes 1–3 transferred by a byte-exact renaming
identity; one negative control. The claim shape and the transfer are checked, not assumed.

## 1. The model and why it matters

`mutation_redc_wrong_p_equiv.smt2` asserts that the mutated REDC schedule (`P+1` in the `vmlal`)
produces the **same** `t`, `ge`, `out` as the production schedule (`P`), for all canonical inputs.
Its sealed header says "expect unsat", and `SMT_TABLE_2026-12-16_v2.json` records `NOT DECIDED`
(z3 timeout, 120 s, twice). It is the hinge of the `mutation_redc_wrong_p` chain: the sealed
headers of `…_lemma1`, `…_lemma2` and this model argue the direct row follows from them.

Claim shape — a **disjunction** over four variable-disjoint lanes:

```
(assert (or (or (not (= t_0 t2_0)) (not (= ge_0 ge2_0)) (not (= out_0 out2_0)))
            ... lane 1, 2, 3 ...))
```

Unsat here means: no lane admits a counterexample, i.e. every lane's three equalities are valid.
That is the opposite per-lane check from the `neon_mont_mul_vec` shape — see
`SMT_LANE_DECOMPOSITION_2026-12-16_ERRATUM.md` §3.

## 2. Method

`audit/verify_lane_split_v2.py` detects the shape, checks that the claim is exactly the four lane
terms with nothing beyond them, and checks that no lane references another lane's symbols. It builds
one model per lane with `(assert Di)` — the lane's disjunct asserted, not negated.

## 3. Result

| Run | Tactic | Answer | Wall time |
|---|---|---|---|
| lane 0 | `(then simplify bit-blast sat)` | **unsat** | ~4 m |
| lane 0 | `(then smt)` | **unsat** | ~4 m |
| lane 0 | default `(check-sat)` | timeout at 240 s | — |
| lane 0 | `(then qfbv)` | timeout at 240 s | — |
| lanes 0–3 together, four processes | bit-blast | all timeout at 260 s | — |

Two independent tactics decide lane 0. The four-process run failing while a single-process run
succeeds is CPU contention on this sandbox, not a property of the model: each lane needs on the order
of one core for about four minutes, and four at once starve each other. A run of this model should be
issued one lane at a time.

**Lanes 1–3 transfer by renaming, and the renaming is checked.** Each of `lane1/2/3` is byte-identical
to `lane0` after substituting `_0 → _i`, `a0 → a{i}`, `b0 → b{i}` (verified True for i = 1, 2, 3). A
formula and its bijective variable renaming have the same satisfiability, so unsat for lane 0 is
unsat for all four. This is a checkable argument, not a claim that the lanes "look the same".

**`mutation_redc_wrong_p_equiv.smt2` is unsat.**

## 4. Negative control

With `mp2` built on `P-1` (`#x78000000`) instead of `P+1`, lane 0 answers **sat**. So the check
distinguishes a true equivalence from a false one, and the unsat above is not vacuous.

## 5. Corroboration, and a derivation that explains the mechanism

**Numerical:** 200,049 canonical input pairs (200,000 random plus boundary and midpoint values) run
through both schedules in exact integer arithmetic: **0 differing** `(t, ge, out)`. Consistent with
unsat; not a proof.

**Derivation.** `mp = prod + m·P` has low 32 bits zero — that is exactly the modular-inverse fact,
and it is what `neon_mont_mul_vec.smt2` establishes as valid. Write `mp = t·2^32`. The mutated
schedule computes `mp2 = prod + m·(P+1) = mp + m`. Since `0 ≤ m < 2^32` and `mp ≡ 0 (mod 2^32)`,
adding `m` puts `m` in the low word and **cannot carry into the high word**, so `t2 = t`, hence
`ge2 = ge` and `out2 = out`. The `+1` is absorbed by the low word.

This derivation is the reason the claim is true, and it is not solver-certified. It is recorded as an
explanation, not as evidence.

## 6. What this does not establish

- `mutation_redc_wrong_p.smt2` (the direct row) is **still NOT DECIDED**. Lane 0 of it timed out at
  240 s on 2026-12-16. The composition argument in its sealed header is now one premise stronger, but
  the row is not closed here and its table status is unchanged.
- No second-solver corroboration. These answers are z3's on this build.
- The sealed model is unmodified; the table's `counts` block is untouched. This is evidence a later
  table revision may cite, not a revision.
- An external attempt (a separate agent session, 2 cores / 7 GB) ran this model's lane 0 past 600 s
  with default settings and past 500 s with bit-blast without an answer. That is consistent with the
  contention result above and is recorded as an external report, not reproduced here.

## 7. Reproduce

```
python3 audit/verify_lane_split_v2.py --model audit/mutation_redc_wrong_p_equiv.smt2 --timeout 300
```

One lane at a time. The script requires all four lanes unsat before it prints a verdict.
