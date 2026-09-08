#!/usr/bin/env python3
"""Deterministic completeness checker and compact extractor for a resolutions file.

Implements SKILL.md's Setup Rules 0-4 (resolutions completeness definition):

  Rule 0 - Every Finding entry and every Open Questions entry carries an
           `Approved:` field whose whitespace-trimmed, case-insensitive value is
           `yes` (never auto-bypassed when `Approved:` lines are absent).
  Rule 1 - Every `Resolution:` field is a same-line keyword matching ACCEPT,
           REJECT, or MODIFY (case-insensitive, whitespace-trimmed).
  Rule 2 - A non-blank, non-placeholder `Notes:` field is required on every
           non-REJECT entry whose `**Target:**` is not `none (no-op)`, every
           MODIFY entry, every CONFLICTED entry (any Resolution value), and every
           non-REJECT entry meeting the Companion-target test.
  Rule 3 - Every Open Questions entry has a non-blank, non-placeholder `Answer:` field.
  Rule 4 - `Resolution: ACCEPT` on an entry carrying `**Presents options:**` (or
           plain `Presents options:`) fails.

With `--extract <output_path>`, writes the deterministic outcome-tiered
`.resolutions-v<N>-extract.md` when `result` is `pass` or `needs_review` (never
writing or overwriting `<output_path>` when `result` is `fail`).

Structural failures (blocking, `structure_wellformed`): a required section
  (`Findings for Tech Lead Resolution`, `Open Questions`; numbered `## 2. ` headings
  accepted) is absent, the file is unreadable, an unclosed CommonMark fenced code
  block (`unclosed_code_fence`) is present, or an entry has missing/duplicate
  `Approved:` or `Resolution:` fields. An empty well-formed section passes.

Output format (--json):
  {
    "path": "...",
    "counts": {"findings": N, "open_questions": M},
    "result": "pass" | "needs_review" | "fail",
    "checks": {
      "<check_name>": {"blocking": bool, "ok": bool, "failed": [...]}
    }
  }

Exit status mirrors `result`: pass -> 0, fail -> 1, needs_review -> 2.
File-not-found or other usage errors -> 3.

Usage:
    python3 check_resolutions.py <path-to-resolutions-vN.md> [--json]
    python3 check_resolutions.py <path> --extract <output-path> [--live-answer ID=TEXT ...] [--live-disposition ID=REJECT|NOOP ...]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from pathlib import Path

PLACEHOLDER_RE = re.compile(r"^\s*(<!--.*-->\s*)*\s*$", re.DOTALL)
HTML_COMMENT_STRIP_RE = re.compile(r"<!--.*?-->", re.DOTALL)
OPEN_FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
CLOSE_FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})[ \t]*$")
HEADING_RE = re.compile(r"^##\s+(.*?)\s*$")
ENTRY_HEADING_RE = re.compile(r"^###\s+(.*?)\s*$")
FIELD_RE = re.compile(r"^\*\*([A-Za-z][A-Za-z /-]*?):\*\*\s*(.*)$")
PLAIN_HEADER_FIELD_RE = re.compile(
    r"^(Presents options|Depends on|Finding ID|Target|Supersedes):\s*(.*)$",
    re.IGNORECASE,
)
DECISION_STARTER_RE = re.compile(r"^(Approved|Resolution|Notes|Answer):(?:\s?(.*))?$")
POINTER_ANSWER_RE = re.compile(r"^See\s+`?([A-Za-z0-9_.-]+)`?\.?\s*$", re.IGNORECASE)

VALID_RESOLUTIONS = {"ACCEPT", "REJECT", "MODIFY"}
PROSE_FIELDS = frozenset({"Summary", "Model positions", "Decision guidance", "Suggested fix"})
CANONICAL_HEADER_NAMES = {
    "severity": "Severity",
    "source": "Source",
    "target": "Target",
    "supersedes": "Supersedes",
    "depends on": "Depends on",
    "presents options": "Presents options",
    "finding id": "Finding ID",
}

# Advisory heuristic fallback for entries lacking an explicit `**Target:**` header.
COMPANION_PATH_RE = re.compile(r"`((?!/|~)[\w.-]+(?:/[\w.-]+)*\.[A-Za-z][A-Za-z0-9]*)`")
NUMBER_PREFIX_RE = re.compile(r"^\d+[.)]\s+")
RESOLUTION_LINE_RE = re.compile(r"^(?:\*\*)?Resolution:\s*(.*)$", re.IGNORECASE)
APPROVED_LINE_RE = re.compile(r"^(?:\*\*)?Approved:\s*(.*)$", re.IGNORECASE)
FINDINGS_SECTION = "Findings for Tech Lead Resolution"
OPEN_QUESTIONS_SECTION = "Open Questions"
ATL_SECTION = "Additional Tech Lead Input"


class Entry:
    __slots__ = (
        "id",
        "heading",
        "fields",
        "prose",
        "approved",
        "approved_count",
        "resolution",
        "resolution_count",
        "notes",
        "answer",
        "body",
        "target_count",
        "misplaced_target",
    )

    def __init__(
        self,
        id_: str,
        heading: str,
        fields: dict[str, str],
        prose: dict[str, str],
        approved: str | None,
        approved_count: int,
        resolution: str | None,
        resolution_count: int,
        notes: str | None,
        answer: str | None,
        body: str,
        target_count: int = 0,
        misplaced_target: bool = False,
    ):
        self.id = id_
        self.heading = heading
        self.fields = fields
        self.prose = prose
        self.approved = approved
        self.approved_count = approved_count
        self.resolution = resolution
        self.resolution_count = resolution_count
        self.notes = notes
        self.answer = answer
        self.body = body
        self.target_count = target_count
        self.misplaced_target = misplaced_target


def is_placeholder(value: str | None) -> bool:
    if value is None:
        return True
    return bool(PLACEHOLDER_RE.match(value))


def strip_html_comments(text: str | None) -> str:
    if not text:
        return ""
    return HTML_COMMENT_STRIP_RE.sub("", text).strip()


def advance_fence(
    fence: tuple[str, int] | None, line: str
) -> tuple[tuple[str, int] | None, bool]:
    """Advance CommonMark fenced-code-block state; return `(new_fence, is_fence_delimiter)`."""
    if fence is None:
        m = OPEN_FENCE_RE.match(line)
        if not m:
            return None, False
        delim, info = m.group(1), m.group(2)
        if delim[0] == "`" and "`" in info:
            return None, False
        return (delim[0], len(delim)), True
    m = CLOSE_FENCE_RE.match(line)
    if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= fence[1]:
        return None, True
    return fence, False


def has_unclosed_fence(text: str) -> bool:
    """Return True if `text` ends inside an unclosed CommonMark fenced code block."""
    fence: tuple[str, int] | None = None
    for line in text.splitlines():
        fence, _ = advance_fence(fence, line)
    return fence is not None


def split_sections_with_preamble(text: str) -> tuple[str, dict[str, str]]:
    """Return `(preamble, sections)` keyed by normalized top-level `## ` heading (fence-aware)."""
    preamble_lines: list[str] = []
    sections: dict[str, list[str]] = {}
    current: str | None = None
    fence: tuple[str, int] | None = None
    for line in text.splitlines():
        fence, is_fence_delim = advance_fence(fence, line)
        if is_fence_delim or fence is not None:
            if current is None:
                preamble_lines.append(line)
            else:
                sections[current].append(line)
            continue
        m = HEADING_RE.match(line)
        if m:
            current = NUMBER_PREFIX_RE.sub("", m.group(1).strip())
            sections[current] = []
            continue
        if current is None:
            preamble_lines.append(line)
        else:
            sections[current].append(line)
    return "\n".join(preamble_lines).strip(), {k: "\n".join(v) for k, v in sections.items()}


def split_sections(text: str) -> dict[str, str]:
    return split_sections_with_preamble(text)[1]


def parse_entries(section_text: str, is_question: bool = False) -> list[Entry]:
    """Split a section's body into `### `-headed entries (fence-aware) and parse positionally."""
    entries: list[Entry] = []
    current_heading: str | None = None
    current_lines: list[str] = []
    fence: tuple[str, int] | None = None

    def flush() -> None:
        if current_heading is not None:
            entries.append(_build_entry(current_heading, current_lines, is_question=is_question))

    for line in section_text.splitlines():
        fence, is_fence_delim = advance_fence(fence, line)
        if is_fence_delim or fence is not None:
            current_lines.append(line)
            continue
        m = ENTRY_HEADING_RE.match(line)
        if m:
            flush()
            current_heading = m.group(1).strip()
            current_lines = []
            continue
        current_lines.append(line)
    flush()
    return entries


