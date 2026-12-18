#!/usr/bin/env python3
"""Deterministic context-budget estimator for consensus-review-protocol rounds.

Implements SKILL.md's Setup §Context budget rule by computing the input word
count of one recipient in each phase, not the sum across parallel sub-agents.
That distinction is intentional: Phase 2 and Phase 3 each send one sub-agent all
sibling-model outputs from earlier phases, so those review files are all counted;
the plan itself is still counted once, because each sub-agent receives only one
copy of it.

Phase inputs are derived from the Sub-Agent Feed Rule and Phase 4 orchestration
on the active reviewed plan (`<plan-name>-v<M>.md` after Phase 0, or input path
on a first run):

  - Phase 1: reviewed plan, `.resolutions-v<M-1>-extract.md` + `.diff-v<M-1>-to-v<M>.patch`
    (when present, unless `--omit-diff` is active), `review-general.md`, `review-mode-blue.md`.
  - Phase 2: Phase 1 base plus all `*-blue-v<M>.md` files, `review-red-purple-shared.md`,
    and `review-mode-red.md`.
  - Phase 3: Phase 2 review files plus all `*-red-v<M>.md` files, `review-red-purple-shared.md`,
    and `review-mode-purple.md`.
  - Phase 4: reviewed plan, full `resolutions-v<M-1>.md` (when `M > 1` on a re-run),
    all blue/red/purple files, `review-general.md`, `phase-4-orchestration.md`,
    `phase-4c-output-formats.md`, `completion-report-template.md`, and the 5-entry
    `review-history.md` window (`mechanical-fallbacks.md` is verified on disk via
    `ON_DEMAND_REFERENCES` without inflating normal Phase 4 word counts).

Phase 4's review-history estimate defaults to the five newest `### ` entries
of `<workdir>/review-history.md` (entries are newest-first, immediately after the
header), matching SKILL.md's Phase 4 default. Override
with `--review-history-entries`; if the file has no `### ` headings, the full file
is counted so the estimate fails conservative rather than silently guessing.

Output format (--json):
  {
    "plan": "...",
    "workdir": "...",
    "version": N,
    "plan_words": N,
    "review_history_entries": N,
    "phases": {
      "1": {"words": N, "inputs": ["<filename>", ...]},
      "2": {"words": N, "inputs": [...]},
      "3": {"words": N, "inputs": [...]},
      "4": {"words": N, "inputs": [...]}
    },
    "heaviest_phase": "3",
    "result": "pass" | "needs_review" | "fail",
    "checks": {
      "<check_name>": {"blocking": bool, "ok": bool, "failed": [...]}
    }
  }

`result` is derived from `checks`, not stored independently:
  - "fail"         - any blocking check has ok == false.
  - "needs_review" - no blocking failures, but a non-blocking check has ok == false.
  - "pass"         - every check ok == true.

Exit status mirrors `result`: pass -> 0, fail -> 1, needs_review -> 2.
File-not-found or other usage errors -> 3.

Usage:
    python3 context_budget.py <plan-vN.md> <workdir>
    python3 context_budget.py --json <plan> <workdir>
    python3 context_budget.py --review-history-entries 10 <plan> <workdir>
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

HISTORY_HEADING_RE = re.compile(r"^###\s")
PHASE_CEILING_WORDS = 80_000
PLAN_ADVISORY_WORDS = 10_000

PHASE_REFERENCES = {
    "1": ("review-general.md", "review-mode-blue.md"),
    "2": ("review-general.md", "review-red-purple-shared.md", "review-mode-red.md"),
    "3": ("review-general.md", "review-red-purple-shared.md", "review-mode-purple.md"),
    "4": (
        "review-general.md",
        "phase-4-orchestration.md",
        "phase-4c-output-formats.md",
        "completion-report-template.md",
    ),
}
ON_DEMAND_REFERENCES = ("mechanical-fallbacks.md",)


class UsageParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        self.print_usage(sys.stderr)
        self.exit(3, f"{self.prog}: error: {message}\n")


def word_count(text: str) -> int:
    return len(text.split())


def file_word_count(path: Path) -> int:
    return word_count(path.read_text())


def plan_version(plan_path: Path) -> int:
    return check_rerun_guard.extract_stem_version(plan_path)[1]


def new_check(blocking: bool) -> dict:
    return {"blocking": blocking, "ok": True, "failed": []}


def derive_result(checks: dict) -> str:
    if any(c["blocking"] and not c["ok"] for c in checks.values()):
        return "fail"
    if any(not c["blocking"] and not c["ok"] for c in checks.values()):
        return "needs_review"
    return "pass"


def is_discoverable_input(path: Path) -> bool:
    return path.is_file() and not path.name.startswith(".") and not path.name.endswith(".partial")


def matching_review_files(workdir: Path, version: int, phase: str) -> list[Path]:
    return sorted(
        (
            path
            for path in workdir.glob(f"*-{phase}-v{version}.md")
            if is_discoverable_input(path)
        ),
        key=lambda p: p.name,
    )


def subagent_aux_inputs(workdir: Path, version: int, omit_diff: bool = False) -> list[Path]:
    """Return auxiliary Phase 0 paths for Phases 1-3 (`M = version > 1`).

    Under Unified `vM`, Phases 1-3 receive `.resolutions-v<M-1>-extract.md` and
    `.diff-v<M-1>-to-v<M>.patch` (unless `omit_diff=True` at the 80,000-word ceiling).
    Never falls back to same-version `resolutions-v<M>.md` (which is Phase 4's output).
    """
    aux: list[Path] = []
    if version > 1:
        prev_extract = workdir / f".resolutions-v{version - 1}-extract.md"
        prev_diff = workdir / f".diff-v{version - 1}-to-v{version}.patch"
        if prev_extract.is_file():
            aux.append(prev_extract)
        if not omit_diff and prev_diff.is_file():
            aux.append(prev_diff)
    return aux


def orchestrator_resolution_input(workdir: Path, version: int) -> Path | None:
    """Return full `resolutions-v<M-1>.md` for Phase 4 on re-runs (never same-version output)."""
    if version > 1:
        prev_res = workdir / f"resolutions-v{version - 1}.md"
        if prev_res.is_file():
            return prev_res
    return None


def reference_inputs(reference_dir: Path, phase: str) -> list[Path]:
    return [reference_dir / name for name in PHASE_REFERENCES[phase]]


def recent_review_history(text: str, entries: int) -> tuple[str, int]:
    if entries <= 0:
        return "", 0

    sections: list[list[str]] = []
    for line in text.splitlines():
        if HISTORY_HEADING_RE.match(line):
            sections.append([line])
        elif sections:
            sections[-1].append(line)

    if not sections:
        return text, 1 if text.strip() else 0

    selected = sections[:entries]
    return "\n".join("\n".join(section) for section in selected), len(selected)


def named_words(paths: list[Path]) -> list[dict]:
    return [{"name": path.name, "words": file_word_count(path)} for path in paths if path.is_file()]


def phase_report(inputs: list[dict]) -> dict:
    return {
        "words": sum(item["words"] for item in inputs),
        "inputs": [item["name"] for item in inputs],
    }


def collect_phase_inputs(
    plan_path: Path,
    workdir: Path,
    version: int,
    reference_dir: Path,
    review_history_entries: int,
    omit_diff: bool = False,
) -> tuple[dict, int]:
    subagent_aux = subagent_aux_inputs(workdir, version, omit_diff=omit_diff)
    subagent_base = [plan_path] + subagent_aux
    orch_res = orchestrator_resolution_input(workdir, version)
    orch_base = [plan_path] + ([orch_res] if orch_res is not None else [])

    blue = matching_review_files(workdir, version, "blue")
    red = matching_review_files(workdir, version, "red")
    purple = matching_review_files(workdir, version, "purple")

    phase_paths = {
        "1": subagent_base + reference_inputs(reference_dir, "1"),
        "2": subagent_base + blue + reference_inputs(reference_dir, "2"),
        "3": subagent_base + blue + red + reference_inputs(reference_dir, "3"),
        "4": orch_base + blue + red + purple + reference_inputs(reference_dir, "4"),
    }

    inputs = {phase: named_words(paths) for phase, paths in phase_paths.items()}
    counted_history_entries = 0
    history_path = workdir / "review-history.md"
    if history_path.is_file():
        history_text, counted_history_entries = recent_review_history(
            history_path.read_text(), review_history_entries
        )
        inputs["4"].append({"name": history_path.name, "words": word_count(history_text)})

    return {phase: phase_report(items) for phase, items in inputs.items()}, counted_history_entries


def missing_references(reference_dir: Path) -> list[str]:
    names = sorted(
        {name for names in PHASE_REFERENCES.values() for name in names} | set(ON_DEMAND_REFERENCES)
    )
    return [name for name in names if not (reference_dir / name).is_file()]


def run_checks(
    plan_words: int,
    phases: dict,
    missing_refs: list[str] | None = None,
) -> dict:
    checks = {
        "reference_files_present": new_check(True),
        "phase_ceiling_80k": new_check(True),
        "plan_size_advisory_10k": new_check(False),
    }

    checks["reference_files_present"]["failed"] = list(missing_refs or [])
    checks["phase_ceiling_80k"]["failed"] = [
        phase for phase, data in phases.items() if data["words"] > PHASE_CEILING_WORDS
    ]
    checks["plan_size_advisory_10k"]["failed"] = ["plan"] if plan_words > PLAN_ADVISORY_WORDS else []

    for check in checks.values():
        check["ok"] = len(check["failed"]) == 0

    return checks


def check_budget(
    plan_path: Path,
    workdir: Path,
    reference_dir: Path | None = None,
    review_history_entries: int = 5,
    omit_diff: bool = False,
) -> dict:
    reference_dir = reference_dir or default_reference_dir()
    version = plan_version(plan_path)
    plan_words = file_word_count(plan_path)
    phases, counted_history_entries = collect_phase_inputs(
        plan_path, workdir, version, reference_dir, review_history_entries, omit_diff=omit_diff
    )
    checks = run_checks(plan_words, phases, missing_references(reference_dir))
    heaviest_phase = max(phases, key=lambda phase: phases[phase]["words"])

    return {
        "plan": str(plan_path),
        "workdir": str(workdir),
        "version": version,
        "plan_words": plan_words,
        "review_history_entries": counted_history_entries,
        "phases": phases,
        "heaviest_phase": heaviest_phase,
        "result": derive_result(checks),
        "checks": checks,
    }


def default_reference_dir() -> Path:
    return Path(__file__).resolve().parent.parent / "references"


def print_report(report: dict) -> None:
    print(f"Plan: {report['plan']} ({report['plan_words']} words)")
    print(f"Workdir: {report['workdir']}   Version: {report['version']}")
    print(
        f"Heaviest phase: {report['heaviest_phase']} "
        f"({report['phases'][report['heaviest_phase']]['words']} words)"
    )
    print(f"Result: {report['result'].upper()}")
    for phase, data in report["phases"].items():
        print(f"  Phase {phase}: {data['words']} words ({', '.join(data['inputs'])})")
    for name, check in report["checks"].items():
        if check["ok"]:
            continue
        kind = "blocking" if check["blocking"] else "advisory"
        print(f"  [{kind}] {name}: {', '.join(str(i) for i in check['failed'])}")
    if not report["checks"]["plan_size_advisory_10k"]["ok"]:
        print(
            f"📏 Plan is approximately {report['plan_words']} words, above the "
            "~10,000-word guidance in §Context budget; consider splitting into "
            "standalone plan files with their own review cycles."
        )


def main() -> int:
    parser = UsageParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("plan", type=Path, help="Path to the plan file being reviewed")
    parser.add_argument("workdir", type=Path, help="Consensus review workdir for this plan")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON output")
    parser.add_argument(
        "--review-history-entries",
        type=int,
        default=5,
        help="Number of most recent review-history entries to count for Phase 4 (default: 5)",
    )
    parser.add_argument(
        "--references",
        type=Path,
        default=None,
        help="Override the references directory (defaults to ../references)",
    )
    parser.add_argument(
        "--omit-diff",
        action="store_true",
        help="Exclude .diff-v<N>-to-v<M>.patch from Phases 1-3 when re-estimating at the 80k ceiling",
    )
    args = parser.parse_args()

    if not args.plan.is_file():
        print(f"error: file not found: {args.plan}", file=sys.stderr)
        return 3
    if not args.workdir.is_dir():
        print(f"error: directory not found: {args.workdir}", file=sys.stderr)
        return 3
    reference_dir = args.references or default_reference_dir()
    if not reference_dir.is_dir():
        print(f"error: references directory not found: {reference_dir}", file=sys.stderr)
        return 3
    if args.review_history_entries < 0:
        print("error: --review-history-entries must be >= 0", file=sys.stderr)
        return 3

    report = check_budget(
        args.plan,
        args.workdir,
        reference_dir,
        args.review_history_entries,
        omit_diff=args.omit_diff,
    )

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print_report(report)

    return {"pass": 0, "needs_review": 2, "fail": 1}[report["result"]]


if __name__ == "__main__":
    raise SystemExit(main())
