#!/usr/bin/env python3
"""Second-solver cross-check: run an SMT2 model under cvc5.

The bundle's REDC obligations are all z3 answers. bitwuzla was tried first and
returns `unknown` on every one of these lanes (see SMT_SECOND_SOLVER_2026-12-16.md),
so cvc5 is the next independent engine. Input is parsed verbatim; the model's own
(check-sat) is executed by the parser.

Usage: python3 audit/run_cvc5.py --model audit/foo.smt2 [--timeout 240]
Exit: 0 = unsat, 1 = sat, 2 = unknown/timeout, 3 = parse or infrastructure error.
"""

import argparse
import sys
import time
from pathlib import Path

import cvc5


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--timeout", type=int, default=240)
    args = ap.parse_args()

    text = Path(args.model).read_text()
    tm = cvc5.TermManager()
    solver = cvc5.Solver(tm)
    sm = cvc5.SymbolManager(tm)
    solver.setOption("produce-models", "false")
    solver.setOption("tlimit-per", str(args.timeout * 1000))

    start = time.time()
    try:
        parser = cvc5.InputParser(solver, sm)
        parser.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6, text, "<model>")
        while True:
            cmd = parser.nextCommand()
            if cmd.isNull():
                break
            cmd.invoke(solver, sm)
    except Exception as exc:  # a parser failure is not a refuted claim
        print(f"TOOL-ERROR: {type(exc).__name__}: {exc}")
        return 3

    # The model's own (check-sat) prints sat/unsat/unknown; re-query for a value
    # this harness can classify rather than scraping stdout.
    try:
        res = solver.checkSat()
    except Exception as exc:
        print(f"TOOL-ERROR: checkSat raised {type(exc).__name__}: {exc}")
        return 3
    elapsed = time.time() - start

    if res.isUnsat():
        print(f"RESULT: unsat  secs={elapsed:.1f}")
        return 0
    if res.isSat():
        print(f"RESULT: sat  secs={elapsed:.1f}")
        return 1
    print(f"RESULT: unknown  secs={elapsed:.1f}")
    return 2


if __name__ == "__main__":
    sys.exit(main())
