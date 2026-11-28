#!/usr/bin/env python3
"""Unit/regression tests for check_resolutions.py.

Run with:
    python3 -m unittest discover -s tests/consensus-review-protocol -v
or:
    python3 tests/consensus-review-protocol/test_check_resolutions.py
"""

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve().parents[2] / "skills" / "consensus-review-protocol" / "scripts" / "check_resolutions.py"
REPO_ROOT = Path(__file__).resolve().parents[2]  # .../copilot-collections
REAL_RESOLUTIONS_FILE = (
    REPO_ROOT
    / ".github"
    / "consensus-review-protocol"
    / "consensus-review-protocol-skill"
    / "resolutions-v64.md"
)

_spec = importlib.util.spec_from_file_location("check_resolutions", SCRIPT_PATH)
cr = importlib.util.module_from_spec(_spec)
sys.modules["check_resolutions"] = cr
_spec.loader.exec_module(cr)


HEADER = "# Tech Lead Resolutions: TEST\n\n**Plan:** `plan.md`\n\n---\n\n## Instructions\n\nIgnored.\n\n"


def findings_doc(*entries: str, open_questions: str = "") -> str:
    body = HEADER
    body += "## Findings for Tech Lead Resolution\n\n"
    body += "\n\n---\n\n".join(entries)
    body += "\n\n---\n\n## Open Questions\n\n"
    body += open_questions
    body += "\n\n## Direct Companion File Edits Since Last Round\n\nAnswer: None\n"
    return body


def entry(
    id_: str,
    resolution: str,
    notes: str = "Apply as written.",
    severity: str = "IMPORTANT",
    summary: str = "A plain finding with no companion-file reference.",
    presents_options: str | None = None,
    approved: str | None = "yes",
    target: str | None = "plan",
    supersedes: str | None = None,
) -> str:
    lines = [f"### {id_}", "", f"**Severity:** {severity}"]
    if target is not None:
        lines.append(f"**Target:** {target}")
    if supersedes is not None:
        lines.append(f"**Supersedes:** {supersedes}")
    if presents_options:
        lines.append(f"**Presents options:** {presents_options}")
    lines.append("")
    lines.append(f"**Summary:** {summary}")
    lines.append("")
    lines.append("**Model positions:** All models agree.")
    lines.append("")
    lines.append("**Suggested fix:** Do the thing.")
    lines.append("")
    if approved is not None:
        lines.append(f"Approved: {approved}" if approved != "" else "Approved:")
    lines.append(f"Resolution: {resolution}")
    lines.append(f"Notes: {notes}" if notes else "Notes:")
    return "\n".join(lines)


def question(id_: str, answer: str = "", approved: str | None = "yes") -> str:
    app_line = (f"Approved: {approved}\n" if approved != "" else "Approved:\n") if approved is not None else ""
    ans_line = f"Answer: {answer}" if answer else "Answer:"
    return f"### {id_} — some open question\n\n**Finding ID:** `R1-X`\n\n**Question:** What should happen?\n\n{app_line}{ans_line}"


class TestParsing(unittest.TestCase):
    def test_minimal_pass(self):
        doc = findings_doc(entry("R1-PLAN-MERGED-B1", "ACCEPT"))
        findings, questions = cr.load_entries(doc)
        checks = cr.run_checks(findings, questions)
        self.assertEqual(cr.derive_result(checks), "pass")

    def test_entry_id_extraction(self):
        doc = findings_doc(entry("R2-PLAN-MERGED-I3", "REJECT"))
        findings, _ = cr.load_entries(doc)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].id, "R2-PLAN-MERGED-I3")


