#!/usr/bin/env python3
"""Second-solver cross-check: run a sealed SMT2 model under bitwuzla.

z3 answers all of this bundle's REDC obligations, so a second solver is what makes
those answers more than one build's opinion. bitwuzla has no CLI here; this uses the
Python API. It parses the model verbatim -- which is why the tactic strings used by
verify_lane_split_v2.py are not usable here, since bitwuzla does not implement
`check-sat-using`. Point this at the sealed models, not at generated lane files.

Usage: python3 audit/run_bitwuzla.py --model audit/foo.smt2 [--timeout 90]
Exit: 0 = unsat, 1 = sat, 2 = unknown/timeout, 3 = parse or infrastructure error.
"""

import argparse
import sys
import time
from pathlib import Path

import bitwuzla


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--timeout", type=int, default=90)
    args = ap.parse_args()

    text = Path(args.model).read_text()
    tm = bitwuzla.TermManager()
    opts = bitwuzla.Options()
    opts.set(bitwuzla.Option.PRODUCE_MODELS, False)
    try:
        # parse_only=True asserts the formula without executing the model's own
        # (check-sat); the solve below is this harness's, and is timed.
        parser = bitwuzla.Parser(tm, opts)
        parser.parse(text, parse_only=True, parse_file=False)
        bz = parser.bitwuzla()
    except Exception as exc:  # parser or setup failure is not a refuted claim
        print(f"TOOL-ERROR: {type(exc).__name__}: {exc}")
        return 3

    start = time.time()
    try:
        res = bz.check_sat()
    except Exception as exc:
        print(f"TOOL-ERROR: check_sat raised {type(exc).__name__}: {exc}")
        return 3
    elapsed = time.time() - start

    answer = str(res).strip().lower()
    print(f"RESULT: {answer}  secs={elapsed:.1f}")
    if answer == "unsat":
        return 0
    if answer == "sat":
        return 1
    return 2


if __name__ == "__main__":
    sys.exit(main())
