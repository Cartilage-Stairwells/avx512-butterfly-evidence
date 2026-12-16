# Erratum — reduced generation mode must not report a full PASS

**Date:** 2026-12-16  
**Scope:** `audit/verify_smt_generation.py --models-only` when the proving-system source is absent.  
**Supersedes:** no prior sealed bytes. This is an additive correction record.

## 1. Observed reporting defect

The reduced mode could emit:

- `CONSTANT_DERIVATION: NOT RUN`
- `MODEL_REPRODUCTION: PASS` while reporting zero source-derived literal checks
- no `MODEL_CONSTANTS` line
- `RESULT: PASS`

The model byte-reproduction result was valid for the narrower check actually performed. The final unqualified `RESULT: PASS`, however, did not distinguish that reduced check from the complete source-backed provenance check. A reader could mistake an omitted source comparison for a completed one.

The evidence-repository workflow was subsequently amended at commit `16140b541db73c82de2c45a6bdfff5293006df74` to make the omission explicit in the Actions step summary. That was a useful disclosure layer, but it did not change the verifier's own exit status or result line.

## 2. Correction

When `--models-only` is used and `src/field/babybear/constants.rs` is absent:

1. `CONSTANT_DERIVATION` remains `NOT RUN`.
2. `MODEL_CONSTANTS` is explicitly emitted as `NOT RUN`.
3. The skipped source comparison is recorded as an incomplete input.
4. The overall result is `INCOMPLETE` and the process exits 2.

Byte-identical generator reproduction remains separately reported. It is not reclassified as a failure; it simply cannot promote the overall source-backed provenance check to PASS.

When the source is present and all checks pass, the verifier may still return `RESULT: PASS` with exit 0.

## 3. Regression controls

`audit/tests/test_verify_smt_generation_modes.py` exercises both paths in isolated temporary fixtures:

- missing source plus `--models-only` must exit 2, emit both NOT RUN statuses, and never emit `RESULT: PASS`;
- a source-backed run with matching source/generator/model literals may exit 0 and emit `RESULT: PASS`.

The evidence CI runs these tests on push and pull request.

## 4. Preservation and seal

The prior `SHA256SUMS_2026-12-16_SMT_GENERATION` manifest and every file it covers remain byte-for-byte unchanged on this branch. This erratum uses a separate additive manifest:

`SHA256SUMS_2026-12-16_SMT_GENERATION_REDUCED_MODE`

The new manifest covers the corrected verifier, regression test, and this erratum. It does not rewrite or claim to recreate the earlier seal.
