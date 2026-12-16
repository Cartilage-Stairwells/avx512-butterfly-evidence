# Second-solver cross-check: unavailable with bitblasting solvers, replaced by a two-lemma decomposition

**Date:** 2026-12-16 (2026-12-17T~09:55Z)
**Status:** agent-reported. The negative results are measured; the decomposition is machine-checked
with a control. Nothing here revises a table or edits a sealed model.

## 1. What was being checked

The three rows decided on 2026-12-16 (`neon_mont_mul_vec`, `mutation_redc_wrong_p_equiv`,
`mutation_redc_wrong_p`) all answer `unsat` under **z3 5.5.0 on one build**. That is one solver's
opinion, so a second solver was the open gap.

## 2. bitwuzla 0.11.1 — `unknown` everywhere

| Model | Budget | Result |
|---|---|---|
| `mutation_redc_wrong_p_equiv`, full file | 120 s | `unknown` |
| `mutation_redc_wrong_p_equiv`, lane 0 | 240 s | `unknown` |
| `neon_mont_mul_vec`, lane 0 | 240 s | `unknown` |
| `neon_mont_mul_vec` / `mutation_redc_wrong_p`, lane 0 | 130 s each | no answer |

`unknown` is a **timeout**, not a refutation. It says nothing about whether the claim is true. It
does confirm the original table, which also failed to decide these rows with bitwuzla at 40–60 s.

Harness note: `audit/run_bitwuzla.py`. The version quoted in an early transcript called
`bz.parse(text)` on a `Bitwuzla` object, which does not exist in 0.11.1; the working form is
`bitwuzla.Parser(tm, opts).parse(text, parse_only=True, parse_file=False)`, then
`parser.bitwuzla().check_sat()`. The file in this repo is the corrected one.

## 3. cvc5 1.5.0 — no better engine

Installed and exercised. In this build `--bv-solver` accepts only `bitblast` (default) and
`bitblast-internal`. There is no propagation engine, so cvc5 offers the same approach as bitwuzla
rather than a different one. Runs stalled past 100–120 s with `tlimit-per` set.

## 4. Why this happens, structurally

Both alternative solvers **bitblast**. These obligations are dominated by a 32×32 multiply through a
modular inverse, entangled with a second schedule and a carry/extract chain. z3's `smt` tactic is the
only configuration found that routes that multiply to an arithmetic engine, which is exactly why it
decides in 45–62 s where bit-blast burns 240 s.

So a second bitblasting solver is **not a second check on the same obligation**. It is the same
approach with a worse engine, and its `unknown` is expected rather than informative.

## 5. What replaces it: a two-lemma decomposition

Rather than ask another bitblaster to redo the hard work, split the obligation so the hard step is
provable *without* the `smt` tactic.

| Lemma | Statement | bit-blast | `smt` |
|---|---|---|---|
| **L1** | `lo32(prod + m·P) = 0`, with `m` the Montgomery multiplier and `a, b < P` | **unsat** | **unsat** |
| **L2** | if `lo32(x) = 0` and `m` is 32-bit, then `hi32(x + m) = hi32(x)` | **unsat** | **unsat** |
| L2 control | same, with the `lo32(x) = 0` hypothesis dropped | **sat** | — |

L1 is the arithmetic content: the modular-inverse fact. L2 is the carry step with the multiply
abstracted away entirely. Together they give the equivalence — `mp2 = mp + m` cannot carry into the
high word — and **both are bit-blast provable**, so the chain does not depend on the `smt` tactic.
The L2 control shows the hypothesis is load-bearing: without it the model is satisfiable.

This is the meaningful corroboration. The worry behind wanting a second solver was that a single
tactic on a single build might be doing something unreproducible. The decomposition shows the result
survives a different, weaker engine, on a different formulation.

## 6. What this does and does not establish

- **Does** establish the equivalence mechanism independently of the `smt` tactic.
- **Does not** replace a second solver. Both lemmas are still z3.
- **Does not** machine-check the composition that carries the equivalence to
  `mutation_redc_wrong_p` (direct). That remains the paper argument in its sealed header, now with
  **both** premises decided (equivalence here, production claim in D27).
- The bitwuzla and cvc5 `unknown` results are timeouts and are not evidence against any claim.

## 7. Recommendation

For obligations of this shape, corroboration should come from **decomposition**, not from a second
bitblasting solver. The other route is a solver with a real propagation engine: Boolector's `PROP`,
or a bitwuzla build exposing `BV_SOLVER=PROP`. Neither is available on this host.

## 8. Reproduce

```
python3 audit/run_bitwuzla.py --model audit/second_solver_2026-12-16/L1_lowword.smt2   # unknown or unsat
python3 audit/run_cvc5.py    --model audit/second_solver_2026-12-16/L1_lowword.smt2
z3 audit/second_solver_2026-12-16/L1_lowword.smt2
z3 audit/second_solver_2026-12-16/L2_carry.smt2
z3 audit/second_solver_2026-12-16/L2_ctl.smt2
```
