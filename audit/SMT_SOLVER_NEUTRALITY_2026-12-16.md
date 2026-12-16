# The sealed bundle is solver-neutral; my lane artifacts were not

**Date:** 2026-12-16 (2026-12-17T~10:30Z)
**Status:** agent-reported; the counts below are from grep over the working tree at `5d0fdf2`

## 1. The published bundle is already solver-neutral

All 42 sealed models in `audit/*.smt2` end in a plain `(check-sat)`. Zero contain a
solver-specific command. Any SMT-LIB solver can run them as published.

## 2. The 11 lane models I added are not

Each carries, as its last line:

```
(check-sat-using (then simplify bit-blast (using-params sat :random_seed 7)))
```

`check-sat-using` is a z3 extension, not SMT-LIB. cvc5 rejects it at parse time
(`Expected SMT-LIBv2 command, got check-sat-using`); bitwuzla's parser rejects it too. So no
non-z3 solver could run my lane artifacts as published.

## 3. Consequence, and it is not small

Every second-solver attempt on this work needed a derived file first: bitwuzla ran a
sed-derived copy, and cvc5 rejected the file outright and then timed out on a derived
plain-`check-sat` variant. Both derivations are deterministic and their hashes were
reproduced here against the reported values:

| Derivation of `eq0.smt2` | SHA-256 | Diff |
|---|---|---|
| line 24 to `(check-sat-using (then smt))` | `9a0b23b8…` | line 24 |
| line 24 to `(check-sat)` | `d2d63ca7…` | line 24 |

So the second-solver evidence is attributable to sealed bytes, but the object corroborated is
the assertion set, never the lane file as published. That distinction was created by the
artifact design, not by the solvers, and it is the reason the second-solver effort kept
landing on transformed files.

## 4. Fix

The tactic belongs in the run record, not in the file.

- `audit/make_solver_neutral.py` emits the variant and refuses if more than the `check-sat`
  line would change.
- `audit/lane_models_neutral_2026-12-16/` holds neutral variants of all 11 lane models, plain
  `(check-sat)`, so a non-z3 solver can now be pointed at sealed artifacts.
- The tactic each row was decided under stays recorded in `SMT_LANE_DECOMPOSITION_2026-12-16.md`,
  `SMT_LANE_SPLIT_V2_2026-12-16.md` and their errata.

Recommendation for the bundle generally: keep sealed models on plain `(check-sat)` and record
tactics as invocation metadata. The 42 original models already do this; the lane models should
not have departed from it.

## 5. What this does not change

No verdict changes. These rows remain z3-only and the status remains OPEN / UNVERIFIED. What
changes is that a second-solver run can now be attempted on sealed, solver-neutral artifacts
without anyone hand-editing bytes first.