def _first_token(heading: str) -> str:
    heading = NUMBER_PREFIX_RE.sub("", heading.strip()).strip("`")
    return heading.split()[0].strip("`:") if heading.split() else heading


def _canonical_header_key(raw_key: str) -> str:
    return CANONICAL_HEADER_NAMES.get(raw_key.strip().lower(), raw_key.strip())


def _build_entry(heading: str, lines: list[str], is_question: bool = False) -> Entry:
    """Positional parser: metadata header -> prose sections -> trailing decision block (fence-aware)."""
    fields: dict[str, str] = {}
    prose_lists: dict[str, list[str]] = {}
    approved: str | None = None
    approved_count = 0
    resolution: str | None = None
    resolution_count = 0
    target_count = 0
    misplaced_target = False
    notes_lines: list[str] = []
    answer_lines: list[str] = []

    state = "header"  # "header" | "prose" | "decision"
    current_prose: str | None = None
    collecting: str | None = None  # "notes" | "answer" | None
    fence: tuple[str, int] | None = None

    for line in lines:
        fence, is_fence_delim = advance_fence(fence, line)
        if is_fence_delim or fence is not None:
            if state == "decision" and collecting == "notes":
                notes_lines.append(line)
            elif state == "decision" and collecting == "answer":
                answer_lines.append(line)
            elif state == "prose" and current_prose is not None:
                prose_lists[current_prose].append(line)
            elif is_question:
                state = "prose"
                current_prose = "Question"
                prose_lists.setdefault("Question", []).append(line)
            continue

        if line.strip() == "---":
            collecting = None
            continue

        if state == "decision" and collecting in ("notes", "answer"):
            # Once Notes: or Answer: begins, collect every remaining line up to `---`
            # or the next `### ` heading completely verbatim (never re-matching
            # Approved:/Resolution: inside Notes: or Answer:).
            if collecting == "notes":
                notes_lines.append(line)
            else:
                answer_lines.append(line)
            continue

        dec_m = DECISION_STARTER_RE.match(line)
        if dec_m:
            state = "decision"
            current_prose = None
            fname = dec_m.group(1)
            fval = (dec_m.group(2) or "").strip()
            if fname == "Approved":
                approved_count += 1
                approved = fval
                collecting = None
            elif fname == "Resolution":
                resolution_count += 1
                resolution = fval
                collecting = None
            elif fname == "Notes":
                notes_lines = [fval] if fval else []
                collecting = "notes"
            elif fname == "Answer":
                answer_lines = [fval] if fval else []
                collecting = "answer"
            continue

        bold_m = FIELD_RE.match(line)
        if bold_m:
            raw_name = bold_m.group(1).strip()
            val = bold_m.group(2).strip()
            if raw_name in PROSE_FIELDS:
                state = "prose"
                current_prose = raw_name
                prose_lists[current_prose] = [val] if val else []
                fields[raw_name] = val
                continue
            if is_question and _canonical_header_key(raw_name) != "Finding ID":
                state = "prose"
                current_prose = "Question"
                prose_lists.setdefault("Question", []).append(line)
                continue
            canon = _canonical_header_key(raw_name)
            if state == "header":
                if not is_question and canon == "Target":
                    target_count += 1
                fields[canon] = val
                continue
            if state in ("prose", "decision") and not is_question and canon == "Target":
                misplaced_target = True

        if state == "header":
            plain_hdr = PLAIN_HEADER_FIELD_RE.match(line)
            if plain_hdr:
                canon = _canonical_header_key(plain_hdr.group(1))
                if not is_question and canon == "Target":
                    target_count += 1
                fields[canon] = plain_hdr.group(2).strip()
                continue
            if not line.strip():
                continue
            if is_question:
                state = "prose"
                current_prose = "Question"
                prose_lists["Question"] = [line]
                continue

        if state in ("prose", "decision"):
            if (
                not is_question
                and (plain_hdr := PLAIN_HEADER_FIELD_RE.match(line))
                and _canonical_header_key(plain_hdr.group(1)) == "Target"
            ):
                misplaced_target = True
        if state == "prose":
            if current_prose is not None:
                prose_lists.setdefault(current_prose, []).append(line)
            elif is_question and line.strip():
                current_prose = "Question"
                prose_lists["Question"] = [line]

    prose = {k: "\n".join(v).strip() for k, v in prose_lists.items()}
    if "Summary" in prose:
        fields["Summary"] = prose["Summary"]
    notes = "\n".join(notes_lines).strip() if notes_lines else None
    answer = "\n".join(answer_lines).strip() if answer_lines else None

    return Entry(
        id_=_first_token(heading),
        heading=heading,
        fields=fields,
        prose=prose,
        approved=approved,
        approved_count=approved_count,
        resolution=resolution,
        resolution_count=resolution_count,
        notes=notes,
        answer=answer,
        body="\n".join(lines),
        target_count=target_count,
        misplaced_target=misplaced_target,
    )


