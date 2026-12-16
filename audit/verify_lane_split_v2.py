#!/usr/bin/env python3
"""Split a multi-lane SMT obligation into per-lane obligations, soundly.

Corrected reasoning (see SMT_LANE_DECOMPOSITION_2026-12-16_ERRATUM.md). The v1
script's *behaviour* was right, but its prose stated the implication backwards.

Two shapes occur in this bundle, and they need opposite per-lane checks.

  SHAPE A — the claim is `(not (and C0 ... C3))`, e.g. neon_mont_mul_vec.smt2.
      The model is unsat  <=>  `(and C0 ... C3)` is valid  <=>  every Ci is valid.
      Lane model `(assert (not Ci))` must be UNSAT, for every i.
      (An *unsatisfiable* Ci would make `(not (and ...))` satisfiable, i.e. the
      model SAT. So "one unsatisfiable conjunct decides it" is exactly wrong.)

  SHAPE B — the claim is `(or D0 ... D3)`, e.g. mutation_redc_wrong_p_equiv.smt2.
      The model is unsat  <=>  no assignment satisfies any Di  <=>  every Di is
      unsatisfiable.  Lane model `(assert Di)` must be UNSAT, for every i.

In BOTH shapes **every** lane must be decided. Variable-disjointness is what makes
each lane checkable on its own; it is not a licence to check only one.

The script checks the shape and the disjointness mechanically and refuses to
report a verdict when either premise fails.

Usage: python3 audit/verify_lane_split_v2.py --model <file.smt2> [--shape auto|A|B]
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
LANES = 4
TACTIC = "(check-sat-using (then simplify bit-blast (using-params sat :random_seed 7)))"


def claim_body(src):
    """The claim is the LAST assertion in the file, before (check-sat)."""
    start = src.rfind("(assert ")
    if start < 0:
        raise SystemExit("SHAPE: no claim assertion found")
    if src.find("(check-sat", start) < 0:
        raise SystemExit("SHAPE: the last assertion is not the one being checked")
    depth = 0
    for k in range(start, len(src)):
        if src[k] == "(":
            depth += 1
        elif src[k] == ")":
            depth -= 1
            if depth == 0:
                return src[start + len("(assert "):k]
    raise SystemExit("SHAPE: unbalanced claim")


def split_terms(body, prefix):
    """Return the four lane terms of a conjunction/disjunction of lane terms."""
    terms = []
    for i in range(LANES):
        key = prefix.format(i=i)
        start = body.find(key)
        if start < 0:
            raise SystemExit(f"SHAPE: lane {i} term {key!r} not found")
        depth = 0
        for k in range(start, len(body)):
            if body[k] == "(":
                depth += 1
            elif body[k] == ")":
                depth -= 1
                if depth == 0:
                    terms.append(body[start:k + 1])
                    break
        else:
            raise SystemExit(f"SHAPE: unbalanced lane {i} term")
    residue = body
    for t in terms:
        residue = residue.replace(t, "")
    if re.sub(r"\s+", "", residue) not in ("", "(and)", "(or)"):
        leftover = re.sub(r"\s+", " ", residue).strip()
        raise SystemExit(
            "SHAPE: the claim carries material beyond the four lane terms "
            "(" + repr(leftover) + "); the split would be unsound"
        )
    return terms


def build(src, term, lane, negate):
    head = src.split("(declare-const a0", 1)[0]
    names = sorted(set(re.findall(rf"\b[a-z_]+_{lane}\b", src)))
    lines = [head]
    for n in (f"a{lane}", f"b{lane}"):
        lines.append(f"(declare-const {n} (_ BitVec 32))")
        lines.append(f"(assert (bvult {n} #x78000001))")
    for m in re.finditer(rf"\(define-fun [a-z_0-9]+_{lane} \(\) [^\n]*", src):
        lines.append(m.group(0))
    lines.append(f"(assert {'(not ' + term + ')' if negate else term})")
    lines.append(TACTIC)
    lines.append("(exit)")
    return "\n".join(lines) + "\n"


def check_disjoint(src, lane):
    body = "\n".join(m.group(0) for m in re.finditer(rf"\(define-fun [a-z_0-9]+_{lane} \(\) [^\n]*", src))
    body += "\n" + "\n".join(re.findall(rf"\(define-fun [a-z_0-9]+_{lane} \(\) [^\n]*", src))
    symbols = set(re.findall(r"\b[a-z_]+[0-9]\b", body))
    inputs = {f"a{lane}", f"b{lane}"}
    foreign = {s for s in symbols if s not in inputs and not s.endswith(f"_{lane}")}
    if foreign:
        raise SystemExit(f"DISJOINT: lane {lane} references other lanes' symbols {sorted(foreign)}")
    return sorted(symbols)


def run(z3, text, timeout):
    with tempfile.NamedTemporaryFile("w", suffix=".smt2", delete=False) as fh:
        fh.write(text)
        path = fh.name
    try:
        p = subprocess.run([z3, f"-T:{timeout}", path], capture_output=True, text=True)
        out = (p.stdout or "").strip()
        err = (p.stderr or "").strip()
        answers = [ln.strip() for ln in out.splitlines()
                   if ln.strip() in ("sat", "unsat", "unknown", "timeout")]
        if not answers:
            raise SystemExit(
                "SOLVER: no sat/unsat/unknown answer; refusing to report one. "
                f"exit={p.returncode} stdout={out[-300:]!r} stderr={err[-300:]!r}"
            )
        return answers[-1]
    finally:
        Path(path).unlink(missing_ok=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--shape", default="auto", choices=["auto", "A", "B"])
    ap.add_argument("--z3", default=shutil.which("z3") or "z3")
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    model = Path(args.model)
    src = model.read_text()
    body = claim_body(src)

    shape = args.shape
    if shape == "auto":
        shape = "A" if body.startswith("(not ") else "B"
    if shape == "A":
        if not body.startswith("(not "):
            raise SystemExit("SHAPE: --shape A but the claim is not a negation")
        inner = body[len("(not "):].rstrip()
        if inner.endswith(")"):
            inner = inner[:-1]
        terms = split_terms(inner, "(and (bvult out_{i} ")
        negate = True
        label = "negated conjunction"
    else:
        terms = split_terms(body, "(or (not (= t_{i} t2_{i}))")
        negate = False
        label = "disjunction"

    print(f"MODEL: {model.name}  ({label}, {LANES} variable-disjoint lanes)")
    print("SHAPE: PASS — claim is exactly the four lane terms, nothing beyond them")
    for i in range(LANES):
        syms = check_disjoint(src, i)
        print(f"DISJOINT: PASS — lane {i} uses only {', '.join(syms)}")

    answers = {}
    for i in range(LANES):
        text = build(src, terms[i], i, negate)
        answers[i] = run(args.z3, text, args.timeout)
        print(f"lane {i}: {answers[i]}")

    all_unsat = all(a == "unsat" for a in answers.values())
    if all_unsat:
        verdict = "unsat — every lane obligation holds, so the model is unsat"
    elif any(a == "sat" for a in answers.values()):
        verdict = "sat — at least one lane admits a counterexample, so the model is sat"
    else:
        verdict = "NOT DECIDED — some lane did not answer; the model is not settled"
    print(f"RESULT: {verdict}")

    if args.out:
        Path(args.out).write_text(json.dumps({
            "model": model.name, "shape": label, "tactic": TACTIC,
            "lanes": {str(k): v for k, v in answers.items()}, "verdict": verdict,
        }, indent=2) + "\n")
    return 0 if all_unsat else 1


if __name__ == "__main__":
    sys.exit(main())
