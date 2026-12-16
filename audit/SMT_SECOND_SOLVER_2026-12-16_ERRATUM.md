# Erratum — `SMT_SECOND_SOLVER_2026-12-16.md` §8: run and unrun commands were not distinguished

**Date:** 2026-12-16 (2026-12-17T~11:40Z)
**Status:** agent-reported; the misreading it caused was raised by a second party reading the record

## 1. The defect

§8 is headed "Reproduce" and lists five commands. Three were executed for this record: the three
`z3` lines on `L1_lowword`, `L2_carry` and `L2_ctl`. Two were **not** executed:
`run_bitwuzla.py` and `run_cvc5.py` on `L1_lowword.smt2`. The block does not say so, and the
trailing comment `# unknown or unsat` speculates about an outcome that was never measured.

## 2. What it caused

A reader of the record concluded that D30 "runs `L1_lowword` through bitwuzla and cvc5". It does
not. **No non-z3 result exists for `L1_lowword`, `L2_carry` or `L2_ctl`.** Every bitwuzla and
cvc5 result in this record is on the equivalence model and its lanes, in §2 and §3.

Corrected reading of §8: the two non-z3 lines are *suggested next commands*, not reproduction of
anything measured here. A speculative expected outcome does not belong in a reproduction block.

## 3. Solver-specific line in `L2_ctl`

`L2_ctl.smt2` is the only model in `second_solver_2026-12-16/` carrying a solver-specific
`check-sat` line, `(check-sat-using (then simplify bit-blast sat))`. `L1_lowword` and `L2_carry`
are plain `(check-sat)`.

`L2_ctl` is used only as a z3 control, so this does not affect any non-z3 claim. It does mean
`L2_ctl` would be rejected by bitwuzla or cvc5 at parse time. A solver-neutral copy now exists at
`audit/lane_models_neutral_2026-12-16/L2_ctl.smt2`, so the neutral set covers every lane and
control model the D27–D30 work produced.