def is_conflicted(entry: Entry) -> bool:
    severity = entry.fields.get("Severity", "")
    return "CONFLICTED" in severity.upper()


CANONICAL_COMPANION_TARGET_RE = re.compile(r"^companion\s+—\s+\S.*$", re.IGNORECASE)
CANONICAL_PLAN_AND_COMPANION_TARGET_RE = re.compile(
    r"^plan,\s*companion\s+—\s+\S.*$", re.IGNORECASE
)


def target_kind(entry: Entry) -> str | None:
    """Return `'none'`, `'companion'`, `'plan'`, `'plan_and_companion'`, `'other'`, or `None`."""
    if "Target" not in entry.fields:
        return None
    orig = " ".join(entry.fields.get("Target", "").split())
    raw = orig.lower()
    if not raw:
        return "other"
    if raw == "plan":
        return "plan"
    if raw == "none (no-op)":
        return "none"
    if CANONICAL_COMPANION_TARGET_RE.match(orig):
        return "companion"
    if CANONICAL_PLAN_AND_COMPANION_TARGET_RE.match(orig):
        return "plan_and_companion"
    return "other"


def meets_companion_target_test(entry: Entry) -> bool:
    """Deterministic `**Target:** companion` / `plan, companion` check, with backticked-path fallback."""
    kind = target_kind(entry)
    if kind is not None:
        return kind in ("companion", "plan_and_companion")
    summary_and_fix = entry.prose.get("Summary", "") + " " + entry.prose.get("Suggested fix", "")
    if not summary_and_fix.strip():
        summary_and_fix = entry.body
    return bool(COMPANION_PATH_RE.search(summary_and_fix))