class TestRule1ResolutionValid(unittest.TestCase):
    def test_valid_values_pass(self):
        for value in ("ACCEPT", "reject", "  MODIFY  "):
            with self.subTest(value=value):
                doc = findings_doc(entry("R1-X", value, notes="ok" if "MODIFY" in value.upper() else ""))
                findings, questions = cr.load_entries(doc)
                checks = cr.run_checks(findings, questions)
                self.assertTrue(checks["rule_1_resolution_valid"]["ok"])

    def test_invalid_value_fails(self):
        doc = findings_doc(entry("R1-X", "MAYBE"))
        findings, questions = cr.load_entries(doc)
        checks = cr.run_checks(findings, questions)
        self.assertFalse(checks["rule_1_resolution_valid"]["ok"])
        self.assertEqual(checks["rule_1_resolution_valid"]["failed"], [{"id": "R1-X", "value": "MAYBE"}])
        self.assertEqual(cr.derive_result(checks), "fail")

    def test_trailing_text_fails(self):
        doc = findings_doc(entry("R1-X", "ACCEPT (with reservations)"))
        findings, questions = cr.load_entries(doc)
        checks = cr.run_checks(findings, questions)
        self.assertFalse(checks["rule_1_resolution_valid"]["ok"])
        self.assertEqual(
            checks["rule_1_resolution_valid"]["failed"],
            [{"id": "R1-X", "value": "ACCEPT (with reservations)"}],
        )

    def test_missing_resolution_field_fails(self):
        text = (
            "### R1-X\n\n**Severity:** IMPORTANT\n**Summary:** no resolution field at all.\n"
        )
        doc = findings_doc(text)
        findings, questions = cr.load_entries(doc)
        checks = cr.run_checks(findings, questions)
        self.assertFalse(checks["rule_1_resolution_valid"]["ok"])
        self.assertEqual(checks["rule_1_resolution_valid"]["failed"], [{"id": "R1-X", "value": None}])


class TestRule2NotesRequired(unittest.TestCase):
    def test_modify_blank_notes_fails(self):
        doc = findings_doc(entry("R2-X", "MODIFY", notes=""))
        findings, questions = cr.load_entries(doc)
        checks = cr.run_checks(findings, questions)
        self.assertFalse(checks["rule_2_notes_required"]["ok"])
        self.assertEqual(checks["rule_2_notes_required"]["failed"], ["R2-X"])
        self.assertEqual(cr.derive_result(checks), "fail")

    def test_modify_placeholder_notes_fails(self):
        doc = findings_doc(entry("R2-X", "MODIFY", notes="<!-- fill in -->"))
        findings, questions = cr.load_entries(doc)
        checks = cr.run_checks(findings, questions)
        self.assertFalse(checks["rule_2_notes_required"]["ok"])

    def test_modify_with_notes_passes(self):
        doc = findings_doc(entry("R2-X", "MODIFY", notes="Apply option A."))
        findings, questions = cr.load_entries(doc)
        checks = cr.run_checks(findings, questions)
        self.assertTrue(checks["rule_2_notes_required"]["ok"])
        self.assertEqual(cr.derive_result(checks), "pass")

    def test_conflicted_blank_notes_fails_regardless_of_resolution(self):
        doc = findings_doc(entry("R2-X", "ACCEPT", notes="", severity="NICE-TO-HAVE -- **CONFLICTED**"))
        findings, questions = cr.load_entries(doc)
        checks = cr.run_checks(findings, questions)
        self.assertFalse(checks["rule_2_notes_required"]["ok"])
        self.assertEqual(checks["rule_2_notes_required"]["failed"], ["R2-X"])

    def test_accept_reject_blank_notes_is_fine(self):
        doc = findings_doc(
            entry("R2-A", "ACCEPT", notes="", target="none (no-op)"),
            entry("R2-B", "REJECT", notes="", target="plan"),
        )
        findings, questions = cr.load_entries(doc)
        checks = cr.run_checks(findings, questions)
        self.assertTrue(checks["rule_2_notes_required"]["ok"])
        self.assertEqual(cr.derive_result(checks), "pass")


