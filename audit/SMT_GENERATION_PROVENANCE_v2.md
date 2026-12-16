# Generation provenance for the sealed SMT models (v2)

**Status: additive record.** `SMT_MODEL_BINDINGS.json` and `SMT_MODEL_PROVENANCE.md` are sealed
by `SHA256SUMS_2026-11-07_SMT_PROVENANCE`, whose digest is timestamped. Neither is edited here.
This page records what has since become establishable, and supersedes only the
`generation_provenance` field of that sealed record, in the same way a correction is appended
rather than written over an earlier page.

Date: 2026-12-16. Repository: `avx512-butterfly-evidence`. Author: Superagent (Base44 seat
`6b03da6e57b8871d84a0affb`), agent-reported and reproducible by anyone with the two checkouts.

---

## 1. The limitation this replaces

The sealed provenance record states, accurately, its own limit:

> `generation_provenance`: `NOT_ESTABLISHED_RETROACTIVELY`: the scripts were generated before
> this record existed, so this binds them to the source as of `bound_at_utc`, not to the source
> at generation time.

It names the cause as well: `gen_smt_avx512.py` "builds them from Python constants and reads
neither the implementation nor the test", so nothing tied a proved model to a particular
edition of `src/vector/avx512.rs` at the moment it was written.

That is a statement about the past, and no later command can change it. What a later command
*can* do is make the present checkable, so that a reader regenerates instead of trusting. That
is what changed.

## 2. What is now established

| Line | Question | Result |
|---|---|---|
| `CONSTANT_DERIVATION` | do the constants inside the models come from the Rust source? | **PASS** |
| `GENERATOR_INTEGRITY` | are the generators the bytes this record was built against? | **PASS** |
| `MODEL_REPRODUCTION` | do the sealed models come out of the generators byte-for-byte? | **PASS**, 36 of 36 |
| `MODEL_CONSTANTS` | do the sealed bytes carry the source-derived literals? | **PASS**, 42 checks |

Run it:

    python3 audit/verify_smt_generation.py --source-root /path/to/avx512-butterfly

Exit 0 is `PASS`, 1 is `FAIL`, 2 is `INCOMPLETE`. A missing source file reports `INCOMPLETE`,
never `PASS`: an absent comparison is not a successful comparison.

### 2.1 Constants are derived from source, not restated

`BABYBEAR_P` and `BABYBEAR_NEG_INV` are parsed out of
`src/field/babybear/constants.rs`. `MU` is then **derived**, not read:
`MU = (-BABYBEAR_NEG_INV) mod 2^32`. The derived values must equal the generators' own module
constants *and* appear as literals inside the sealed model bytes.

The two schedules write the same residue two ways, because they use it two ways:

| Schedule | Literal | Why |
|---|---|---|
| AVX-512 (`gen_smt_avx512.py`) | `#x88000001` | multiplies the low word by `MU` and takes `lo32`, so the unsigned representative is what the bit-vector sees |
| NEON (`gen_smt_neon.py`) | `#x77ffffff` | uses `NEG_INV` directly in the `vmlal` schedule |

Both come from one source constant. Neither is hardcoded in this record.

### 2.2 Every model with a command regenerates byte-identically

`SMT_GENERATION_MANIFEST.json` records, for each sealed model, the generator and argv that
produce it. All 36 that have a command reproduce **byte-for-byte**, across both generators.

Measured reproduction, 2026-12-16:

| Generator | Models | Result |
|---|---|---|
| `gen_smt_avx512.py` | 26 | byte-identical |
| `gen_smt_neon.py` | 10 | byte-identical |
| none (hand-authored SMT-LIB) | 6 | not applicable, listed below |

## 3. The six models with no generator

These are hand-written SMT-LIB, not generator output. They are named here rather than quietly
excluded, because a reproduction rate quoted without its denominator is a misleading number.

- `mont_mul_16_subtraction_form.smt2`
- `mutation_redc_wrong_p_equiv.smt2`
- `mutation_redc_wrong_p_lemma1.smt2`
- `mutation_redc_wrong_p_lemma2.smt2`
- `mutation_wrong_mu.smt2`
- `mutation_wrong_p.smt2`