def new_check(blocking: bool) -> dict:
    return {"blocking": blocking, "ok": True, "failed": []}


def run_checks(
    findings: list[Entry],
    questions: list[Entry],
    structure_failures: list[str] | None = None,
) -> dict:
    checks = {
        "structure_wellformed": new_check(True),
        "rule_0_approved": new_check(True),
        "rule_1_resolution_valid": new_check(True),
        "rule_2_notes_required": new_check(True),
        "rule_2_companion_target_advisory": new_check(False),
        "rule_3_answer_required": new_check(True),
        "rule_4_accept_vs_options": new_check(True),
    }

    checks["structure_wellformed"]["failed"] = list(structure_failures or [])

    for e in findings:
        # Rule 0
        if e.approved is None or e.approved.strip().lower() != "yes":
            checks["rule_0_approved"]["failed"].append({"id": e.id, "value": e.approved})

        # Rule 1
        if e.resolution is None:
            checks["rule_1_resolution_valid"]["failed"].append({"id": e.id, "value": None})
            continue
        raw = e.resolution.strip()
        first_token = raw.split()[0] if raw else ""
        remainder = raw[len(first_token) :].strip()
        if first_token.upper() not in VALID_RESOLUTIONS or remainder:
            checks["rule_1_resolution_valid"]["failed"].append({"id": e.id, "value": raw})
            continue

        resolution = first_token.upper()
        conflicted = is_conflicted(e)
        kind = target_kind(e)
        notes_blank = is_placeholder(e.notes)

        # Rule 2 (blocking): MODIFY, CONFLICTED, or explicit actionable Target (plan/companion/mixed)
        # on a non-REJECT entry.
        actionable_target = kind in ("plan", "companion", "plan_and_companion", "other") and resolution != "REJECT"
        if (resolution == "MODIFY" or conflicted or actionable_target) and notes_blank:
            checks["rule_2_notes_required"]["failed"].append(e.id)

        # Rule 2 advisory fallback when explicit `**Target:**` is absent on a non-REJECT entry.
        if kind is None and resolution != "REJECT" and meets_companion_target_test(e) and notes_blank:
            checks["rule_2_companion_target_advisory"]["failed"].append(e.id)

        # Rule 4
        if resolution == "ACCEPT" and "Presents options" in e.fields:
            checks["rule_4_accept_vs_options"]["failed"].append(
                {"id": e.id, "options": e.fields.get("Presents options", "")}
            )

    for e in questions:
        if e.approved is None or e.approved.strip().lower() != "yes":
            checks["rule_0_approved"]["failed"].append({"id": e.id, "value": e.approved})
        if is_placeholder(e.answer):
            checks["rule_3_answer_required"]["failed"].append(e.id)

    for check in checks.values():
        check["ok"] = len(check["failed"]) == 0

    return checks