class TestRule2CompanionTargetAdvisory(unittest.TestCase):
    def test_companion_path_with_blank_notes_is_needs_review_not_fail(self):
        doc = findings_doc(
            entry(
                "R2-N1",
                "ACCEPT",
                notes="",
                target=None,
                summary="Amend `references/review-general.md` to add a clause.",
            )
        )
        findings, questions = cr.load_entries(doc)
        checks = cr.run_checks(findings, questions)
        self.assertTrue(checks["rule_2_notes_required"]["ok"])  # not a blocking rule 2 hit
        self.assertFalse(checks["rule_2_companion_target_advisory"]["ok"])
        self.assertEqual(checks["rule_2_companion_target_advisory"]["failed"], ["R2-N1"])
        self.assertEqual(cr.derive_result(checks), "needs_review")

    def test_companion_path_with_notes_present_is_ok(self):
        doc = findings_doc(
            entry(
                "R2-N2",
                "ACCEPT",
                notes="Target file: `references/review-general.md` -- add clause X.",
                target=None,
                summary="Amend `references/review-general.md` to add a clause.",
            )
        )
        findings, questions = cr.load_entries(doc)
        checks = cr.run_checks(findings, questions)
        self.assertTrue(checks["rule_2_companion_target_advisory"]["ok"])
        self.assertEqual(cr.derive_result(checks), "pass")

    def test_no_md_path_mention_never_flagged(self):
        doc = findings_doc(
            entry("R2-N3", "ACCEPT", notes="", target=None, summary="No file paths mentioned at all.")
        )
        findings, questions = cr.load_entries(doc)
        checks = cr.run_checks(findings, questions)
        self.assertTrue(checks["rule_2_companion_target_advisory"]["ok"])
        self.assertEqual(cr.derive_result(checks), "pass")

    def test_blocking_failure_takes_precedence_over_needs_review(self):
        doc = findings_doc(
            entry("R2-BAD", "MAYBE"),
            entry(
                "R2-N1",
                "ACCEPT",
                notes="",
                target=None,
                summary="Amend `references/review-general.md` to add a clause.",
            ),
        )
        findings, questions = cr.load_entries(doc)
        checks = cr.run_checks(findings, questions)
        self.assertEqual(cr.derive_result(checks), "fail")


