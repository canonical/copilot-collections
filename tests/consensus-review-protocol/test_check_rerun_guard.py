#!/usr/bin/env python3
# Copyright 2026 Canonical Ltd.
# See LICENSE file for licensing details.

"""Unit/regression tests for check_rerun_guard.py.

Run:
    python3 -m unittest tests/consensus-review-protocol/test_check_rerun_guard.py -v
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "skills" / "consensus-review-protocol" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import check_rerun_guard as crg  # noqa: E402


def touch(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("x\n")
    return path


class TestStemVersionExtraction(unittest.TestCase):
    def test_unversioned_file_is_v1(self):
        stem, version = crg.extract_stem_version(Path("plans/my-feature.md"))
        self.assertEqual(stem, "my-feature")
        self.assertEqual(version, 1)

    def test_versioned_plan_strips_suffix(self):
        stem, version = crg.extract_stem_version(Path("plans/my-feature-v2.md"))
        self.assertEqual(stem, "my-feature")
        self.assertEqual(version, 2)

    def test_skill_shape_strips_suffix(self):
        stem, version = crg.extract_stem_version(Path(".github/skills/my-skill/SKILL-v21.md"))
        self.assertEqual(stem, "SKILL")
        self.assertEqual(version, 21)

    def test_multi_hyphen_name_strips_only_version_suffix(self):
        stem, version = crg.extract_stem_version(Path("plans/my-long-feature-name-v10.md"))
        self.assertEqual(stem, "my-long-feature-name")
        self.assertEqual(version, 10)

    def test_non_suffix_version_text_is_not_version(self):
        stem, version = crg.extract_stem_version(Path("plans/v2-plan.md"))
        self.assertEqual(stem, "v2-plan")
        self.assertEqual(version, 1)


class TestWorkdirAndRound(unittest.TestCase):
    def test_default_workdir_uses_protocol_path(self):
        self.assertEqual(
            crg.default_workdir("my-feature"),
            Path(".github/consensus-review-protocol/my-feature"),
        )

    def test_round_is_one_when_workdir_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(crg.count_round(Path(tmp) / "missing"), (1, []))

    def test_round_is_one_for_empty_workdir(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(crg.count_round(Path(tmp)), (1, []))

    def test_round_reads_highest_report_first_line_plus_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            workdir = Path(tmp)
            (workdir / "completion-report-v3.md").write_text("✅ Consensus Review x Round 2 Complete\n")
            (workdir / "completion-report-v10.md").write_text("✅ Consensus Review x Round 7 Complete\n")
            self.assertEqual(crg.count_round(workdir), (8, []))

    def test_current_version_report_excluded_from_round(self):
        with tempfile.TemporaryDirectory() as tmp:
            workdir = Path(tmp)
            (workdir / "completion-report-v1.md").write_text("Round 1 Complete\n")
            (workdir / "completion-report-v2.md").write_text("Round 2 Complete\n")
            self.assertEqual(crg.count_round(workdir, 2), (2, []))

    def test_legacy_workdir_fails_with_approximate_suggestion(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = touch(root / "plan-v4.md")
            work = root / "work"
            touch(work / "consolidated-v1.md")
            touch(work / "consolidated-v2.md")
            report = crg.check_plan(plan, work)
            self.assertEqual(report["result"], "fail")
            self.assertFalse(report["checks"]["round_counter"]["ok"])
            self.assertIn("suggested round 3 (approximate)", report["checks"]["round_counter"]["failed"][0])

    def test_current_version_consolidated_not_legacy(self):
        with tempfile.TemporaryDirectory() as tmp:
            workdir = Path(tmp)
            touch(workdir / "consolidated-v2.md")
            self.assertEqual(crg.count_round(workdir, 2), (1, []))

    def test_unparseable_report_first_line_fails_naming_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = touch(root / "plan-v3.md")
            work = root / "work"
            work.mkdir()
            (work / "completion-report-v2.md").write_text("no title here\n")
            report = crg.check_plan(plan, work)
            self.assertEqual(report["result"], "fail")
            self.assertIn("completion-report-v2.md", report["checks"]["round_counter"]["failed"][0])

    def test_consolidated_above_highest_report_and_below_input_fails_naming_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = touch(root / "plan-v4.md")
            work = root / "work"
            work.mkdir()
            (work / "completion-report-v2.md").write_text("✅ Consensus Review x Round 2 Complete\n")
            touch(work / "consolidated-v3.md")
            report = crg.check_plan(plan, work)
            self.assertEqual(report["result"], "fail")
            self.assertFalse(report["checks"]["round_counter"]["ok"])
            self.assertIn("consolidated-v3.md", report["checks"]["round_counter"]["failed"][0])

    def test_round_reads_first_matching_title_line_after_blank_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            workdir = Path(tmp)
            (workdir / "completion-report-v2.md").write_text(
                "\n✅ Consensus Review x Round 4 Complete\nDate: 2026-11-26\n"
            )
            self.assertEqual(crg.count_round(workdir, 3), (5, []))

    def test_round_matches_trailing_title_token_when_workdir_name_contains_round_complete(self):
        with tempfile.TemporaryDirectory() as tmp:
            workdir = Path(tmp)
            (workdir / "completion-report-v2.md").write_text(
                "✅ Consensus Review Roadmap Round 40 Complete Round 2 Complete\n"
            )
            self.assertEqual(crg.count_round(workdir, 3), (3, []))
            (workdir / "completion-report-v3.md").write_text("Round 1 Complete\n")
            self.assertEqual(crg.count_round(workdir, 4), (2, []))

    def test_workdir_that_is_a_file_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = touch(root / "plan-v1.md")
            work = touch(root / "work")
            self.assertEqual(crg.check_plan(plan, work)["result"], "fail")

    def test_missing_workdir_still_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = touch(root / "plan-v1.md")
            self.assertEqual(crg.check_plan(plan, root / "nope")["result"], "pass")

    def test_completion_report_alone_is_post_final_reopen_while_with_consolidated_is_crash_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = touch(root / "plan-v1.md")
            work = root / "work"
            work.mkdir()
            (work / "completion-report-v1.md").write_text("✅ Consensus Review plan Round 1 Complete\n")
            reopen = crg.check_plan(plan, work)
            self.assertEqual(reopen["result"], "pass")
            self.assertEqual(reopen["derived"]["state"], "post_final_reopen")
            self.assertEqual(reopen["derived"]["reviewed_version"], 2)
            self.assertEqual(reopen["derived"]["round"], 2)

            touch(work / "consolidated-v1.md")
            crash = crg.check_plan(plan, work)
            self.assertEqual(crash["result"], "needs_review")
            self.assertEqual(crash["derived"]["state"], "crash_recovery")
            self.assertIn(str(work / "completion-report-v1.md"), crash["checks"]["rerun_guard"]["failed"])

    def test_hint_only_claims_next_round_when_complete_next_set_exists(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = touch(root / "plan-v1.md")
            work = root / "work"
            work.mkdir()
            (work / "completion-report-v1.md").write_text("✅ Consensus Review plan Round 1 Complete\n")
            touch(work / "consolidated-v1.md")
            touch(work / "resolutions-v1.md")
            # Partial v2 (only plan-v2.md, no consolidated/resolutions/report) -> does not claim next round
            touch(root / "plan-v2.md")
            hint = crg.check_plan(plan, work)["rerun_hint"]
            self.assertNotIn("next round belongs", hint)
            # Complete v2 set -> claims next round belongs on plan-v2.md
            touch(work / "consolidated-v2.md")
            touch(work / "resolutions-v2.md")
            (work / "completion-report-v2.md").write_text("✅ Consensus Review plan Round 2 Complete\n")
            hint = crg.check_plan(plan, work)["rerun_hint"]
            self.assertIn("next round belongs on plan-v2.md", hint)


class TestSlugDerivation(unittest.TestCase):
    def test_documented_gpt_example(self):
        self.assertEqual(crg.slug_base("gpt-5.6-sol"), "gpt-5-6-sol")

    def test_documented_claude_example(self):
        self.assertEqual(crg.slug_base("Claude Opus 4.6"), "claude-opus-4-6")

    def test_slash_space_dot_and_hyphen_collapse(self):
        self.assertEqual(crg.slug_base("A//B  C.."), "a-b-c")

    def test_resolved_model_slugs(self):
        slugs = crg.derive_model_slugs(["gpt-6.1-sol", "claude-sonnet-5.5", "claude-opus-5"])
        self.assertEqual(slugs["gpt-6.1-sol"], "gpt-6-1-sol")
        self.assertEqual(slugs["claude-sonnet-5.5"], "claude-sonnet-5-5")
        self.assertEqual(slugs["claude-opus-5"], "claude-opus-5")

    def test_no_models_skips_slugs_and_minimum(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = touch(root / "plan-v4.md")
            report = crg.check_plan(plan, root / "work")
            self.assertEqual(report["derived"]["model_slugs"], {})
            self.assertTrue(report["checks"]["model_list_minimum"]["ok"])

    def test_leading_and_trailing_separators_stripped(self):
        self.assertEqual(crg.slug_base(" gpt-6.2-sol"), "gpt-6-2-sol")
        self.assertEqual(crg.slug_base("/claude-opus-5.5. "), "claude-opus-5-5")
        self.assertEqual(crg.derive_model_slugs([" gpt-6.2-sol", "claude-opus-5.5"]), {
            " gpt-6.2-sol": "gpt-6-2-sol",
            "claude-opus-5.5": "claude-opus-5-5",
        })


class TestRerunGuard(unittest.TestCase):
    def _paths(self):
        temp = tempfile.TemporaryDirectory()
        root = Path(temp.name)
        plan = touch(root / "plans" / "my-feature-v2.md")
        workdir = root / "work"
        workdir.mkdir()
        return temp, plan, workdir

    def test_clean_setup_has_no_rerun_failures(self):
        temp, plan, workdir = self._paths()
        with temp:
            stem, version = crg.extract_stem_version(plan)
            self.assertEqual(crg.find_rerun_artifacts(plan, stem, version, workdir), [])

    def test_detects_consolidated_independently(self):
        temp, plan, workdir = self._paths()
        with temp:
            touch(workdir / "consolidated-v2.md")
            stem, version = crg.extract_stem_version(plan)
            self.assertEqual(crg.find_rerun_artifacts(plan, stem, version, workdir), [str(workdir / "consolidated-v2.md")])

    def test_detects_next_resolutions_independently(self):
        temp, plan, workdir = self._paths()
        with temp:
            touch(workdir / "resolutions-v3.md")
            stem, version = crg.extract_stem_version(plan)
            self.assertEqual(crg.find_rerun_artifacts(plan, stem, version, workdir), [str(workdir / "resolutions-v3.md")])

    def test_detects_next_plan_independently_in_plan_directory(self):
        temp, plan, workdir = self._paths()
        with temp:
            touch(plan.parent / "my-feature-v3.md")
            stem, version = crg.extract_stem_version(plan)
            self.assertEqual(crg.find_rerun_artifacts(plan, stem, version, workdir), [str(plan.parent / "my-feature-v3.md")])

    def test_detects_blue_review_independently(self):
        temp, plan, workdir = self._paths()
        with temp:
            touch(workdir / "gpt-5-6-sol-blue-v2.md")
            stem, version = crg.extract_stem_version(plan)
            self.assertEqual(crg.find_rerun_artifacts(plan, stem, version, workdir), [str(workdir / "gpt-5-6-sol-blue-v2.md")])

    def test_detects_red_review_independently(self):
        temp, plan, workdir = self._paths()
        with temp:
            touch(workdir / "claude-red-v2.md")
            stem, version = crg.extract_stem_version(plan)
            self.assertEqual(crg.find_rerun_artifacts(plan, stem, version, workdir), [str(workdir / "claude-red-v2.md")])

    def test_detects_purple_review_independently(self):
        temp, plan, workdir = self._paths()
        with temp:
            touch(workdir / "opus-purple-v2.md")
            stem, version = crg.extract_stem_version(plan)
            self.assertEqual(crg.find_rerun_artifacts(plan, stem, version, workdir), [str(workdir / "opus-purple-v2.md")])

    def test_partial_and_dot_files_are_excluded(self):
        temp, plan, workdir = self._paths()
        with temp:
            touch(workdir / "consolidated-v2.md.partial")
            touch(workdir / ".resolutions-v3.md")
            touch(workdir / ".gpt-blue-v2.md")
            touch(workdir / "gpt-blue-v2.md.partial")
            stem, version = crg.extract_stem_version(plan)
            self.assertEqual(crg.find_rerun_artifacts(plan, stem, version, workdir), [])


class TestVersionedSiblingGuard(unittest.TestCase):
    def test_unversioned_plan_with_siblings_names_highest_numeric_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = touch(root / "plan.md")
            touch(root / "plan-v9.md")
            highest = touch(root / "plan-v10.md")
            self.assertEqual(crg.highest_versioned_sibling(plan, "plan", 1), str(highest))

    def test_unversioned_plan_without_siblings_does_not_fire(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = touch(root / "plan.md")
            touch(root / "other-v10.md")
            self.assertIsNone(crg.highest_versioned_sibling(plan, "plan", 1))

    def test_versioned_input_does_not_fire(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = touch(root / "plan-v2.md")
            touch(root / "plan-v10.md")
            self.assertIsNone(crg.highest_versioned_sibling(plan, "plan", 2))


class TestChecksAndResult(unittest.TestCase):
    def test_clean_setup_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = touch(root / "plan-v2.md")
            report = crg.check_plan(plan, root / "work")
            self.assertEqual(report["result"], "pass")
            self.assertEqual(report["derived"]["stem"], "plan")
            self.assertEqual(report["derived"]["version"], 2)

    def test_rerun_guard_is_needs_review_not_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = touch(root / "plan-v2.md")
            workdir = root / "work"
            touch(workdir / "consolidated-v2.md")
            report = crg.check_plan(plan, workdir)
            self.assertEqual(report["result"], "needs_review")
            self.assertFalse(report["checks"]["rerun_guard"]["blocking"])

    def test_versioned_sibling_guard_is_needs_review_not_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = touch(root / "plan.md")
            touch(root / "plan-v3.md")
            report = crg.check_plan(plan, root / "work")
            self.assertEqual(report["result"], "needs_review")
            self.assertFalse(report["checks"]["versioned_sibling_guard"]["blocking"])

    def test_model_minimum_is_blocking(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = touch(root / "plan.md")
            report = crg.check_plan(plan, root / "work", ["solo"])
            self.assertEqual(report["result"], "fail")
            self.assertFalse(report["checks"]["model_list_minimum"]["ok"])

    def test_duplicate_or_colliding_and_empty_model_slugs_fail_while_omitted_models_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = touch(root / "plan.md")
            for bad_models in (
                [" GPT-6.2-sol", "gpt-6.2-sol"],
                ["claude/opus-5.5", "claude-opus-5-5"],
            ):
                rep = crg.check_plan(plan, root / "work", bad_models)
                self.assertEqual(rep["result"], "fail")
                self.assertIn(
                    "duplicate_or_colliding_model_slugs",
                    rep["checks"]["model_list_minimum"]["failed"],
                )

            rep_empty = crg.check_plan(plan, root / "work", ["...", "gpt-6.2-sol"])
            self.assertEqual(rep_empty["result"], "fail")
            self.assertIn("empty_model_slug", rep_empty["checks"]["model_list_minimum"]["failed"])

            rep_final_round = crg.check_plan(plan, root / "work")
            self.assertEqual(rep_final_round["result"], "pass")
            self.assertTrue(rep_final_round["checks"]["model_list_minimum"]["ok"])

    def test_zero_indexed_v0_plan_suffix_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan_v0 = touch(root / "design-v0.md")
            rep = crg.check_plan(plan_v0, root / "work")
            self.assertEqual(rep["result"], "fail")
            self.assertFalse(rep["checks"]["plan_version_valid"]["ok"])
            self.assertIn("version_below_1: design-v0.md", rep["checks"]["plan_version_valid"]["failed"])

    def test_derive_result_pass_when_all_ok(self):
        checks = {"a": {"blocking": True, "ok": True, "failed": []}}
        self.assertEqual(crg.derive_result(checks), "pass")

    def test_derive_result_needs_review_for_nonblocking_failure(self):
        checks = {"a": {"blocking": False, "ok": False, "failed": ["x"]}}
        self.assertEqual(crg.derive_result(checks), "needs_review")

    def test_derive_result_blocking_failure_takes_precedence(self):
        checks = {
            "a": {"blocking": False, "ok": False, "failed": ["x"]},
            "b": {"blocking": True, "ok": False, "failed": ["y"]},
        }
        self.assertEqual(crg.derive_result(checks), "fail")


class TestCli(unittest.TestCase):
    script = SCRIPTS_DIR / "check_rerun_guard.py"

    def test_pass_exits_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            plan = touch(Path(tmp) / "plan.md")
            proc = subprocess.run(
                [sys.executable, str(self.script), str(plan), "--workdir", str(Path(tmp) / "work")],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_fail_exits_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            plan = touch(Path(tmp) / "plan.md")
            proc = subprocess.run(
                [
                    sys.executable,
                    str(self.script),
                    str(plan),
                    "--workdir",
                    str(Path(tmp) / "work"),
                    "--model",
                    "solo",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)

    def test_needs_review_exits_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = touch(root / "plan.md")
            touch(root / "plan-v2.md")
            proc = subprocess.run(
                [sys.executable, str(self.script), str(plan), "--workdir", str(root / "work")],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)

    def test_missing_file_exits_three(self):
        proc = subprocess.run(
            [sys.executable, str(self.script), "/nonexistent/plan.md"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 3)

    def test_json_output_shape(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = touch(root / "plan-v4.md")
            proc = subprocess.run(
                [
                    sys.executable,
                    str(self.script),
                    str(plan),
                    "--workdir",
                    str(root / "work"),
                    "--json",
                    "--model",
                    "gpt-6.1-sol",
                    "--model",
                    "claude-opus-5.5",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            payload = json.loads(proc.stdout)
            self.assertEqual(payload["plan"], str(plan))
            self.assertEqual(payload["derived"]["stem"], "plan")
            self.assertEqual(payload["derived"]["version"], 4)
            self.assertEqual(payload["derived"]["workdir"], str(root / "work"))
            self.assertEqual(payload["derived"]["round"], 1)
            self.assertEqual(payload["derived"]["model_slugs"]["gpt-6.1-sol"], "gpt-6-1-sol")
            self.assertIn("rerun_guard", payload["checks"])


class TestUnifiedVmStateMachine(unittest.TestCase):
    def test_external_version_fresh_first_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = touch(root / "design-v6.md")
            report = crg.check_plan(plan, root / "work")
            self.assertEqual(report["result"], "pass")
            self.assertEqual(report["derived"]["state"], "fresh_first_run")
            self.assertEqual(report["derived"]["version"], 6)
            self.assertEqual(report["derived"]["reviewed_version"], 6)
            self.assertEqual(report["derived"]["round"], 1)

    def test_clean_rerun_start_advances_reviewed_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = touch(root / "plan-v2.md")
            work = root / "work"
            work.mkdir()
            touch(work / "consolidated-v2.md")
            touch(work / "resolutions-v2.md")
            (work / "completion-report-v2.md").write_text("✅ Consensus Review plan Round 2 Complete\n")
            report = crg.check_plan(plan, work)
            self.assertEqual(report["result"], "pass")
            self.assertEqual(report["derived"]["state"], "clean_rerun_start")
            self.assertEqual(report["derived"]["reviewed_version"], 3)
            self.assertEqual(report["derived"]["round"], 3)

    def test_interrupted_phase_4_missing_completion_report_triggers_crash_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = touch(root / "plan-v2.md")
            work = root / "work"
            work.mkdir()
            (work / "completion-report-v1.md").write_text("✅ Consensus Review plan Round 1 Complete\n")
            touch(work / "consolidated-v2.md")
            touch(work / "resolutions-v2.md")
            # Missing completion-report-v2.md -> must NOT classify as clean_rerun_start!
            report = crg.check_plan(plan, work)
            self.assertEqual(report["result"], "needs_review")
            self.assertEqual(report["derived"]["state"], "crash_recovery")
            self.assertEqual(report["derived"]["reviewed_version"], 2)
            self.assertEqual(report["derived"]["round"], 2)

    def test_phase_0_checkpoint_detected_on_mid_round_crash(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan_v2 = touch(root / "plan-v2.md")
            plan_v3 = touch(root / "plan-v3.md")
            work = root / "work"
            work.mkdir()
            touch(work / "consolidated-v2.md")
            touch(work / "resolutions-v2.md")
            (work / "completion-report-v2.md").write_text("✅ Consensus Review plan Round 2 Complete\n")
            (work / ".phase-0-state-v3.json").write_text(
                '{"status": "completed", "state": "clean_rerun_start", "diff_mode": "full"}\n'
            )
            (work / ".resolutions-v2-extract.md").write_text("# extract\n")
            (work / ".diff-v2-to-v3.patch").write_text("No plan or companion-file text changes in this round.\n")

            rep_from_v2 = crg.check_plan(plan_v2, work)
            self.assertEqual(rep_from_v2["result"], "needs_review")
            self.assertEqual(rep_from_v2["derived"]["state"], "crash_recovery")
            self.assertEqual(rep_from_v2["derived"]["reviewed_version"], 3)
            self.assertTrue(rep_from_v2["derived"]["phase_0_checkpoint"])

            rep_from_v3 = crg.check_plan(plan_v3, work)
            self.assertEqual(rep_from_v3["result"], "needs_review")
            self.assertEqual(rep_from_v3["derived"]["state"], "crash_recovery")
            self.assertEqual(rep_from_v3["derived"]["reviewed_version"], 3)
            self.assertTrue(rep_from_v3["derived"]["phase_0_checkpoint"])

            # Missing .diff on disk -> phase_0_checkpoint False (diff is always kept on disk)
            (work / ".diff-v2-to-v3.patch").unlink()
            self.assertFalse(crg.check_plan(plan_v2, work)["derived"]["phase_0_checkpoint"])
            # Restore .diff, then missing target plan -> phase_0_checkpoint False
            (work / ".diff-v2-to-v3.patch").write_text("No plan or companion-file text changes in this round.\n")
            plan_v3.unlink()
            self.assertFalse(crg.check_plan(plan_v2, work)["derived"]["phase_0_checkpoint"])
            # Status-less `{}` JSON -> phase_0_checkpoint False
            touch(root / "plan-v3.md")
            (work / ".phase-0-state-v3.json").write_text("{}\n")
            rep_empty = crg.check_plan(plan_v2, work)
            self.assertEqual(rep_empty["derived"]["state"], "crash_recovery")
            self.assertFalse(rep_empty["derived"]["phase_0_checkpoint"])

    def test_v79_resolutions_only_complete_set_and_interrupted_phase_4_without_consolidated(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan_v1 = touch(root / "plan-v1.md")
            plan_v2 = touch(root / "plan-v2.md")
            work = root / "work"
            work.mkdir()
            touch(work / "resolutions-v1.md")
            (work / "completion-report-v1.md").write_text("✅ Consensus Review plan Round 1 Complete\n")
            # Interrupted Phase 4 on v2: resolutions-v2.md written, completion-report-v2.md absent, no consolidated
            touch(work / "resolutions-v2.md")
            rep_interrupted = crg.check_plan(plan_v2, work)
            self.assertEqual(rep_interrupted["derived"]["state"], "crash_recovery")
            self.assertEqual(rep_interrupted["derived"]["reviewed_version"], 2)
            self.assertIn("resume Phase 4 on v2", rep_interrupted["rerun_hint"])

            # Completed v2 round without consolidated-v2.md: running on plan-v1.md recognizes complete_set
            (work / "completion-report-v2.md").write_text("✅ Consensus Review plan Round 2 Complete\n")
            rep_complete_v1 = crg.check_plan(plan_v1, work)
            self.assertEqual(rep_complete_v1["derived"]["state"], "crash_recovery")
            self.assertIn("All v2 outputs exist", rep_complete_v1["rerun_hint"])

            # Clean re-run on plan-v2.md advances to v3 (Round 3)
            rep_clean_v2 = crg.check_plan(plan_v2, work)
            self.assertEqual(rep_clean_v2["result"], "pass")
            self.assertEqual(rep_clean_v2["derived"]["state"], "clean_rerun_start")
            self.assertEqual(rep_clean_v2["derived"]["reviewed_version"], 3)
            self.assertEqual(rep_clean_v2["derived"]["round"], 3)

    def test_normalise_plan_ref_strips_parenthetical_synced_with_note(self):
        raw = "`.github/consensus-review-protocol/skill/SKILL-v78.md` (synced with `skills/my-skill/SKILL.md`)"
        self.assertEqual(
            crg._normalise_plan_ref(raw),
            ".github/consensus-review-protocol/skill/SKILL.md",
        )
        self.assertEqual(
            crg._normalise_plan_ref("plans/spec-v4.md (draft copy)"),
            "plans/spec.md",
        )

    def test_workdir_collision_advisory_flags_cross_directory_mismatch_and_allows_synced_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill_a = touch(root / "skills" / "alpha" / "SKILL-v2.md")
            skill_b = touch(root / "skills" / "beta" / "SKILL-v2.md")
            mirror_a = touch(root / ".github" / "mirror" / "SKILL-v2.md")
            work = root / "work"
            work.mkdir()
            (work / "completion-report-v2.md").write_text("✅ Consensus Review SKILL Round 2 Complete\n")
            (work / "resolutions-v2.md").write_text(
                f"# Tech Lead Resolutions: SKILL v2\n\n"
                f"**Plan:** `{skill_a}` (synced with `{mirror_a}`)\n"
            )

            # Primary path and synced parenthetical path both pass cleanly
            rep_a = crg.check_plan(skill_a, work)
            self.assertTrue(rep_a["checks"]["workdir_collision"]["ok"])
            self.assertEqual(rep_a["result"], "pass")

            rep_mirror = crg.check_plan(mirror_a, work)
            self.assertTrue(rep_mirror["checks"]["workdir_collision"]["ok"])
            self.assertEqual(rep_mirror["result"], "pass")

            # Different directory sharing the same `SKILL` stem triggers non-blocking needs_review
            rep_b = crg.check_plan(skill_b, work)
            self.assertFalse(rep_b["checks"]["workdir_collision"]["ok"])
            self.assertFalse(rep_b["checks"]["workdir_collision"]["blocking"])
            self.assertEqual(rep_b["result"], "needs_review")

    def test_unversioned_plan_with_v1_provenance_suppresses_sibling_guard_on_clean_rerun(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = touch(root / "plan.md")
            work = root / "work"
            work.mkdir()
            touch(work / "consolidated-v1.md")
            touch(work / "resolutions-v1.md")
            (work / "completion-report-v1.md").write_text("✅ Consensus Review plan Round 1 Complete\n")
            # Round 2 clean re-run on plan.md before plan-v2.md exists -> pass, M=2
            rep_clean = crg.check_plan(plan, work)
            self.assertEqual(rep_clean["result"], "pass")
            self.assertEqual(rep_clean["derived"]["state"], "clean_rerun_start")
            self.assertEqual(rep_clean["derived"]["reviewed_version"], 2)

            # Once plan-v2.md is written by Phase 0, crash recovery fires without false sibling ambiguity
            touch(root / "plan-v2.md")
            rep_crash = crg.check_plan(plan, work)
            self.assertEqual(rep_crash["derived"]["state"], "crash_recovery")
            self.assertTrue(rep_crash["checks"]["versioned_sibling_guard"]["ok"])

    def test_in_progress_phase_0_marker_triggers_crash_recovery_before_plan_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan_v2 = touch(root / "plan-v2.md")
            work = root / "work"
            work.mkdir()
            touch(work / "consolidated-v2.md")
            touch(work / "resolutions-v2.md")
            (work / "completion-report-v2.md").write_text("✅ Consensus Review plan Round 2 Complete\n")
            (work / ".phase-0-state-v3.json").write_text('{"status": "in_progress", "state": "clean_rerun_start"}\n')
            rep = crg.check_plan(plan_v2, work)
            self.assertEqual(rep["result"], "needs_review")
            self.assertEqual(rep["derived"]["state"], "crash_recovery")
            self.assertEqual(rep["derived"]["reviewed_version"], 3)
            self.assertFalse(rep["derived"]["phase_0_checkpoint"])

    def test_interrupted_post_final_reopen_preserves_round_and_resumes_without_extract(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan_v4 = touch(root / "plan-v4.md")
            plan_v5 = touch(root / "plan-v5.md")
            work = root / "work"
            work.mkdir()
            (work / "completion-report-v4.md").write_text("✅ Consensus Review plan Round 4 Complete\n")
            (work / ".phase-0-state-v5.json").write_text(
                '{"status": "completed", "state": "post_final_reopen"}\n'
            )
            (work / ".diff-v4-to-v5.patch").write_text("No plan or companion-file text changes in this round.\n")

            rep_from_v4 = crg.check_plan(plan_v4, work)
            self.assertEqual(rep_from_v4["result"], "needs_review")
            self.assertEqual(rep_from_v4["derived"]["state"], "crash_recovery")
            self.assertEqual(rep_from_v4["derived"]["reviewed_version"], 5)
            self.assertEqual(rep_from_v4["derived"]["round"], 5)
            self.assertTrue(rep_from_v4["derived"]["phase_0_checkpoint"])

            rep_from_v5 = crg.check_plan(plan_v5, work)
            self.assertEqual(rep_from_v5["result"], "needs_review")
            self.assertEqual(rep_from_v5["derived"]["state"], "crash_recovery")
            self.assertEqual(rep_from_v5["derived"]["reviewed_version"], 5)
            self.assertEqual(rep_from_v5["derived"]["round"], 5)
            self.assertTrue(rep_from_v5["derived"]["phase_0_checkpoint"])

            # Audited post_final_reopen with source_resolutions requires .resolutions-v4-extract.md
            (work / ".phase-0-state-v5.json").write_text(
                '{"status": "completed", "state": "post_final_reopen", "source_resolutions": "resolutions-v3.md"}\n'
            )
            self.assertFalse(crg.check_plan(plan_v4, work)["derived"]["phase_0_checkpoint"])
            (work / ".resolutions-v4-extract.md").write_text("# audit extract\n")
            self.assertTrue(crg.check_plan(plan_v4, work)["derived"]["phase_0_checkpoint"])

    def test_interrupted_final_round_checkpoint_resumes_without_extract_or_diff(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan_v4 = touch(root / "plan-v4.md")
            plan_v5 = touch(root / "plan-v5.md")
            work = root / "work"
            work.mkdir()
            touch(work / "consolidated-v4.md")
            touch(work / "resolutions-v4.md")
            (work / "completion-report-v4.md").write_text("✅ Consensus Review plan Round 4 Complete\n")
            (work / ".phase-0-state-v5.json").write_text(
                '{"status": "completed", "state": "final_round"}\n'
            )

            rep = crg.check_plan(plan_v4, work)
            self.assertEqual(rep["result"], "needs_review")
            self.assertEqual(rep["derived"]["state"], "crash_recovery")
            self.assertEqual(rep["derived"]["reviewed_version"], 5)
            self.assertTrue(rep["derived"]["phase_0_checkpoint"])
            self.assertIn("Final Round step 4", rep["rerun_hint"])

            rep_v5 = crg.check_plan(plan_v5, work)
            self.assertIn("Final Round step 4", rep_v5["rerun_hint"])

            # Step-6 crash window: completion-report-v5.md written, .phase-0-state-v5.json not yet deleted ->
            # must stay in crash_recovery on v5 (Round 5), never advancing to post_final_reopen v6!
            (work / "completion-report-v5.md").write_text("✅ Consensus Review plan Round 5 Complete\n")
            rep_step6_v5 = crg.check_plan(plan_v5, work)
            self.assertEqual(rep_step6_v5["result"], "needs_review")
            self.assertEqual(rep_step6_v5["derived"]["state"], "crash_recovery")
            self.assertEqual(rep_step6_v5["derived"]["reviewed_version"], 5)
            self.assertEqual(rep_step6_v5["derived"]["round"], 5)
            self.assertTrue(rep_step6_v5["derived"]["phase_0_checkpoint"])
            self.assertIn("Final Round step 4", rep_step6_v5["rerun_hint"])

            rep_step6_v4 = crg.check_plan(plan_v4, work)
            self.assertEqual(rep_step6_v4["derived"]["state"], "crash_recovery")
            self.assertEqual(rep_step6_v4["derived"]["reviewed_version"], 5)
            self.assertEqual(rep_step6_v4["derived"]["round"], 5)
            self.assertIn("Final Round step 4", rep_step6_v4["rerun_hint"])

            # Once Final Round completes (completion-report-v5.md written and .phase-0-state-v5.json deleted),
            # invoking Setup on predecessor plan-v4.md reports completed Final Round rather than missing checkpoint
            (work / ".phase-0-state-v5.json").unlink()
            rep_done = crg.check_plan(plan_v4, work)
            self.assertEqual(rep_done["derived"]["state"], "crash_recovery")
            self.assertIn("Final round on v5 is already complete", rep_done["rerun_hint"])
            self.assertIn("plan-v5.md", rep_done["rerun_hint"])

    def test_v1_provenance_recognizes_synced_parenthetical_path_in_resolutions_v1(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            synced_dir = root / "skills" / "demo"
            synced_dir.mkdir(parents=True)
            unversioned_plan = touch(synced_dir / "SKILL.md")
            touch(synced_dir / "SKILL-v2.md")
            work = root / "work"
            work.mkdir()
            (work / "resolutions-v1.md").write_text(
                f"**Plan:** `{root / 'work' / 'SKILL-v1.md'}` (synced to `{unversioned_plan}`)\n"
            )
            (work / "completion-report-v1.md").write_text("✅ Consensus Review demo Round 1 Complete\n")

            self.assertTrue(crg.unversioned_has_v1_provenance(unversioned_plan, work))
            rep = crg.check_plan(unversioned_plan, work)
            self.assertTrue(rep["checks"]["versioned_sibling_guard"]["ok"])
            self.assertTrue(rep["checks"]["workdir_collision"]["ok"])

    def test_empty_candidate_plan_header_fails_v1_provenance_and_flags_collision(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            unversioned_plan = touch(root / "plan.md")
            touch(root / "plan-v2.md")
            work = root / "work"
            work.mkdir()
            (work / "resolutions-v1.md").write_text("**Plan:** (relocated)\n")
            (work / "completion-report-v1.md").write_text("✅ Consensus Review plan Round 1 Complete\n")

            self.assertFalse(crg.unversioned_has_v1_provenance(unversioned_plan, work))
            rep = crg.check_plan(unversioned_plan, work)
            self.assertEqual(rep["result"], "needs_review")
            self.assertFalse(rep["checks"]["versioned_sibling_guard"]["ok"])
            self.assertFalse(rep["checks"]["workdir_collision"]["ok"])
            self.assertEqual(rep["checks"]["workdir_collision"]["failed"], ["(relocated)"])

    def test_leftover_completed_checkpoint_alongside_report_triggers_crash_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan_v4 = touch(root / "plan-v4.md")
            plan_v5 = touch(root / "plan-v5.md")
            work = root / "work"
            work.mkdir()
            (work / "resolutions-v4.md").write_text("# res v4\n")
            (work / "completion-report-v4.md").write_text("✅ Consensus Review plan Round 4 Complete\n")
            (work / "resolutions-v5.md").write_text("# res v5\n")
            (work / "completion-report-v5.md").write_text("✅ Consensus Review plan Round 5 Complete\n")
            (work / ".phase-0-state-v5.json").write_text(
                '{"status": "completed", "state": "clean_rerun_start"}\n'
            )
            (work / ".diff-v4-to-v5.patch").write_text("diff\n")
            (work / ".resolutions-v4-extract.md").write_text("extract\n")

            # Same-version v5 invocation must catch leftover .phase-0-state-v5.json rather than clean_rerun_start
            rep_v5 = crg.check_plan(plan_v5, work)
            self.assertEqual(rep_v5["result"], "needs_review")
            self.assertEqual(rep_v5["derived"]["state"], "crash_recovery")
            self.assertEqual(rep_v5["derived"]["reviewed_version"], 5)
            self.assertEqual(rep_v5["derived"]["round"], 5)
            self.assertIn("Interrupted Phase 4 cleanup on v5", rep_v5["rerun_hint"])

            # Predecessor v4 invocation must not declare "All v5 outputs exist" while checkpoint remains
            rep_v4 = crg.check_plan(plan_v4, work)
            self.assertEqual(rep_v4["result"], "needs_review")
            self.assertEqual(rep_v4["derived"]["state"], "crash_recovery")
            self.assertEqual(rep_v4["derived"]["reviewed_version"], 5)
            self.assertNotIn("All v5 outputs exist", rep_v4["rerun_hint"])

            # Once Phase 4 Step 3 deletes .phase-0-state-v5.json, plan_v5 transitions cleanly to clean_rerun_start v6
            (work / ".phase-0-state-v5.json").unlink()
            rep_clean = crg.check_plan(plan_v5, work)
            self.assertEqual(rep_clean["result"], "pass")
            self.assertEqual(rep_clean["derived"]["state"], "clean_rerun_start")
            self.assertEqual(rep_clean["derived"]["reviewed_version"], 6)
            self.assertEqual(rep_clean["derived"]["round"], 6)


if __name__ == "__main__":
    unittest.main()