def derive_result(checks: dict) -> str:
    if any(c["blocking"] and not c["ok"] for c in checks.values()):
        return "fail"
    if any(not c["blocking"] and not c["ok"] for c in checks.values()):
        return "needs_review"
    return "pass"


def load_entries(text: str) -> tuple[list[Entry], list[Entry]]:
    findings, questions, _ = load_structure(text)
    return findings, questions


def load_structure(text: str) -> tuple[list[Entry], list[Entry], list[str]]:
    """Parse entries and report structural problems (absent sections, missing/duplicate slots)."""
    sections = split_sections(text)
    problems: list[str] = []
    findings_section = sections.get(FINDINGS_SECTION)
    open_questions_section = sections.get(OPEN_QUESTIONS_SECTION)

    if findings_section is None:
        problems.append(f"missing_section: {FINDINGS_SECTION}")
    if open_questions_section is None:
        problems.append(f"missing_section: {OPEN_QUESTIONS_SECTION}")

    findings = parse_entries(findings_section, is_question=False) if findings_section else []
    questions = parse_entries(open_questions_section, is_question=True) if open_questions_section else []

    if (
        has_unclosed_fence(text)
        or (findings_section is not None and has_unclosed_fence(findings_section))
        or (open_questions_section is not None and has_unclosed_fence(open_questions_section))
    ):
        problems.append("unclosed_code_fence")

    if findings_section is not None:
        # Check for orphan Resolution:/Approved: lines before the first `### ` entry heading (fence-aware).
        before_first_entry: list[str] = []
        orphan_fence: tuple[str, int] | None = None
        for line in findings_section.splitlines():
            orphan_fence, is_fence_delim = advance_fence(orphan_fence, line)
            if is_fence_delim or orphan_fence is not None:
                continue
            if ENTRY_HEADING_RE.match(line):
                break
            before_first_entry.append(line)
        if any(RESOLUTION_LINE_RE.match(line) or APPROVED_LINE_RE.match(line) for line in before_first_entry):
            problems.append("orphan_decision_lines_before_entries")
        for f in findings:
            if f.approved_count == 0:
                problems.append(f"missing_approved: {f.id}")
            elif f.approved_count > 1:
                problems.append(f"duplicate_approved: {f.id}")
            if f.resolution_count > 1:
                problems.append(f"duplicate_resolution: {f.id}")
            if f.target_count > 1:
                problems.append(f"duplicate_target: {f.id}")
            if f.misplaced_target:
                problems.append(f"misplaced_target: {f.id}")
            if f.approved_count >= 1 and "Target" not in f.fields:
                problems.append(f"missing_target: {f.id}")
            elif "Target" in f.fields and target_kind(f) == "other":
                problems.append(f"invalid_target: {f.id}")

    if open_questions_section is not None:
        for q in questions:
            if q.approved_count == 0:
                problems.append(f"missing_approved: {q.id}")
            elif q.approved_count > 1:
                problems.append(f"duplicate_approved: {q.id}")
            if q.resolution_count > 0:
                problems.append(f"unexpected_resolution_in_question: {q.id}")

    return findings, questions, problems


def _question_title(heading: str, q_id: str) -> str:
    rest = heading.strip()
    if rest.startswith(q_id):
        rest = rest[len(q_id) :].strip()
    rest = re.sub(r"^(?:—|--|-|:)\s*", "", rest).strip()
    return rest


VALID_LIVE_DISPOSITIONS = {"REJECT", "NOOP"}


def parse_live_dispositions(pairs: list[str] | None) -> dict[str, str]:
    raw = parse_kv_pairs(pairs)
    normalised: dict[str, str] = {}
    for key, val in raw.items():
        up = val.strip().upper()
        if up not in VALID_LIVE_DISPOSITIONS:
            raise ValueError(f"expected REJECT or NOOP for {key!r}, got: {val!r}")
        normalised[key] = up
    return normalised