class TestStructureFailClosed(unittest.TestCase):
    def _result(self, doc):
        findings, questions, problems = cr.load_structure(doc)
        return cr.derive_result(cr.run_checks(findings, questions, problems))

    def test_non_md_companion_path_is_advisory(self):
        doc = findings_doc(
            entry("R3-N1", "ACCEPT", notes="", target=None, summary="Edit `scripts/check_x.py` accordingly.")
        )
        findings, questions = cr.load_entries(doc)
        checks = cr.run_checks(findings, questions)
        self.assertEqual(checks["rule_2_companion_target_advisory"]["failed"], ["R3-N1"])
        self.assertEqual(cr.derive_result(checks), "needs_review")

    def test_backticked_non_path_not_flagged(self):
        doc = findings_doc(entry("R3-N2", "ACCEPT", summary="Use `ACCEPT` and `v1.2` here."))
        self.assertEqual(self._result(doc), "pass")

    def test_missing_findings_section_fails(self):
        self.assertEqual(self._result(HEADER + "## Open Questions\n\n"), "fail")

    def test_missing_open_questions_section_fails(self):
        self.assertEqual(self._result(HEADER + "## Findings for Tech Lead Resolution\n\n"), "fail")

    def test_empty_file_fails(self):
        self.assertEqual(self._result(""), "fail")

    def test_empty_wellformed_sections_pass(self):
        self.assertEqual(self._result(findings_doc()), "pass")

    def test_resolution_lines_without_entry_headings_fail(self):
        doc = HEADER + "## Findings for Tech Lead Resolution\n\nResolution: ACCEPT\n\n## Open Questions\n\n"
        self.assertEqual(self._result(doc), "fail")

    def test_duplicate_resolution_line_in_entry_fails(self):
        dup = entry("R3-D", "ACCEPT").replace(
            "Resolution: ACCEPT\n", "Resolution: ACCEPT\nResolution: REJECT\n"
        )
        doc = findings_doc(dup)
        self.assertEqual(self._result(doc), "fail")

    def test_numbered_headings_accepted(self):
        doc = findings_doc(entry("1. R3-A", "ACCEPT")).replace(
            "## Findings for Tech Lead Resolution", "## 2. Findings for Tech Lead Resolution"
        )
        findings, _, problems = cr.load_structure(doc)
        self.assertEqual(problems, [])
        self.assertEqual(findings[0].id, "R3-A")
        self.assertEqual(self._result(doc), "pass")

    def test_unreadable_file_fails(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "r.md"
            path.write_bytes(b"\xff\xfe\x00bad")
            self.assertEqual(cr.check_file(path)["result"], "fail")


class TestRule3AnswerRequired(unittest.TestCase):
    def test_blank_answer_fails(self):
        doc = findings_doc(entry("R1-X", "ACCEPT"), open_questions=question("Q1", answer=""))
        findings, questions = cr.load_entries(doc)
        checks = cr.run_checks(findings, questions)
        self.assertFalse(checks["rule_3_answer_required"]["ok"])
        self.assertEqual(checks["rule_3_answer_required"]["failed"], ["Q1"])
        self.assertEqual(cr.derive_result(checks), "fail")

    def test_placeholder_answer_fails(self):
        doc = findings_doc(entry("R1-X", "ACCEPT"), open_questions=question("Q1", answer="<!-- pending -->"))
        findings, questions = cr.load_entries(doc)
        checks = cr.run_checks(findings, questions)
        self.assertFalse(checks["rule_3_answer_required"]["ok"])

    def test_filled_answer_passes(self):
        doc = findings_doc(entry("R1-X", "ACCEPT"), open_questions=question("Q1", answer="Use option B."))
        findings, questions = cr.load_entries(doc)
        checks = cr.run_checks(findings, questions)
        self.assertTrue(checks["rule_3_answer_required"]["ok"])
        self.assertEqual(cr.derive_result(checks), "pass")

    def test_no_open_questions_is_vacuously_satisfied(self):
        doc = findings_doc(entry("R1-X", "ACCEPT"))
        findings, questions = cr.load_entries(doc)
        self.assertEqual(questions, [])
        checks = cr.run_checks(findings, questions)
        self.assertTrue(checks["rule_3_answer_required"]["ok"])


class TestRule4AcceptVsOptions(unittest.TestCase):
    def test_accept_with_presents_options_fails(self):
        doc = findings_doc(entry("R4-X", "ACCEPT", presents_options="A, B"))
        findings, questions = cr.load_entries(doc)
        checks = cr.run_checks(findings, questions)
        self.assertFalse(checks["rule_4_accept_vs_options"]["ok"])
        self.assertEqual(checks["rule_4_accept_vs_options"]["failed"], [{"id": "R4-X", "options": "A, B"}])
        self.assertEqual(cr.derive_result(checks), "fail")

    def test_modify_with_presents_options_passes(self):
        doc = findings_doc(entry("R4-X", "MODIFY", notes="Option A.", presents_options="A, B"))
        findings, questions = cr.load_entries(doc)
        checks = cr.run_checks(findings, questions)
        self.assertTrue(checks["rule_4_accept_vs_options"]["ok"])
        self.assertEqual(cr.derive_result(checks), "pass")

    def test_reject_with_presents_options_passes(self):
        doc = findings_doc(entry("R4-X", "REJECT", presents_options="A, B"))
        findings, questions = cr.load_entries(doc)
        checks = cr.run_checks(findings, questions)
        self.assertTrue(checks["rule_4_accept_vs_options"]["ok"])

    def test_accept_without_presents_options_passes(self):
        doc = findings_doc(entry("R4-X", "ACCEPT"))
        findings, questions = cr.load_entries(doc)
        checks = cr.run_checks(findings, questions)
        self.assertTrue(checks["rule_4_accept_vs_options"]["ok"])


class TestDeriveResultPrecedence(unittest.TestCase):
    def test_pass_when_all_ok(self):
        checks = {
            "a": {"blocking": True, "ok": True, "failed": []},
            "b": {"blocking": False, "ok": True, "failed": []},
        }
        self.assertEqual(cr.derive_result(checks), "pass")

    def test_needs_review_when_only_nonblocking_fails(self):
        checks = {
            "a": {"blocking": True, "ok": True, "failed": []},
            "b": {"blocking": False, "ok": False, "failed": ["X"]},
        }
        self.assertEqual(cr.derive_result(checks), "needs_review")

    def test_fail_when_blocking_fails_even_if_nonblocking_ok(self):
        checks = {
            "a": {"blocking": True, "ok": False, "failed": ["X"]},
            "b": {"blocking": False, "ok": True, "failed": []},
        }
        self.assertEqual(cr.derive_result(checks), "fail")

    def test_fail_takes_precedence_over_needs_review(self):
        checks = {
            "a": {"blocking": True, "ok": False, "failed": ["X"]},
            "b": {"blocking": False, "ok": False, "failed": ["Y"]},
        }
        self.assertEqual(cr.derive_result(checks), "fail")


class TestCLI(unittest.TestCase):
    def test_exit_codes(self):
        import subprocess
        import tempfile

        cases = [
            (findings_doc(entry("R1-X", "ACCEPT")), 0),
            (findings_doc(entry("R1-X", "MAYBE")), 1),
        ]
        for doc, expected_code in cases:
            with self.subTest(expected_code=expected_code):
                with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
                    f.write(doc)
                    path = f.name
                try:
                    proc = subprocess.run(
                        [sys.executable, str(SCRIPT_PATH), path, "--json"],
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(proc.returncode, expected_code, proc.stdout + proc.stderr)
                finally:
                    Path(path).unlink()

    def test_file_not_found_exit_code(self):
        import subprocess

        proc = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), "/nonexistent/path.md"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 3)


