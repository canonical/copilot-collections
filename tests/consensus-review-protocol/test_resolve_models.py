#!/usr/bin/env python3
# Copyright 2026 Canonical Ltd.
# See LICENSE file for licensing details.

"""Unit/regression tests for resolve_models.py.

Run with:
    python3 -m unittest discover -s tests/consensus-review-protocol -v
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve().parents[2] / "skills" / "consensus-review-protocol" / "scripts" / "resolve_models.py"

_spec = importlib.util.spec_from_file_location("resolve_models", SCRIPT_PATH)
rm = importlib.util.module_from_spec(_spec)
sys.modules["resolve_models"] = rm
_spec.loader.exec_module(rm)

HARNESS_IDS = [
    "claude-haiku-4.5", "claude-haiku-5.5", "claude-opus-4.8", "claude-opus-4.8-fast",
    "claude-opus-5", "claude-opus-5.5", "claude-sonnet-5", "claude-sonnet-5.5",
    "gemini-3.8-flash", "gemini-3.9-carbon", "gemini-4-carbon", "gemini-4-neon",
    "gpt-5-mini", "gpt-5.3-codex", "gpt-5.4", "gpt-5.4-mini",
    "gpt-5.6-sol", "gpt-5.6-luna", "gpt-6-sol", "gpt-6.1-sol", "gpt-6.2-sol", "kimi-k3",
    "mai-code-1.1-flash",
]


def run_cli(*args):
    return subprocess.run([sys.executable, str(SCRIPT_PATH), *args], capture_output=True, text=True)


class ParseTests(unittest.TestCase):
    def test_parses_suffix(self):
        self.assertEqual(rm.parse_model_id("gpt-6.1-sol"), ("gpt", (6, 1), "sol"))

    def test_parses_no_suffix(self):
        self.assertEqual(rm.parse_model_id("claude-opus-5.5"), ("claude-opus", (5, 5), None))

    def test_multi_part_suffix(self):
        self.assertEqual(rm.parse_model_id("mai-code-1.1-flash"), ("mai-code", (1, 1), "flash"))

    def test_case_and_whitespace_insensitive(self):
        self.assertEqual(rm.parse_model_id("  Claude-Sonnet-5 "), ("claude-sonnet", (5,), None))

    def test_unversioned_ignored(self):
        self.assertIsNone(rm.parse_model_id("kimi-k3"))
        self.assertIsNone(rm.parse_model_id("claude-opus-latest"))


class ResolveTests(unittest.TestCase):
    def test_harness_list_picks_newest(self):
        chosen, checks = rm.resolve(HARNESS_IDS)
        self.assertEqual(chosen, {"gpt": "gpt-6.2-sol", "gemini": "gemini-4-carbon", "opus": "claude-opus-5.5"})
        self.assertEqual(rm.derive_result(checks), "pass")

    def test_family_order_is_gpt_gemini_opus(self):
        chosen, _ = rm.resolve(HARNESS_IDS)
        self.assertEqual(list(chosen), ["gpt", "gemini", "opus"])

    def test_variant_suffix_excluded(self):
        chosen, _ = rm.resolve(
            ["claude-opus-5", "claude-opus-9-fast", "gemini-4-carbon", "gemini-9-flash", "gpt-5-sol", "gpt-9-luna"]
        )
        self.assertEqual(chosen["opus"], "claude-opus-5")
        self.assertEqual(chosen["gemini"], "gemini-4-carbon")
        self.assertEqual(chosen["gpt"], "gpt-5-sol")

    def test_numeric_not_lexical_ordering(self):
        chosen, _ = rm.resolve(["gpt-4.9-sol", "gpt-4.10-sol", "gemini-4-carbon", "claude-opus-5"])
        self.assertEqual(chosen["gpt"], "gpt-4.10-sol")

    def test_minor_beats_bare_major(self):
        chosen, _ = rm.resolve(
            ["gpt-6-sol", "gpt-6.1-sol", "gemini-4.1-carbon", "gemini-4-carbon", "claude-opus-4.8"]
        )
        self.assertEqual(chosen["gpt"], "gpt-6.1-sol")
        self.assertEqual(chosen["gemini"], "gemini-4.1-carbon")
        self.assertEqual(chosen["opus"], "claude-opus-4.8")

    def test_missing_family_fails(self):
        chosen, checks = rm.resolve(["gemini-4-carbon", "claude-opus-5", "gpt-5.4"])
        self.assertIsNone(chosen["gpt"])
        self.assertEqual(checks["family_resolved"]["failed"], ["gpt"])
        self.assertEqual(rm.derive_result(checks), "fail")

    def test_tie_needs_review(self):
        chosen, checks = rm.resolve(["claude-opus-5", "claude-opus-5.0", "gemini-4-carbon", "gpt-6-sol"])
        self.assertIsNone(chosen["opus"])
        self.assertEqual(checks["family_unambiguous"]["failed"], ["opus"])
        self.assertEqual(rm.derive_result(checks), "needs_review")

    def test_duplicate_identical_id_is_not_tie(self):
        chosen, checks = rm.resolve(["gpt-6-sol", "gpt-6-sol", "gemini-4-carbon", "claude-opus-5"])
        self.assertEqual(chosen["gpt"], "gpt-6-sol")
        self.assertTrue(checks["family_unambiguous"]["ok"])

    def test_preserves_original_casing(self):
        chosen, _ = rm.resolve(["GPT-6-sol", "gemini-4-carbon", "claude-opus-5"])
        self.assertEqual(chosen["gpt"], "GPT-6-sol")


class CliTests(unittest.TestCase):
    def test_json_shape_and_exit_pass(self):
        proc = run_cli("--json", "--available", *HARNESS_IDS)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertEqual(set(payload), {"available", "families", "result", "checks"})
        self.assertEqual(payload["available"], len(HARNESS_IDS))
        self.assertEqual(payload["result"], "pass")
        for check in payload["checks"].values():
            self.assertEqual(set(check), {"blocking", "ok", "failed"})

    def test_comma_separated_input(self):
        proc = run_cli("--json", "--available", "gpt-6-sol,gemini-4-carbon,claude-opus-5")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(proc.stdout)["available"], 3)

    def test_exit_fail(self):
        self.assertEqual(run_cli("--json", "--available", "gpt-6-sol").returncode, 1)

    def test_exit_needs_review(self):
        proc = run_cli("--available", "gpt-6-sol", "gpt-6.0-sol", "gemini-4-carbon", "claude-opus-5")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("family_unambiguous: gpt", proc.stdout)

    def test_no_available_is_usage_error(self):
        self.assertEqual(run_cli("--json").returncode, 3)
        self.assertEqual(run_cli("--json", "--available").returncode, 3)


if __name__ == "__main__":
    unittest.main()