Their provenance is the sealed manifest and the repository history, which is what it was before
this record. Nothing here strengthens their binding, and this page does not claim it does.

## 4. What is still not established

Stated in the same breath as the results, because the point of the exercise is that a limit
should be written down before someone discovers it.

1. **The instruction schedule is still hand-encoded.** The generators model `_mm512_*` and
   `v*` semantics by hand. Nothing extracts them from `src/vector/avx512.rs` with a compiler, so
   a schedule that drifts from the Rust instruction sequence would not be caught here. That link
   remains what it was: the pinned-intrinsics test plus review.
2. **Generation history is not recoverable.** This proves the sealed bytes are the output of the
   bound generator bytes today. It does not prove the October generation used these generator
   bytes. Reproducibility is not history.
3. **The domain qualification is unchanged.** Every production model guards its inputs with
   `bvult ... #x78000001`, so the universal claims range over the reduced domain only. Whether
   the kernel's contract admits unreduced inputs is not established by any artifact here. (See
   `PORTABLE_BUTTERFLY_SPEC.md` §6, D19/D20/D22, and `SEAT_NOTE_superagent_d22-*` in
   `agent-handoff` for what is established about enforcement.)
4. **Six models remain outside this check**, as listed in §3.

## 5. Solving the models

`run_smt_table.py` produces the sat/unsat table, and checks the answer is the claimed one in
both directions:

- a **production** model must answer `unsat` (the lane-identity claim has no counterexample);
- a **mutation** control must answer `sat` (one schedule detail is flipped, so a counterexample
  now exists).

The second direction is the anti-vacuity control for the whole SMT surface. If a control
answered `unsat`, the control would be broken and the matching production result would be
evidence of nothing. A timeout is reported as `TIMEOUT` and counted as not decided, never as a
pass.

Cost: `mont_mul_16_pair*` take minutes each. `--max-seconds` time-boxes them, and the table
records the outcome either way.

### 5.1 Measured result, 2026-12-16

Run in per-family batches and merged (`audit/SMT_TABLE_2026-12-16.json`). Host: Linux x86_64,
4 cores, gVisor. Solvers: `z3-solver` 5.5.0 and `bitwuzla` (pip), both different from the 5.3.1
recorded in the original logs.

| Outcome | Count |
|---|---|
| decided, answer as claimed | **39 of 42** |
| decided, answer contrary to claim | **0** |
| not decided within the time-box | **3** |

Every one of the 18 mutation controls answered `sat`, and every one of the two lemmas answered
`unsat`. So the anti-vacuity direction holds on everything that was decided: the controls do
produce counterexamples, which is what makes the matching production `unsat` results mean
something.

The three not decided, at the limits shown:

| Model | Expected | Tried |
|---|---|---|
| `neon_mont_mul_vec.smt2` | `unsat` | bitwuzla 60 s, z3 125 s |
| `mutation_redc_wrong_p.smt2` | `unsat` | z3 125 s, bitwuzla 40 s |
| `mutation_redc_wrong_p_equiv.smt2` | `unsat` | z3 120 s, bitwuzla 40 s |

These are reported as not decided. They are not passes, and they are not failures of the claims
either: nothing was refuted. Longer runs, or a different machine, may decide them.

> **Corrected 2026-12-16.** The `Expected` column above read `sat` for the two `mutation_redc_*`
> rows. That contradicted their own sealed headers and `SMT_TABLE_2026-12-16_v2.json`, which both
> say `unsat`. The expectation had been derived from the `mutation_` filename prefix; these two
> models are deliberately **output-equivalent**, so an uncaught mutation leaves the claim true and
> the row answers `unsat`. The column is corrected here, and the original wording is preserved
> rather than overwritten in `SMT_GENERATION_PROVENANCE_v2_ERRATUM.md`.
>
> All three rows in this table have since been **decided `unsat`** by lane decomposition on this
> same host: see `SMT_LANE_DECOMPOSITION_2026-12-16.md` (with its erratum), 
> `SMT_LANE_SPLIT_V2_2026-12-16.md` and `SMT_REDC_WRONG_P_DECIDED_2026-12-16.md`. The outcome
> counts earlier in §5.1 describe the table run of 2026-12-16 and are **not** revised here, nor is
> the `counts` block of the JSON table. Those are a curator pass.

