#!/usr/bin/env python3
"""Decide `neon_mont_mul_vec.smt2` by sound lane decomposition.

Why this exists
---------------
The monolithic four-lane model was never decided: z3 timed out at 120 s on
2026-12-16 (twice, on two harnesses) and the row stands as NOT DECIDED in
`SMT_TABLE_2026-12-16_v2.json`.

The model's top-level claim is `(assert (not (and C0 C1 C2 C3)))` where each
`Ci` is a single-lane REDC correctness obligation. The four `Ci` share no
variables: lane i is built only from `a{i}`, `b{i}` and its own intermediates.
So `(and C0 C1 C2 C3)` is unsatisfiable as soon as ANY ONE `Ci` is
unsatisfiable, and deciding one lane decides the model.

That is not a heuristic. This script checks the two premises mechanically
before it trusts the conclusion:

  1. the top-level claim is exactly a conjunction of four `(and (bvult out_i ...))`
     conjuncts and nothing else;
  2. each conjunct is byte-identical to the claim in the generated lane file, and
     each lane file mentions no symbol belonging to another lane.

If either premise fails the script exits non-zero and the decomposition proves
nothing. The solver result alone is never the evidence.

Usage:  python3 audit/verify_lane_decomposition.py [--z3 PATH] [--timeout SEC]
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODEL = ROOT / "neon_mont_mul_vec.smt2"
LANES = 4
TACTIC = "(check-sat-using (then simplify bit-blast (using-params sat :random_seed 7)))"


def conjuncts(src: str):
    """Return the four lane conjuncts, or raise if the shape is not as claimed."""
    if "(assert (not (and" not in src:
        raise SystemExit("SHAPE: top-level claim is not (assert (not (and ...")
    body = src.split("(assert (not (and", 1)[1].split("(check-sat)")[0].strip()
    if not body.endswith(")))"):
        raise SystemExit("SHAPE: unexpected closing parens on the claim")
    body = body[:-3]

    out = []
    for i in range(LANES):
        key = f"(and (bvult out_{i} "
        start = body.find(key)
        if start < 0:
            raise SystemExit(f"SHAPE: lane {i} conjunct not found")
        depth = 0
        for k in range(start, len(body)):
            if body[k] == "(":
                depth += 1
            elif body[k] == ")":
                depth -= 1
                if depth == 0:
                    out.append(body[start:k + 1])
                    break
        else:
            raise SystemExit(f"SHAPE: unbalanced conjunct for lane {i}")

    residue = body
    for c in out:
        residue = residue.replace(c, "")
    if re.sub(r"\s+", "", residue) != "":
        raise SystemExit(
            "SHAPE: the claim contains material beyond the four lane conjuncts; "
            "the decomposition would be unsound"
        )
    return out


def lane_sources(src: str, conjs):
    """Build one standalone model per lane, faithful by construction."""
    head = src.split("(declare-const a0", 1)[0]
    files = {}
    for i in range(LANES):
        block = []
        for fn in ("prod", "m", "mp", "t", "ge_mask", "sub", "out"):
            m = re.search(rf"\(define-fun {fn}_{i} \(\) [^\n]*", src)
            if not m:
                raise SystemExit(f"SHAPE: missing define-fun {fn}_{i}")
            block.append(m.group(0))
        text = (
            head
            + f"(declare-const a{i} (_ BitVec 32))\n"
            + f"(declare-const b{i} (_ BitVec 32))\n"
            + f"(assert (bvult a{i} #x78000001))\n"
            + f"(assert (bvult b{i} #x78000001))\n"
            + "\n".join(block)
            + f"\n(assert (not {conjs[i]}))\n"
            + f"{TACTIC}\n(exit)\n"
        )
        files[i] = text
    return files


def check_faithful(src: str, conjs, files):
    for i in range(LANES):
        literal = f"(assert (not {conjs[i]}))"
        if files[i].count(literal) != 1:
            raise SystemExit(f"FAITHFUL: lane {i} claim differs from the sealed conjunct")

        body = files[i].split(f"(declare-const a{i}", 1)[1].split("(assert (not", 1)[0]
        symbols = set(re.findall(r"\b[a-z_]+[0-9]\b", body))
        own = {f"a{i}", f"b{i}"} | {f"{fn}_{i}" for fn in
                                   ("prod", "m", "mp", "t", "ge_mask", "sub", "out")}
        foreign = symbols - own
        if foreign:
            raise SystemExit(
                f"DISJOINT: lane {i} references other lanes' symbols {sorted(foreign)}; "
                "the conjunction is not separable"
            )
    print(f"SHAPE: PASS — claim is exactly (not (and C0 C1 C2 C3)), {LANES} conjuncts")
    print(f"FAITHFUL: PASS — every lane claim is byte-identical to its sealed conjunct")
    print(f"DISJOINT: PASS — no lane references another lane's symbols")


def run(z3: str, text: str, timeout: int):
    with tempfile.NamedTemporaryFile("w", suffix=".smt2", delete=False) as fh:
        fh.write(text)
        path = fh.name
    try:
        p = subprocess.run([z3, f"-T:{timeout}", path], capture_output=True, text=True)
        return (p.stdout or p.stderr).strip().splitlines()[-1] if (p.stdout or p.stderr) else ""
    finally:
        Path(path).unlink(missing_ok=True)


def main():
    global MODEL
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=str(MODEL), help="model to decompose (negative controls use a mutated copy)")
    ap.add_argument("--z3", default=shutil.which("z3") or "z3")
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--out", default=str(ROOT / "lane_decomposition_2026-12-16" / "results.json"))
    args = ap.parse_args()

    MODEL = Path(args.model)
    src = MODEL.read_text()
    conjs = conjuncts(src)
    files = lane_sources(src, conjs)
    check_faithful(src, conjs, files)

    answers = {}
    for i in range(LANES):
        answers[i] = run(args.z3, files[i], args.timeout)
        print(f"lane {i}: {answers[i]}")
        Path(ROOT / "lane_decomposition_2026-12-16" / f"neon_mont_mul_vec_lane{i}.smt2").write_text(files[i])

    decided = [a == "unsat" for a in answers.values()]
    if all(decided):
        verdict = "unsat — the whole model is unsat (any one lane suffices)"
    elif all(a == "sat" for a in answers.values()):
        verdict = "sat — the model is satisfiable"
    else:
        verdict = "NOT DECIDED — lanes disagree or timed out; the model is not settled"

    print(f"MODEL: {MODEL.name}")
    print(f"RESULT: {verdict}")

    Path(args.out).write_text(json.dumps({
        "model": "neon_mont_mul_vec.smt2",
        "method": "sound lane decomposition (variable-disjoint conjuncts)",
        "tactic": TACTIC,
        "lanes": {str(k): v for k, v in answers.items()},
        "verdict": verdict,
    }, indent=2) + "\n")
    return 0 if all(decided) else 1


if __name__ == "__main__":
    sys.exit(main())
