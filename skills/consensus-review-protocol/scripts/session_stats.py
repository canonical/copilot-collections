#!/usr/bin/env python3
"""Generate deterministic final-round session statistics for consensus review.

Implements the Session statistics block from
`references/phase-4c-output-formats.md` §Final Round Rules.

The statistics are derived from the workdir file listing, whitespace-split word
counts, and anchored `Resolution:` line counts. The spec says not to reopen files
for content reads; that forbids semantic review of consolidated/resolutions/review
artifacts. Word counting and anchored decision counting are explicitly sanctioned,
so this script implements those operations directly in Python rather than shelling
out to `wc` or `grep`.

Dot-prefixed files are excluded as temporary scaffolding, and files ending
`.partial` are excluded as recovery artifacts. `review-history.md` is a normal
artifact and counts. Word counts use the skill's convention elsewhere:
`text.split()` whitespace tokens.

A plan path whose name ends `-v<N>.md` contributes N to the plan version span, so
the span covers the final plan even when no consolidated/resolutions file carries it.

Nothing passes vacuously: unreadable workdir files, a final plan path that does not
exist, and `Resolution:` decision lines in a resolutions file that are recognisably
decisions but not in the anchored form the counter reads (bolded, indented, or
lower-case) are listed under `problems`; `result` is then "fail" and the exit status
is 1. A well-formed empty workdir stays "pass"; a non-existent workdir still exits 3.

This script does NOT compute findings by severity, BLOCKER trend, or convergence
history; those require semantic content reads and stay with the orchestrator.

Output format (--json):
  {
    "workdir": "...",
    "counts": {
      "rounds": N,
      "artifacts_generated": {"total_files": N, "review_files": M},
      "total_workdir_words": N,
      "model_slugs": {
        "distinct_count": N,
        "slugs": [...],
        "caveat": "Alias-style names such as ..."
      },
      "plan_version_span": {"first": N, "final": M} | null,
      "tech_lead_decisions": {"ACCEPT": N, "MODIFY": M, "REJECT": K}
    },
    "result": "pass" | "fail",
    "problems": ["..."],
    "final_plan": {"path": "...", "found": true, "words": N, "lines": M}
                  | {"path": "...", "found": false}
                  | null
  }

Usage:
    python3 session_stats.py <workdir>
    python3 session_stats.py <workdir> <final-plan-path>
    python3 session_stats.py <workdir> --plan <final-plan-path> --json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import check_rerun_guard  # noqa: E402
import check_resolutions  # noqa: E402

REVIEW_FILE_RE = re.compile(r"^(.+)-(blue|red|purple)-v(\d+)\.md$")
# DEPRECATED (pre-v79 legacy consolidated-v*.md): safe to delete once older plan workdirs are retired
CONSOLIDATED_RE = re.compile(r"^consolidated-v(\d+)\.md$")
RESOLUTIONS_RE = re.compile(r"^resolutions-v(\d+)\.md$")
DECISION_RE = re.compile(r"^Resolution:\s*(ACCEPT|MODIFY|REJECT)\s*$", re.IGNORECASE)
LOOSE_DECISION_RE = re.compile(
    r"^[\s*_`-]*Resolution[\s*_`]*:[\s*_`]*(accept|modify|reject)[\s*_`]*$", re.IGNORECASE
)
APPROVED_MARKER_RE = re.compile(r"^Approved:", re.MULTILINE)

MODEL_SLUG_CAVEAT = (
    "Alias-style names such as `claude-opus-latest` inflate this distinct-slug "
    "count above the number of distinct real models."
)


def is_counted_file(path: Path) -> bool:
    """Return whether a direct workdir file participates in session stats."""
    return path.is_file() and not path.name.startswith(".") and not path.name.endswith(".partial")


def list_counted_files(workdir: Path, excluded_report_version: int | None = None) -> list[Path]:
    excluded_name = (
        f"completion-report-v{excluded_report_version}.md"
        if excluded_report_version is not None
        else None
    )
    return sorted(
        (p for p in workdir.iterdir() if is_counted_file(p) and p.name != excluded_name),
        key=lambda p: p.name,
    )


def count_words(text: str) -> int:
    return len(text.split())


def count_lines(text: str) -> int:
    return len(text.splitlines())


def file_word_count(path: Path) -> int:
    return count_words(path.read_text())


def total_word_count(paths: list[Path]) -> int:
    return sum(file_word_count(path) for path in paths)


def review_files(paths: list[Path]) -> list[Path]:
    return [path for path in paths if REVIEW_FILE_RE.match(path.name)]


def model_slugs(paths: list[Path]) -> list[str]:
    slugs = set()
    for path in review_files(paths):
        match = REVIEW_FILE_RE.match(path.name)
        if match:
            slugs.add(match.group(1))
    return sorted(slugs)


def version_numbers(paths: list[Path]) -> list[int]:
    versions: list[int] = []
    for path in paths:
        # DEPRECATED (pre-v79 legacy consolidated-v*.md): safe to delete once older plan workdirs are retired
        for regex in (RESOLUTIONS_RE, CONSOLIDATED_RE):
            match = regex.match(path.name)
            if match:
                versions.append(int(match.group(1)))
                break
    return versions


def plan_version(plan_path: Path | None) -> int | None:
    if plan_path is None:
        return None
    if check_rerun_guard.VERSION_SUFFIX_RE.match(plan_path.stem):
        return check_rerun_guard.extract_stem_version(plan_path)[1]
    return None


def plan_version_span(paths: list[Path], plan_path: Path | None = None) -> dict | None:
    versions = version_numbers(paths)
    supplied = plan_version(plan_path)
    if supplied is not None:
        versions.append(supplied)
    if not versions:
        return None
    return {"first": min(versions), "final": max(versions)}


def count_rounds(workdir: Path, excluded_version: int | None = None) -> tuple[int, list[str]]:
    """Round in progress: the highest report's round + 1, read by check_rerun_guard."""
    return check_rerun_guard.count_round(workdir, excluded_version)