class TestRule0ApprovedAndPositionalParser(unittest.TestCase):
    def test_bare_approved_fails_rule_0(self):
        doc = findings_doc(entry("R1-X", "ACCEPT", approved=""))
        findings, questions, problems = cr.load_structure(doc)
        checks = cr.run_checks(findings, questions, problems)
        self.assertFalse(checks["rule_0_approved"]["ok"])
        self.assertEqual(checks["rule_0_approved"]["failed"], [{"id": "R1-X", "value": ""}])
        self.assertEqual(cr.derive_result(checks), "fail")

    def test_missing_approved_line_fails_structure_and_rule_0(self):
        doc = findings_doc(entry("R1-X", "ACCEPT", approved=None))
        findings, questions, problems = cr.load_structure(doc)
        checks = cr.run_checks(findings, questions, problems)
        self.assertIn("missing_approved: R1-X", problems)
        self.assertFalse(checks["rule_0_approved"]["ok"])
        self.assertEqual(cr.derive_result(checks), "fail")

    def test_case_insensitive_yes_passes_and_trailing_tokens_fail(self):
        doc_ok = findings_doc(entry("R1-X", "ACCEPT", approved="  YES  "))
        findings, questions, problems = cr.load_structure(doc_ok)
        self.assertEqual(cr.derive_result(cr.run_checks(findings, questions, problems)), "pass")

        doc_bad = findings_doc(entry("R1-X", "ACCEPT", approved="yes please"))
        findings, questions, problems = cr.load_structure(doc_bad)
        checks = cr.run_checks(findings, questions, problems)
        self.assertFalse(checks["rule_0_approved"]["ok"])

    def test_open_question_requires_approved_yes(self):
        doc = findings_doc(
            entry("R1-X", "ACCEPT"),
            open_questions=question("Q1", answer="Use X.", approved=""),
        )
        findings, questions, problems = cr.load_structure(doc)
        checks = cr.run_checks(findings, questions, problems)
        self.assertEqual(checks["rule_0_approved"]["failed"], [{"id": "Q1", "value": ""}])

    def test_descriptive_headings_and_bold_lines_inside_notes_preserved(self):
        multiline_notes = "Adopt Option A.\n\n**Step 1:** Update `SKILL.md`.\n**Step 2:** Verify."
        doc = findings_doc(
            entry("R1-B1 — Descriptive Finding Title", "MODIFY", notes=multiline_notes)
        )
        findings, questions, problems = cr.load_structure(doc)
        self.assertEqual(problems, [])
        self.assertEqual(findings[0].id, "R1-B1")
        self.assertIn("**Step 1:** Update `SKILL.md`.", findings[0].notes)
        self.assertIn("**Step 2:** Verify.", findings[0].notes)
        self.assertEqual(cr.derive_result(cr.run_checks(findings, questions, problems)), "pass")

    def test_explicit_target_field_controls_companion_advisory(self):
        doc_noop = findings_doc(
            entry(
                "R1-N1",
                "ACCEPT",
                notes="",
                target="none (no-op)",
                summary="Mentions `references/review-general.md` as background only.",
            )
        )
        f1, q1, p1 = cr.load_structure(doc_noop)
        c1 = cr.run_checks(f1, q1, p1)
        self.assertTrue(c1["rule_2_companion_target_advisory"]["ok"])
        self.assertEqual(cr.derive_result(c1), "pass")

        doc_comp = findings_doc(
            entry("R1-N2", "ACCEPT", notes="", target="companion — `references/review-general.md`")
        )
        f2, q2, p2 = cr.load_structure(doc_comp)
        c2 = cr.run_checks(f2, q2, p2)
        self.assertEqual(c2["rule_2_notes_required"]["failed"], ["R1-N2"])
        self.assertEqual(cr.derive_result(c2), "fail")

        doc_mixed = findings_doc(
            entry("R1-N3", "ACCEPT", notes="Apply both.", target="plan, companion — `scripts/x.py`")
        )
        f3, _q3, p3 = cr.load_structure(doc_mixed)
        self.assertEqual(p3, [])
        self.assertEqual(cr.target_kind(f3[0]), "plan_and_companion")
        self.assertTrue(cr.meets_companion_target_test(f3[0]))

        for bad_target in ("none pending", "companion —", "companion: `references/review-general.md`", "plan only"):
            with self.subTest(bad_target=bad_target):
                doc_bad = findings_doc(
                    entry("R1-BAD", "ACCEPT", notes="Apply.", target=bad_target)
                )
                fb, qb, pb = cr.load_structure(doc_bad)
                cb = cr.run_checks(fb, qb, pb)
                self.assertTrue(
                    any(p.startswith("invalid_target: R1-BAD") for p in pb),
                    msg=f"expected invalid_target for {bad_target!r}, got {pb}",
                )
                self.assertEqual(cr.derive_result(cb), "fail")

    def test_literal_approved_or_resolution_inside_notes_and_answer_preserved_verbatim(self):
        # (a) Missing real Approved: + literal Approved: yes inside Notes: MUST fail!
        doc_missing_app = findings_doc(
            entry("R1-A", "MODIFY", approved=None, notes="Quote:\nApproved: yes\nEnd quote.")
        )
        fa, qa, pa = cr.load_structure(doc_missing_app)
        ca = cr.run_checks(fa, qa, pa)
        self.assertIn("missing_approved: R1-A", pa)
        self.assertFalse(ca["rule_0_approved"]["ok"])
        self.assertEqual(cr.derive_result(ca), "fail")

        # (b) Valid Finding quoting column-0 Approved:/Resolution: inside Notes: passes verbatim
        doc_quotes = findings_doc(
            entry(
                "R1-B",
                "MODIFY",
                notes="Line 1\nApproved: yes\nResolution: ACCEPT\nTrailing line preserved.",
            ),
            open_questions=(
                "### Q1 — Multi-line question\n\n"
                "**Policy A:** Reject.\n**Policy B:** Allow.\n\n"
                "Approved: yes\n"
                "Answer: First line\nResolution: ACCEPT\nLast answer line preserved."
            ),
        )
        fb, qb, pb = cr.load_structure(doc_quotes)
        cb_res = cr.run_checks(fb, qb, pb)
        self.assertEqual(pb, [])
        self.assertEqual(cr.derive_result(cb_res), "pass")
        self.assertIn("Trailing line preserved.", fb[0].notes)
        self.assertIn("Last answer line preserved.", qb[0].answer)
        ext = cr.build_extract(doc_quotes)
        self.assertIn("Last answer line preserved.", ext)
        self.assertIn("**Policy A:** Reject.", ext)


