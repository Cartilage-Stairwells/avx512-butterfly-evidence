#!/usr/bin/env python3
"""Generation-time provenance for the sealed SMT models.

# The gap this closes

`SMT_MODEL_PROVENANCE.md` (sealed 2026-11-07, not edited here) states its own
limit plainly:

    generation_provenance: NOT_ESTABLISHED_RETROACTIVELY — the scripts were
    generated before this record existed, so this binds them to the source as
    of bound_at_utc, not to the source at generation time.

It also names the reason: `gen_smt_avx512.py` "builds them from Python constants
and reads neither the implementation nor the test". The models were sealed, the
source was sealed, and nothing tied the one to the other at the moment of
creation.

This script establishes two of the three things that were missing, and reports
the third as still open rather than implying it.

| Line | Question | How it is answered |
|---|---|---|
| `CONSTANT_DERIVATION` | do the constants inside the sealed models come from the Rust source? | `BABYBEAR_P` and `BABYBEAR_NEG_INV` are parsed out of `src/field/babybear/constants.rs`, `MU` is *derived* from `NEG_INV` rather than read, and the resulting literals are then required to appear in the sealed model bytes |
| `GENERATOR_INTEGRITY` | are the generators the bytes this record was built against? | sha256 of both generators against the manifest |
| `MODEL_REPRODUCTION` | do the sealed models come out of the generators byte-for-byte? | every model with a recorded command is regenerated and compared |
| `RESULT` | | `PASS`, `FAIL`, or `INCOMPLETE` |

# What is still not established, and is not claimed here

The instruction *schedule* is hand-encoded in the generators: the Python models
`_mm512_*` semantics by hand rather than extracting them from `src/vector/avx512.rs`
with a compiler. So this record binds the constants and the model bytes to the
source; it does not prove that the hand-encoded schedule matches the Rust
instruction sequence. That link remains what it was: the pinned-intrinsics test
plus review.

Six sealed models are hand-authored SMT-LIB with no generator at all. They are
listed as such rather than quietly omitted, because a reproduction rate quoted
without the denominator is a misleading number.

# Exit status

0 PASS, 1 FAIL, 2 INCOMPLETE — the same convention as `verify_smt_bindings.py`.
A missing source file reports INCOMPLETE, never PASS: an absent comparison is not
a successful comparison.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
MANIFEST = os.path.join(HERE, "SMT_GENERATION_MANIFEST.json")


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_rust_u32(src: str, symbol: str) -> int | None:
    """Parse `pub const SYMBOL: u32 = 0x...;` or a decimal literal."""
    m = re.search(
        rf"pub\s+const\s+{re.escape(symbol)}\s*:\s*u32\s*=\s*(0x[0-9A-Fa-f_]+|[0-9_]+)\s*;",
        src,
    )
    if not m:
        return None
    raw = m.group(1).replace("_", "")
    return int(raw, 16) if raw.lower().startswith("0x") else int(raw, 10)


def parse_generator_const(src: str, name: str) -> int | None:
    """Parse `NAME = "#x..."` out of a generator module."""
    m = re.search(rf'^{re.escape(name)}\s*=\s*"#x([0-9A-Fa-f]+)"', src, re.MULTILINE)
    return int(m.group(1), 16) if m else None


def run_generator(argv: list[str], outdir: str, cwd: str) -> bytes:
    """Run a generator and capture its stdout."""
    proc = subprocess.run(
        ["python3", *argv],
        cwd=cwd,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"generator {' '.join(argv)} exited {proc.returncode}: "
            f"{proc.stderr.decode('utf-8', 'replace')[:400]}"
        )
    return proc.stdout


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--source-root",
        default=None,
        help="path to the avx512-butterfly checkout (default: ../avx512-butterfly)",
    )
    ap.add_argument(
        "--models-only",
        action="store_true",
        help=(
            "skip constant derivation when the proving-system source is not present "
            "(CI checks out this repository alone). Skipped source checks are printed as "
            "NOT RUN and make the overall result INCOMPLETE."
        ),
    )
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()

    source_root = args.source_root or os.path.join(os.path.dirname(REPO), "avx512-butterfly")
    manifest = json.load(open(MANIFEST, encoding="utf-8"))

    failures: list[str] = []
    incompletes: list[str] = []

    def emit(tag: str, status: str, detail: str) -> None:
        if not args.quiet or status != "PASS":
            print(f"{tag}: {status} — {detail}")

    # ---------------------------------------------------------------- constants
    constants_rel = "src/field/babybear/constants.rs"
    constants_path = os.path.join(source_root, constants_rel)
    p_src = mu_src = None
    source_derivation_skipped = False
    if not os.path.exists(constants_path):
        if args.models_only:
            source_derivation_skipped = True
            incompletes.append(
                f"{constants_rel} not found under {source_root}; source-derived checks were skipped"
            )
            emit(
                "CONSTANT_DERIVATION",
                "NOT RUN",
                f"{constants_rel} is not present in this checkout; constant derivation was "
                f"not performed here. Run with --source-root to include it.",
            )
        else:
            incompletes.append(f"{constants_rel} not found under {source_root}")
            emit("CONSTANT_DERIVATION", "INCOMPLETE", f"{constants_rel} not found; nothing compared")
    else:
        src = open(constants_path, encoding="utf-8").read()
        p_rust = parse_rust_u32(src, "BABYBEAR_P")
        neg_inv_rust = parse_rust_u32(src, "BABYBEAR_NEG_INV")
        if p_rust is None or neg_inv_rust is None:
            incompletes.append("could not parse BABYBEAR_P / BABYBEAR_NEG_INV")
            emit("CONSTANT_DERIVATION", "INCOMPLETE", "could not parse the constants from source")
        else:
            # MU is DERIVED from NEG_INV, not read from the source: the SMT models
            # use the unsigned representative of -P^-1 mod 2^32.
            mu_derived = (-neg_inv_rust) % (1 << 32)
            gen_src = open(os.path.join(HERE, "gen_smt_avx512.py"), encoding="utf-8").read()
            p_gen = parse_generator_const(gen_src, "P32")
            mu_gen = parse_generator_const(gen_src, "MU32")

            problems = []
            if p_gen != p_rust:
                problems.append(f"generator P32 {p_gen:#010x} != source {p_rust:#010x}")
            if mu_gen != mu_derived:
                problems.append(
                    f"generator MU32 {mu_gen:#010x} != derived -NEG_INV mod 2^32 {mu_derived:#010x}"
                )
            # sanity: the derived values must satisfy the Montgomery invariant
            if (p_rust * ((-mu_derived) % (1 << 32)) + 1) % (1 << 32) != 0:
                problems.append("derived MU does not satisfy P*neg_inv+1 == 0 mod 2^32")

            if problems:
                failures.extend(problems)
                emit("CONSTANT_DERIVATION", "FAIL", "; ".join(problems))
            else:
                p_src, mu_src = p_rust, mu_derived
                emit(
                    "CONSTANT_DERIVATION",
                    "PASS",
                    f"P={p_rust:#010x} from {constants_rel}; MU={mu_derived:#010x} derived from "
                    f"NEG_INV={neg_inv_rust:#010x}; both equal the generator's constants",
                )

    # ---------------------------------------------------------------- generators
    for gname, expected in manifest["generators"].items():
        gpath = os.path.join(HERE, gname)
        if not os.path.exists(gpath):
            incompletes.append(f"generator {gname} missing")
            emit("GENERATOR_INTEGRITY", "INCOMPLETE", f"{gname} missing")
            continue
        actual = sha256_file(gpath)
        if actual != expected:
            failures.append(f"{gname} digest {actual[:16]} != bound {expected[:16]}")
            emit("GENERATOR_INTEGRITY", "FAIL", f"{gname} is not the bound bytes")
        else:
            emit("GENERATOR_INTEGRITY", "PASS", f"{gname} {actual[:16]}…")

    # ------------------------------------------------------------- reproduction
    reproduced = 0
    mismatched: list[str] = []
    hand_authored: list[str] = []
    constant_checked = 0
    constant_problems: list[str] = []

    file_cache: dict = {}
    scratch = tempfile.mkdtemp(prefix="smt-regen-")
    with open(os.path.join(scratch, "keep"), "w") as fh:
        fh.write("scratch dir for regeneration\n")

    for entry in manifest["models"]:
        name = entry["file"]
        sealed_path = os.path.join(REPO, name)  # manifest paths are repo-relative
        if not os.path.exists(sealed_path):
            incompletes.append(f"sealed model {name} missing")
            continue
        sealed_bytes = open(sealed_path, "rb").read()
        sealed_digest = hashlib.sha256(sealed_bytes).hexdigest()

        if entry.get("generator") is None:
            hand_authored.append(name)
            continue

        argv = [os.path.join(HERE, entry["generator"]), *entry["argv"]]
        mode = entry.get("output", "stdout")
        cache_key = (entry["generator"], tuple(entry["argv"]))
        try:
            if mode == "file":
                # Generators that write files rather than stdout: run once per
                # (generator, argv) into a dedicated directory, then read.
                if cache_key not in file_cache:
                    outdir = os.path.join(scratch, f"gen-{len(file_cache)}")
                    os.makedirs(outdir, exist_ok=True)
                    subprocess.run(
                        ["python3", *argv],
                        cwd=outdir,
                        capture_output=True,
                        check=False,
                    )
                    file_cache[cache_key] = outdir
                produced = os.path.join(file_cache[cache_key], os.path.basename(name))
                if not os.path.exists(produced):
                    failures.append(f"{name}: generator did not produce this file")
                    mismatched.append(name)
                    continue
                out = open(produced, "rb").read()
            else:
                out = run_generator(argv, scratch, REPO)
        except RuntimeError as exc:
            failures.append(str(exc))
            mismatched.append(name)
            continue
        if out != sealed_bytes:
            mismatched.append(name)
            failures.append(
                f"{name}: regenerated digest {hashlib.sha256(out).hexdigest()[:16]} != sealed "
                f"{sealed_digest[:16]}"
            )
            continue
        reproduced += 1

        # The sealed bytes must carry the constants derived from the Rust source.
        # Mutation controls declare an empty expectation list: they carry a
        # deliberately wrong constant, which is the point of the control.
        if p_src is not None:
            literals = {
                "P": f"#x{p_src:08x}",
                "MU": f"#x{mu_src:08x}",
                "NEG_INV": f"#x{neg_inv_rust:08x}",
            }
            want = entry.get("expected_literals", [])
            text = sealed_bytes.decode("utf-8", "replace").lower()
            for label in want:
                lit = literals[label]
                if lit not in text:
                    constant_problems.append(
                        f"{name}: does not contain the source-derived {label} literal {lit}"
                    )
                else:
                    constant_checked += 1

    if mismatched:
        emit("MODEL_REPRODUCTION", "FAIL", f"{len(mismatched)} model(s) did not regenerate: "
             + ", ".join(mismatched[:6]) + ("…" if len(mismatched) > 6 else ""))
    elif incompletes:
        emit("MODEL_REPRODUCTION", "INCOMPLETE", f"{reproduced} reproduced, but inputs are missing")
    else:
        emit(
            "MODEL_REPRODUCTION",
            "PASS",
            f"{reproduced} model(s) regenerate byte-identically; {constant_checked} source-derived "
            f"literal check(s) passed across them; {len(hand_authored)} hand-authored (no generator)",
        )

    if constant_problems:
        failures.extend(constant_problems)
        emit("MODEL_CONSTANTS", "FAIL", "; ".join(constant_problems[:6]))
    elif p_src is not None:
        emit(
            "MODEL_CONSTANTS",
            "PASS",
            f"{constant_checked} source-derived literal check(s) passed "
            f"(P={p_src:#010x}, MU={mu_src:#010x}, NEG_INV={neg_inv_rust:#010x})",
        )
    elif source_derivation_skipped:
        emit(
            "MODEL_CONSTANTS",
            "NOT RUN",
            "source constants were unavailable; no source-derived literal checks were performed",
        )

    # ------------------------------------------------------------------ verdict
    print()
    if hand_authored:
        print(f"hand-authored, no generator (not a reproduction failure): {len(hand_authored)}")
        for n in hand_authored:
            print(f"  {n}")
        print()
    total_with_gen = reproduced + len(mismatched)
    print(
        f"summary: {total_with_gen} model(s) with a recorded generation command, "
        f"{reproduced} reproduced byte-identically; {len(hand_authored)} hand-authored"
    )

    if failures:
        print(f"RESULT: FAIL ({len(failures)} problem(s))")
        return 1
    if incompletes:
        print(f"RESULT: INCOMPLETE ({len(incompletes)} missing input(s))")
        return 2
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