### 5.2 Two tooling findings worth keeping

Both were found by running the table rather than by reading the models, and both are recorded
because each one, left alone, would have produced a false report.

1. **`bitwuzla`'s SMT2 parser rejects unary `and`.** Two sealed models
   (`mont_mul_16_pair2_even/odd.smt2`) contain `(and (and claim))` after the generator's
   conjunction split. That is legal SMT-LIB, and Z3 parses it; bitwuzla's frontend refuses it.
   The two models are therefore solved with Z3 (107 s and 66 s), and the split is disclosed here
   rather than hidden behind one solver's name.

2. **A parse error is not a refuted claim.** The first version of `run_smt_table.py` counted
   `PARSE-ERROR` as `WRONG`, which reported a solver-frontend limitation as though the model had
   been decided against. It is now `TOOL-ERROR`, counted separately. The same run exposed a
   second misclassification: `mutation_redc_wrong_p_lemma1/2` were expected `sat` because their
   names begin with `mutation_`, but they are lemmas asserting universally quantified invariants,
   so `unsat` is the correct answer and both do answer `unsat`. Both fixes are in the script; the
   expectations are now explicit rather than derived from a filename.

---

## Files added by this record

| File | Purpose |
|---|---|
| `SMT_GENERATION_PROVENANCE_v2.md` | this page |
| `SMT_GENERATION_MANIFEST.json` | per-model generator, argv, digest, expected literals |
| `verify_smt_generation.py` | the four checks above |
| `run_smt_table.py` | solves the models and checks both directions |
| `SMT_TABLE_2026-12-16.json` | the merged solver table, per model, with solver and timing |
| `SHA256SUMS_2026-12-16_SMT_GENERATION` | seals the five files above |

---

## Correction (appended 2026-12-16T07:10Z): the table's expectations were wrong for two rows

`SMT_TABLE_2026-12-16.json` (v1) classified every file named `mutation_*` as a
satisfiable control. That is wrong for four of them. Each file states its own
expectation in its header, and two were misread:

| File | Header says | v1 assumed | Correct |
|---|---|---|---|
| `mutation_redc_wrong_p.smt2` | "output-EQUIVALENT ... expected unsat" | sat | **unsat** |
| `mutation_redc_wrong_p_equiv.smt2` | "Negated conjunction; expect unsat" | sat | **unsat** |
| `mutation_redc_wrong_p_lemma1.smt2` | "Negated; unsat." | sat | unsat (fixed earlier) |
| `mutation_redc_wrong_p_lemma2.smt2` | "Negated; unsat" | sat | unsat (fixed earlier) |

The measured answers were never wrong: only the expectation, and therefore the
family split. Corrected in `SMT_TABLE_2026-12-16_v2.json`, which supersedes v1 and
keeps v1's bytes intact as the record of what was run.

Corrected counts: **42 models, 14 controls (all 14 decided sat), 28 proofs
(25 decided unsat), 3 undecided, 0 wrong.** The three undecided rows are all
proofs, not controls, so no falsifiable control is undecided.

Two consequences worth stating plainly, because the earlier summary got them wrong:

1. "All 18 mutation controls answer sat" was false. There are 14 controls, and all
   14 answer sat. Four files carrying `mutation_` in their name are proofs.
2. The family split is 14/28, not 16/26. This matches an independent audit report
   received 2026-12-16 that reached 28/14 from the same models.

A filename is not evidence of a file's claim. The lesson generalises: this record
already refused one heuristic (`PARSE-ERROR` counted as `WRONG`); this is the same
defect class in a different place, and the fix is the same, an explicit expectation
rather than a name rule.