def is_approval_format(text: str) -> bool:
    """Return True when `text` uses the `Approved:` (`Rule 0`) format.

    Detects either `^Approved:` lines in entries OR `Approved:` / `Rule 0` in the
    `## Instructions` section so a new-format file whose `Approved:` lines were
    accidentally deleted is still recognized as new-format rather than miscounted
    as legacy.
    """
    if APPROVED_MARKER_RE.search(text):
        return True
    sections = check_resolutions.split_sections(text)
    instructions = sections.get("Instructions", "")
    return "Approved:" in instructions or "Rule 0" in instructions


def legacy_decision_lines(text: str) -> list[str]:
    """Return candidate decision lines from a pre-cutover legacy file, excluding
    `## Instructions`, `## Additional Tech Lead Input`, `Notes:`, `Answer:`, and
    Markdown blockquotes (`> `)."""
    sections = check_resolutions.split_sections(text)
    if not sections:
        return [line for line in text.splitlines() if not line.lstrip().startswith(">")]

    findings_text = sections.get(check_resolutions.FINDINGS_SECTION, "")
    kept: list[str] = []
    in_notes_or_answer = False
    for line in findings_text.splitlines():
        if line.startswith("### ") or line.strip() == "---":
            in_notes_or_answer = False
            continue
        if line.lstrip().startswith(">"):
            continue
        m = check_resolutions.DECISION_STARTER_RE.match(line)
        if m:
            fname = m.group(1)
            if fname in ("Notes", "Answer"):
                in_notes_or_answer = True
                continue
            in_notes_or_answer = False
            kept.append(line)
            continue
        fm = check_resolutions.FIELD_RE.match(line)
        if fm:
            in_notes_or_answer = False
            if fm.group(1).strip().lower() == "resolution":
                kept.append(line)
            continue
        if not in_notes_or_answer:
            kept.append(line)
    return kept


def count_decisions(paths: list[Path]) -> dict:
    counts = {"ACCEPT": 0, "MODIFY": 0, "REJECT": 0}
    for path in paths:
        if not RESOLUTIONS_RE.match(path.name):
            continue
        text = path.read_text()
        if is_approval_format(text):
            findings, _questions, _problems = check_resolutions.load_structure(text)
            for entry in findings:
                if (entry.approved or "").strip().lower() != "yes":
                    continue
                raw = (entry.resolution or "").strip().upper()
                if raw in counts:
                    counts[raw] += 1
        else:
            for line in legacy_decision_lines(text):
                match = DECISION_RE.match(line)
                if match:
                    counts[match.group(1).upper()] += 1
    return counts


