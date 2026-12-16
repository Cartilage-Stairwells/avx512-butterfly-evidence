#!/usr/bin/env python3
"""Solve every sealed SMT model and check the answer is the one claimed.

# Why this exists

A sealed model that nobody solves is a file. The verification document asserts
that each production model answers `unsat` and each mutation control answers
`sat`; without a command that produces that table, the assertion rests on a log
somebody else has to trust. This runs the table.

The two directions mean different things, and both are needed:

- a **production** model must answer `unsat` — the lane-identity claim holds for
  every canonical input, so its negation has no model;
- a **mutation** control must answer `sat` — one schedule detail is flipped and
  the claim now has a counterexample. If a control answered `unsat`, the control
  would be broken and the corresponding production result would be evidence of
  nothing.

That second direction is the anti-vacuity control for the whole SMT surface, the
same role the neutral mutation plays in `scripts/mutation_control.py`.

# Cost, stated up front

`mont_mul_16_pair*` are expensive: the multiplication schedule is 16 lanes of
32x32->64 with two carries each. Expect minutes, not seconds, for those. Use
`--max-seconds` to time-box them; a timeout is reported as `TIMEOUT`, never as a
pass and never as a failure of the claim.

# Usage

    python3 audit/run_smt_table.py                     # everything
    python3 audit/run_smt_table.py --family fast       # skip the mul schedule
    python3 audit/run_smt_table.py --max-seconds 60
    python3 audit/run_smt_table.py --json out.json

Requires `z3-solver` (`pip install z3-solver`).
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)

# Production models whose schedule is the expensive 16-lane Montgomery multiply.
SLOW_PREFIXES = ("mont_mul_16_pair",)


# Files whose name says "mutation" but which are not controls.
#
# `mutation_redc_wrong_p_lemma1/2` are the supporting lemmas for the wrong_p
# equivalence argument. Each states a universally quantified invariant and
# asserts its negation, so the correct answer is `unsat` — they are proofs, not
# counterexamples. Classifying them by filename reported two false alarms on
# 2026-12-16, which is the reason this table is explicit rather than heuristic:
# a heuristic that mislabels a proof as a control produces exactly the kind of
# noise that gets a control muted.
LEMMA_FILES = {
    "mutation_redc_wrong_p_lemma1.smt2",
    "mutation_redc_wrong_p_lemma2.smt2",
}


def expected_answer(filename: str) -> str:
    """A mutation control must be satisfiable; a proof or lemma must be unsat."""
    base = os.path.basename(filename)
    if base in LEMMA_FILES:
        return "unsat"
    return "sat" if base.startswith("mutation_") else "unsat"


def family_of(filename: str) -> str:
    base = os.path.basename(filename)
    return "slow" if base.startswith(SLOW_PREFIXES) else "fast"


def solve_bitwuzla(path: str, max_seconds: int | None) -> tuple[str, float, str]:
    """QF_BV via Bitwuzla, which is markedly faster than Z3 on these models."""
    import bitwuzla

    tm = bitwuzla.TermManager()
    options = bitwuzla.Options()
    if max_seconds:
        options.set(bitwuzla.Option.TIME_LIMIT_PER, int(max_seconds * 1000))
    try:
        # The bitwuzla parser echoes check-sat results to stdout; keep the
        # table readable by swallowing that echo.
        import contextlib
        import io

        with contextlib.redirect_stdout(io.StringIO()):
            parser = bitwuzla.Parser(tm, options)
            parser.parse(path)
            solver = parser.bitwuzla()
            start = time.time()
            result = solver.check_sat()
            elapsed = time.time() - start
    except Exception as exc:  # noqa: BLE001 - solver errors are reported, not raised
        return "PARSE-ERROR", 0.0, str(exc)[:200]

    if result == bitwuzla.Result.SAT:
        return "sat", elapsed, ""
    if result == bitwuzla.Result.UNSAT:
        return "unsat", elapsed, ""
    return "unknown", elapsed, "bitwuzla returned unknown"


def solve(path: str, max_seconds: int | None, solver: str = "z3") -> tuple[str, float, str]:
    if solver == "bitwuzla":
        return solve_bitwuzla(path, max_seconds)

    import z3  # imported here so --help works without the dependency

    with open(path, encoding="utf-8") as fh:
        text = fh.read()

    solver = z3.Solver()
    if max_seconds:
        solver.set("timeout", int(max_seconds * 1000))
    try:
        solver.from_string(text)
    except z3.Z3Exception as exc:
        return "PARSE-ERROR", 0.0, str(exc)[:200]

    start = time.time()
    result = solver.check()
    elapsed = time.time() - start

    if result == z3.sat:
        return "sat", elapsed, ""
    if result == z3.unsat:
        return "unsat", elapsed, ""
    reason = solver.reason_unknown()
    if "timeout" in reason.lower() or "canceled" in reason.lower():
        return "TIMEOUT", elapsed, reason
    return "unknown", elapsed, reason


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--family", choices=["fast", "slow", "all"], default="all")
    ap.add_argument("--max-seconds", type=int, default=None,
                    help="per-model solver timeout; timeouts are reported, not judged")
    ap.add_argument("--json", default=None, help="write the table as JSON here")
    ap.add_argument("--solver", choices=["z3", "bitwuzla"], default="z3")
    ap.add_argument("--only", action="append", default=[])
    args = ap.parse_args()

    try:
        if args.solver == "bitwuzla":
            import bitwuzla  # noqa: F401
        else:
            import z3  # noqa: F401
    except ImportError:
        print(
            f"{args.solver} is not installed: pip install "
            + ("bitwuzla" if args.solver == "bitwuzla" else "z3-solver"),
            file=sys.stderr,
        )
        return 2

    models = sorted(glob.glob(os.path.join(HERE, "*.smt2")))
    if args.only:
        models = [m for m in models if os.path.basename(m) in args.only]
    elif args.family != "all":
        models = [m for m in models if family_of(m) == args.family]

    rows = []
    failures = 0
    print(f"{'model':44s} {'expect':7s} {'answer':9s} {'secs':>8s}  verdict")
    print("-" * 84)
    for path in models:
        base = os.path.basename(path)
        want = expected_answer(base)
        answer, elapsed, detail = solve(path, args.max_seconds, args.solver)
        if answer == "PARSE-ERROR":
            # A parse error is a tooling failure, not a refuted claim. Counting
            # it as WRONG (as an earlier version did) reports a defect in the
            # solver frontend as if the model had been decided against.
            verdict = "TOOL-ERROR"
        elif answer == "TIMEOUT" or answer == "unknown":
            verdict = "NOT DECIDED"
        elif answer == want:
            verdict = "OK"
        else:
            verdict = "WRONG"
            failures += 1
        rows.append({
            "model": base,
            "expected": want,
            "answer": answer,
            "seconds": round(elapsed, 3),
            "verdict": verdict,
            "detail": detail,
        })
        print(f"{base:44s} {want:7s} {answer:9s} {elapsed:8.2f}  {verdict}")

    decided = [r for r in rows if r["verdict"] in ("OK", "WRONG")]
    undecided = [r for r in rows if r["verdict"] not in ("OK", "WRONG")]
    print()
    tool_errors = [r for r in rows if r["verdict"] == "TOOL-ERROR"]
    print(
        f"summary: {len(decided)} decided, {failures} wrong, "
        f"{len(undecided) - len(tool_errors)} not decided, {len(tool_errors)} tool error(s)"
    )
    if undecided:
        print("not decided (not counted as a pass): " + ", ".join(r["model"] for r in undecided))

    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            if args.solver == "bitwuzla":
                version = getattr(__import__("bitwuzla"), "__version__", "unknown")
            else:
                version = __import__("z3").get_version_string()
            json.dump({"rows": rows, "solver": args.solver, "version": version}, fh, indent=2)
        print(f"table written to {args.json}")

    if failures:
        return 1
    if undecided:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