class TestOutcomeTieredExtract(unittest.TestCase):
    def test_outcome_tiered_extract_and_no_write_on_fail(self):
        import subprocess
        import tempfile

        applied = entry(
            "R1-I1 — Applied item",
            "ACCEPT",
            notes="Target: `SKILL.md §Setup`. Add guard.",
            target="plan",
            summary="Verbose summary that should be stripped on applied items.",
        )
        rejected = entry(
            "R1-I2 — Rejected item",
            "REJECT",
            notes="Intentional trade-off.",
            summary="Rejected summary that MUST stay in extract.",
        )
        noop = entry(
            "R1-N1 — Recorded no-op",
            "ACCEPT",
            notes="",
            target="none (no-op)",
            summary="No-op summary that MUST stay in extract.",
        )
        skipped = entry(
            "R1-B1 — Deferred item",
            "MODIFY",
            notes="Ambiguous anchor.",
            summary="Skipped summary that MUST stay in extract.",
        )
        oq = "\n\n---\n\n".join(
            [
                question("Q1", answer="See R1-I1"),
                question("Q2", answer="skip"),
                question("Q3", answer="Keep synchronous execution."),
            ]
        )
        doc = findings_doc(applied, rejected, noop, skipped, open_questions=oq)

        with tempfile.TemporaryDirectory() as tmp:
            res_path = Path(tmp) / "resolutions-v1.md"
            ext_path = Path(tmp) / ".resolutions-v1-extract.md"
            res_path.write_text(doc)

            proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT_PATH),
                    str(res_path),
                    "--extract",
                    str(ext_path),
                    "--live-answer",
                    "R1-I1=Confirmed exact anchor",
                    "--skip",
                    "R1-B1=Anchor missing at apply time",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            extract = ext_path.read_text()
            self.assertNotIn("Verbose summary that should be stripped", extract)
            self.assertIn("**Status:** applied (ACCEPT)", extract)
            self.assertIn("Rejected summary that MUST stay in extract.", extract)
            self.assertIn("No-op summary that MUST stay in extract.", extract)
            self.assertIn("Skipped summary that MUST stay in extract.", extract)
            self.assertIn("PHASE-0-SKIP: Anchor missing at apply time", extract)
            self.assertIn("Closed via finding pointers:\n- Q1 (some open question) → See R1-I1", extract)
            self.assertIn("Answer: skip", extract)
            self.assertIn("Answer: Keep synchronous execution.", extract)
            self.assertIn("## Live Clarifications Applied This Round", extract)
            self.assertIn("- **R1-I1:** Confirmed exact anchor", extract)

            # --retain-applied-fix all keeps Suggested fix on applied entries
            ext_retain = cr.build_extract(doc, retain_applied_fix="all")
            self.assertIn("**Status:** applied (ACCEPT)\n\n**Suggested fix:**\nDo the thing.", ext_retain)

            # Atomic replacement over an existing extract leaves zero stray .tmp files
            proc_rewrite = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT_PATH),
                    str(res_path),
                    "--extract",
                    str(ext_path),
                    "--retain-applied-fix",
                    "all",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc_rewrite.returncode, 0, proc_rewrite.stdout + proc_rewrite.stderr)
            self.assertIn("**Suggested fix:**\nDo the thing.", ext_path.read_text())
            self.assertEqual(list(Path(tmp).glob("*.tmp")), [])

            # Fail gate: incomplete file MUST NOT write or overwrite extract
            bad_res = Path(tmp) / "resolutions-bad.md"
            bad_ext = Path(tmp) / ".resolutions-bad-extract.md"
            bad_res.write_text(findings_doc(entry("R1-X", "ACCEPT", approved="")))
            proc_bad = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), str(bad_res), "--extract", str(bad_ext)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc_bad.returncode, 1)
            self.assertFalse(bad_ext.exists())


if __name__ == "__main__":
    unittest.main()