def collect_problems(paths: list[Path], plan_path: Path | None) -> list[str]:
    problems: list[str] = []
    for path in paths:
        try:
            text = path.read_text()
        except (OSError, UnicodeDecodeError):
            problems.append(f"unreadable: {path.name}")
            continue
        if RESOLUTIONS_RE.match(path.name):
            if is_approval_format(text):
                findings, _questions, struct_problems = check_resolutions.load_structure(text)
                decision_struct_problems = [
                    p
                    for p in struct_problems
                    if not p.startswith(("missing_target:", "invalid_target:", "duplicate_target:", "misplaced_target:"))
                ]
                bad_approved = any(
                    (e.approved or "").strip().lower() == "yes"
                    and ((e.resolution or "").strip().upper() not in check_resolutions.VALID_RESOLUTIONS)
                    for e in findings
                )
                if decision_struct_problems or bad_approved:
                    problems.append(f"unparsed_decision_lines: {path.name}")
            else:
                if any(
                    LOOSE_DECISION_RE.match(line) and not DECISION_RE.match(line)
                    for line in legacy_decision_lines(text)
                ):
                    problems.append(f"unparsed_decision_lines: {path.name}")
    if plan_path is not None and not plan_path.is_file():
        problems.append(f"final_plan_not_found: {plan_path}")
    return problems


def final_plan_stats(plan_path: Path | None) -> dict | None:
    if plan_path is None:
        return None
    if not plan_path.is_file():
        return {"path": str(plan_path), "found": False}

    text = plan_path.read_text()
    return {
        "path": str(plan_path),
        "found": True,
        "words": count_words(text),
        "lines": count_lines(text),
    }


def collect_stats(workdir: Path, plan_path: Path | None = None) -> dict:
    excluded_ver = plan_version(plan_path)
    paths = list_counted_files(workdir, excluded_ver)
    problems = collect_problems(paths, plan_path)
    round_num, round_problems = count_rounds(workdir, excluded_ver)
    problems.extend(f"round_counter: {msg}" for msg in round_problems)
    readable = [p for p in paths if not any(x == f"unreadable: {p.name}" for x in problems)]
    reviews = review_files(paths)
    slugs = model_slugs(paths)
    return {
        "workdir": str(workdir),
        "counts": {
            "rounds": round_num,
            "artifacts_generated": {
                "total_files": len(paths),
                "review_files": len(reviews),
            },
            "total_workdir_words": total_word_count(readable),
            "model_slugs": {
                "distinct_count": len(slugs),
                "slugs": slugs,
                "caveat": MODEL_SLUG_CAVEAT,
            },
            "plan_version_span": plan_version_span(paths, plan_path),
            "tech_lead_decisions": count_decisions(readable),
        },
        "result": "fail" if problems else "pass",
        "problems": problems,
        "final_plan": final_plan_stats(plan_path),
    }


def format_span(span: dict | None) -> str:
    if span is None:
        return "none"
    return f"v{span['first']} to v{span['final']}"


def print_report(report: dict) -> None:
    counts = report["counts"]
    artifacts = counts["artifacts_generated"]
    slugs = counts["model_slugs"]
    decisions = counts["tech_lead_decisions"]

    print(f"Workdir: {report['workdir']}")
    print(f"Rounds: {counts['rounds']}")
    print(
        f"Artifacts generated: {artifacts['total_files']} files, "
        f"{artifacts['review_files']} review files"
    )
    print(f"Total workdir size: {counts['total_workdir_words']} words")
    print(f"Model slugs used: {slugs['distinct_count']} distinct")
    print(f"Model-slug caveat: {slugs['caveat']}")
    print(f"Plan version span: {format_span(counts['plan_version_span'])}")

    plan = report["final_plan"]
    if plan and plan.get("found"):
        print(f"Final plan size: {plan['words']} words, {plan['lines']} lines")
    elif plan:
        print(f"Final plan size: unavailable (plan not found: {plan['path']})")

    print(
        "Tech-lead decisions: "
        f"ACCEPT {decisions['ACCEPT']}, MODIFY {decisions['MODIFY']}, REJECT {decisions['REJECT']}"
    )
    print(f"Result: {report['result'].upper()}")
    for problem in report["problems"]:
        print(f"  problem: {problem}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("workdir", type=Path, help="Consensus review workdir")
    parser.add_argument("plan_arg", nargs="?", type=Path, help="Optional final plan path")
    parser.add_argument("--plan", type=Path, default=None, help="Optional final plan path")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON output")
    args = parser.parse_args()

    if not args.workdir.is_dir():
        print(f"error: workdir not found: {args.workdir}", file=sys.stderr)
        return 3
    if args.plan_arg and args.plan:
        print("error: final plan path supplied twice", file=sys.stderr)
        return 3

    report = collect_stats(args.workdir, args.plan or args.plan_arg)

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print_report(report)

    return 0 if report["result"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
