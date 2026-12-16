#!/usr/bin/env python3
"""Regression tests for full versus reduced generation-provenance runs."""

from __future__ import annotations

import hashlib
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest


SOURCE = pathlib.Path(__file__).resolve().parents[1] / "verify_smt_generation.py"


class GenerationVerifierModeTests(unittest.TestCase):
    def make_fixture(self, root: pathlib.Path) -> tuple[pathlib.Path, pathlib.Path]:
        audit = root / "audit"
        audit.mkdir(parents=True)
        script = audit / "verify_smt_generation.py"
        script.write_bytes(SOURCE.read_bytes())

        generator = audit / "gen_smt_avx512.py"
        generator.write_text(
            'P32 = "#x78000001"\n'
            'MU32 = "#x88000001"\n'
            'print("(assert (= p #x78000001))")\n',
            encoding="utf-8",
        )
        generator_digest = hashlib.sha256(generator.read_bytes()).hexdigest()
        manifest = {
            "generators": {"gen_smt_avx512.py": generator_digest},
            "models": [
                {
                    "file": "sample.smt2",
                    "generator": "gen_smt_avx512.py",
                    "argv": [],
                    "expected_literals": ["P"],
                }
            ],
        }
        (audit / "SMT_GENERATION_MANIFEST.json").write_text(
            json.dumps(manifest), encoding="utf-8"
        )
        (root / "sample.smt2").write_text(
            "(assert (= p #x78000001))\n", encoding="utf-8"
        )
        return script, root

    def test_models_only_without_source_is_incomplete_not_full_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            script, root = self.make_fixture(pathlib.Path(tmp))
            missing_source = root / "source-not-present"
            result = subprocess.run(
                [
                    sys.executable,
                    str(script),
                    "--source-root",
                    str(missing_source),
                    "--models-only",
                ],
                cwd=root,
                capture_output=True,
                text=True,
                check=False,
            )

        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("CONSTANT_DERIVATION: NOT RUN", result.stdout)
        self.assertIn("MODEL_CONSTANTS: NOT RUN", result.stdout)
        self.assertIn("RESULT: INCOMPLETE", result.stdout)
        self.assertNotIn("RESULT: PASS", result.stdout)

    def test_source_backed_run_can_report_full_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            script, root = self.make_fixture(pathlib.Path(tmp))
            source_root = root / "source"
            constants = source_root / "src" / "field" / "babybear" / "constants.rs"
            constants.parent.mkdir(parents=True)
            constants.write_text(
                "pub const BABYBEAR_P: u32 = 0x78000001;\n"
                "pub const BABYBEAR_NEG_INV: u32 = 0x77ffffff;\n",
                encoding="utf-8",
            )
            result = subprocess.run(
                [
                    sys.executable,
                    str(script),
                    "--source-root",
                    str(source_root),
                ],
                cwd=root,
                capture_output=True,
                text=True,
                check=False,
            )

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("CONSTANT_DERIVATION: PASS", result.stdout)
        self.assertIn("MODEL_CONSTANTS: PASS — 1 source-derived literal check(s)", result.stdout)
        self.assertIn("RESULT: PASS", result.stdout)


if __name__ == "__main__":
    unittest.main()