def build_extract(
    text: str,
    live_answers: dict[str, str] | None = None,
    live_dispositions: dict[str, str] | None = None,
) -> str:
    """Build deterministic outcome-tiered `.resolutions-v<N>-extract.md` content."""
    live_answers = live_answers or {}
    live_dispositions = {
        k: v.strip().upper() for k, v in (live_dispositions or {}).items()
    }
    for key, val in live_dispositions.items():
        if val not in VALID_LIVE_DISPOSITIONS:
            raise ValueError(f"expected REJECT or NOOP for {key!r}, got: {val!r}")
    preamble, sections = split_sections_with_preamble(text)
    findings = parse_entries(sections.get(FINDINGS_SECTION, ""), is_question=False)
    questions = parse_entries(sections.get(OPEN_QUESTIONS_SECTION, ""), is_question=True)

    out_blocks: list[str] = []
    clean_preamble = strip_html_comments(preamble)
    if clean_preamble:
        out_blocks.append(clean_preamble)

    finding_blocks: list[str] = []
    for e in findings:
        res = (e.resolution or "").strip().upper()
        live_disp = live_dispositions.get(e.id)
        disk_notes = strip_html_comments(e.notes)
        eff_notes = disk_notes if live_disp else live_answers.get(e.id, disk_notes)
        decline_reason = live_answers.get(e.id, "") if live_disp else ""
        kind = target_kind(e)
        suggested_fix = strip_html_comments(e.prose.get("Suggested fix", ""))
        summary = strip_html_comments(e.prose.get("Summary", ""))
        is_noop = live_disp == "NOOP" or kind == "none"
        is_reject = live_disp == "REJECT" or (live_disp is None and res == "REJECT")

        hdr = [f"### {e.heading}"]
        if "Severity" in e.fields:
            hdr.append(f"**Severity:** {e.fields['Severity']}")
        if "Supersedes" in e.fields:
            hdr.append(f"**Supersedes:** {e.fields['Supersedes']}")
        if "Target" in e.fields:
            hdr.append(f"**Target:** {e.fields['Target']}")

        if is_reject or is_noop:
            if is_reject:
                status_label = "REJECT"
            elif live_disp == "NOOP":
                status_label = f"declined-noop ({res or 'NOOP'})"
            else:
                status_label = f"no-op ({res or 'NOOP'})"
            hdr.append(f"**Status:** {status_label}")
            body_parts = ["\n".join(hdr)]
            if summary:
                body_parts.append(f"**Summary:**\n{summary}")
            if suggested_fix:
                body_parts.append(f"**Suggested fix:**\n{suggested_fix}")
            if eff_notes:
                body_parts.append(f"Notes: {eff_notes}")
            if decline_reason:
                body_parts.append(f"**Decline reason:** {decline_reason}")
            finding_blocks.append("\n\n".join(body_parts))
        else:
            # Applied ACCEPT / MODIFY: keep compact heading + metadata + Status + Notes
            hdr.append(f"**Status:** applied ({res})")
            body_parts = ["\n".join(hdr)]
            if eff_notes:
                body_parts.append(f"Notes: {eff_notes}")
            elif suggested_fix:
                body_parts.append(f"**Suggested fix:**\n{suggested_fix}")
            finding_blocks.append("\n\n".join(body_parts))

    out_blocks.append(
        "## Findings for Tech Lead Resolution\n\n"
        + ("\n\n---\n\n".join(finding_blocks) if finding_blocks else "*None.*")
    )

    pointer_lines: list[str] = []
    kept_questions: list[str] = []
    for q in questions:
        eff_ans = live_answers.get(q.id, strip_html_comments(q.answer))
        ptr_m = POINTER_ANSWER_RE.match(eff_ans)
        if ptr_m:
            title = _question_title(q.heading, q.id)
            label = f"{q.id} ({title})" if title else q.id
            pointer_lines.append(f"- {label} → See {ptr_m.group(1)}")
            continue
        q_parts = [f"### {q.heading}"]
        if "Finding ID" in e_fields(q):
            q_parts.append(f"**Finding ID:** {q.fields['Finding ID']}")
        q_prose = strip_html_comments(q.prose.get("Question", ""))
        if q_prose:
            q_parts.append(q_prose)
        q_parts.append(f"Answer: {eff_ans}")
        kept_questions.append("\n\n".join(q_parts))

    oq_parts: list[str] = []
    if pointer_lines:
        oq_parts.append("Closed via finding pointers:\n" + "\n".join(pointer_lines))
    if kept_questions:
        oq_parts.append("\n\n---\n\n".join(kept_questions))
    out_blocks.append("## Open Questions\n\n" + ("\n\n".join(oq_parts) if oq_parts else "*None.*"))

    atl_text = strip_html_comments(sections.get(ATL_SECTION, ""))
    if atl_text:
        out_blocks.append(f"## {ATL_SECTION}\n\n{atl_text}")

    applied_clarifications = {
        k: v for k, v in live_answers.items() if k not in live_dispositions
    }
    if applied_clarifications:
        la_lines = [f"- **{k}:** {v}" for k, v in applied_clarifications.items()]
        out_blocks.append("## Live Clarifications Applied This Round\n\n" + "\n".join(la_lines))

    return "\n\n---\n\n".join(out_blocks) + "\n"


def e_fields(entry: Entry) -> dict[str, str]:
    return entry.fields


def parse_kv_pairs(pairs: list[str] | None) -> dict[str, str]:
    parsed: dict[str, str] = {}
    for item in pairs or []:
        if "=" not in item:
            raise ValueError(f"expected ID=VALUE, got: {item!r}")
        key, val = item.split("=", 1)
        key = key.strip()
        if not key:
            raise ValueError(f"empty ID in: {item!r}")
        parsed[key] = val.strip()
    return parsed


def check_file(path: Path) -> dict:
    try:
        text = path.read_text()
    except (OSError, UnicodeDecodeError) as exc:
        findings, questions, problems = [], [], [f"unreadable: {exc.__class__.__name__}"]
    else:
        findings, questions, problems = load_structure(text)
    checks = run_checks(findings, questions, problems)
    return {
        "path": str(path),
        "counts": {"findings": len(findings), "open_questions": len(questions)},
        "result": derive_result(checks),
        "checks": checks,
    }


def format_failed_item(item) -> str:
    if isinstance(item, dict):
        extra = {k: v for k, v in item.items() if k != "id"}
        extra_str = ", ".join(f"{k}={v!r}" for k, v in extra.items())
        return f"{item['id']} ({extra_str})" if extra_str else str(item["id"])
    return str(item)


def print_report(report: dict) -> None:
    print(f"Checked: {report['path']}")
    print(f"Findings: {report['counts']['findings']}   Open Questions: {report['counts']['open_questions']}")
    print(f"Result: {report['result'].upper()}")
    for name, check in report["checks"].items():
        if check["ok"]:
            continue
        kind = "blocking" if check["blocking"] else "advisory"
        ids = ", ".join(format_failed_item(i) for i in check["failed"])
        print(f"  [{kind}] {name}: {ids}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("path", type=Path, help="Path to resolutions-vN.md")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON output")
    parser.add_argument(
        "--extract",
        type=Path,
        default=None,
        help="Write outcome-tiered .resolutions-vN-extract.md when result is pass or needs_review",
    )
    parser.add_argument(
        "--live-answer",
        action="append",
        default=None,
        help="Live clarification ID=TEXT (repeatable; overrides on-disk Notes/Answer in --extract)",
    )
    parser.add_argument(
        "--live-disposition",
        action="append",
        default=None,
        help="Live Phase 0 disposition override ID=REJECT|NOOP (repeatable; updates Status in --extract)",
    )
    args = parser.parse_args()

    if not args.path.is_file():
        print(f"error: file not found: {args.path}", file=sys.stderr)
        return 3

    try:
        live_answers = parse_kv_pairs(args.live_answer)
        live_dispositions = parse_live_dispositions(args.live_disposition)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 3

    report = check_file(args.path)

    if args.extract is not None and report["result"] in ("pass", "needs_review"):
        extract_text = build_extract(
            args.path.read_text(),
            live_answers=live_answers,
            live_dispositions=live_dispositions,
        )
        args.extract.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(
            dir=str(args.extract.parent), prefix=f".{args.extract.name}.", suffix=".tmp"
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as tmp_file:
                tmp_file.write(extract_text)
            os.replace(tmp_name, args.extract)
        except BaseException:
            Path(tmp_name).unlink(missing_ok=True)
            raise

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print_report(report)

    return {"pass": 0, "needs_review": 2, "fail": 1}[report["result"]]


if __name__ == "__main__":
    raise SystemExit(main())
