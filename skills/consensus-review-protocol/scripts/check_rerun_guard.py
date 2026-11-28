#!/usr/bin/env python3
"""Deterministic Setup helper for consensus-review-protocol state & re-run guards.

Computes the mechanical Setup facts for a plan path under Unified `vM` versioning:

  - plan stem (`<plan-name>`) and input version `<N>`;
  - workflow state (`fresh_first_run`, `clean_rerun_start`, `post_final_reopen`,
    or `crash_recovery`) and active reviewed version `<M>` (`reviewed_version`);
  - default or overridden workdir;
  - current round number: the round on the first title-matching line of the
    highest-versioned completion-report-v*.md (excluding completion-report-v<M>.md),
    + 1; fails on a legacy workdir (consolidated files with no report), on any
    orphan consolidated-v<K>.md (`highest_report_v < K < M`) lacking a matching
    completion-report-v<K>.md, or when the highest report has no matching title line;
  - model slugs, including deterministic collision suffixes (only when `--model`
    is given);
  - already-present outputs triggering recovery;
  - versioned siblings of an unversioned input plan (exempting unversioned `plan.md`
    when workdir provenance already establishes it as `v1`).

Output format (--json):
  {
    "plan": "...",
    "derived": {
      "stem": "...",
      "version": N,
      "reviewed_version": M,
      "state": "fresh_first_run" | "clean_rerun_start" | "post_final_reopen" | "crash_recovery",
      "phase_0_checkpoint": bool,
      "workdir": "...",
      "round": R,
      "model_slugs": {"<model name>": "<slug>"}
    },
    "result": "pass" | "needs_review" | "fail",
    "rerun_hint": "...",
    "checks": {
      "<check_name>": {"blocking": bool, "ok": bool, "failed": [...]}
    }
  }

Exit status mirrors `result`: pass -> 0, fail -> 1, needs_review -> 2.
File-not-found or other usage errors -> 3.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

DEFAULT_WORKDIR_ROOT = Path(".github") / "consensus-review-protocol"

VERSION_SUFFIX_RE = re.compile(r"^(?P<stem>.+)-v(?P<version>\d+)$")
CONSOLIDATED_RE = re.compile(r"^consolidated-v(?P<version>\d+)\.md$")
REPORT_RE = re.compile(r"^completion-report-v(?P<version>\d+)\.md$")
REPORT_TITLE_RE = re.compile(r"Round\s+(?P<round>\d+)\s+Complete")
PLAN_HEADER_RE = re.compile(r"^\*\*Plan:\*\*\s*(.+)$")
PHASE_RE_TEMPLATE = r"^.+-{phase}-v{version}\.md$"

EXIT_CODES = {"pass": 0, "fail": 1, "needs_review": 2}


def extract_stem_version(plan_path: Path) -> tuple[str, int]:
    """Return (`<plan-name>`, `<N>`) from a plan filename."""
    stem = plan_path.stem
    match = VERSION_SUFFIX_RE.match(stem)
    if not match:
        return stem, 1
    return match.group("stem"), int(match.group("version"))


def default_workdir(stem: str) -> Path:
    return DEFAULT_WORKDIR_ROOT / stem


def visible_non_partial(path: Path) -> bool:
    return not path.name.startswith(".") and not path.name.endswith(".partial")


def existing_file(path: Path) -> bool:
    return path.is_file() and visible_non_partial(path)


def count_round(workdir: Path, excluded_version: int | None = None) -> tuple[int, list[str]]:
    """Return (round, problems): the highest report's title-line round + 1.

    Excludes `completion-report-v<excluded_version>.md` (`M`, the active target
    reviewed version). Any `consolidated-v<K>.md` with `highest_report_v < K < M`
    (where `highest_report_v = 0` when no reports exist, except legacy no-report
    workdirs which emit the approximate suggestion) without a matching
    `completion-report-v<K>.md`, or a report with no matching title line, fails
    naming the file.
    """
    if not workdir.is_dir():
        return 1, []
    reports: dict[int, Path] = {}
    consolidated_versions: list[int] = []
    for path in workdir.iterdir():
        if not (path.is_file() and visible_non_partial(path)):
            continue
        report = REPORT_RE.match(path.name)
        if report:
            v = int(report.group("version"))
            if v != excluded_version:
                reports[v] = path
            continue
        match = CONSOLIDATED_RE.match(path.name)
        if match:
            v = int(match.group("version"))
            if v != excluded_version:
                consolidated_versions.append(v)

    if not reports:
        prior_consolidated = [
            k for k in consolidated_versions if excluded_version is None or k < excluded_version
        ]
        if prior_consolidated:
            consolidated = len(prior_consolidated)
            return consolidated + 1, [
                f"legacy workdir: {consolidated} consolidated file(s) but no completion report; "
                f"suggested round {consolidated + 1} (approximate) - tech lead directs the number"
            ]
        return 1, []

    highest_report_version = max(reports)
    path = reports[highest_report_version]
    orphans = sorted(
        k
        for k in consolidated_versions
        if excluded_version is not None
        and highest_report_version < k < excluded_version
        and k not in reports
    )
    if orphans:
        return 1, [
            f"consolidated-v{k}.md: consolidated file above highest completion report "
            f"({path.name}) without a completion report"
            for k in orphans
        ]
    try:
        lines = path.read_text().splitlines()
    except (OSError, UnicodeDecodeError):
        return 1, [f"{path.name}: unreadable completion report"]
    if not lines:
        return 1, [f"{path.name}: empty completion report"]
    match = next((m for line in lines if (m := REPORT_TITLE_RE.search(line))), None)
    if not match:
        return 1, [f"{path.name}: no line matches 'Round <round> Complete'"]
    return int(match.group("round")) + 1, []


def slug_base(model: str) -> str:
    slug = re.sub(r"[./ ]", "-", model.lower())
    slug = re.sub(r"-+", "-", slug)
    return slug.rstrip("-")


def derive_model_slugs(models: list[str] | tuple[str, ...]) -> dict[str, str]:
    slugs: dict[str, str] = {}
    seen: dict[str, int] = {}
    for model in models:
        base = slug_base(model)
        seen[base] = seen.get(base, 0) + 1
        slugs[model] = base if seen[base] == 1 else f"{base}-{seen[base]}"
    return slugs


def new_check(blocking: bool) -> dict:
    return {"blocking": blocking, "ok": True, "failed": []}


def phase_review_artifacts(workdir: Path, version: int) -> list[str]:
    if not workdir.is_dir():
        return []
    found: list[str] = []
    for phase in ("blue", "red", "purple"):
        phase_re = re.compile(PHASE_RE_TEMPLATE.format(phase=phase, version=version))
        found.extend(
            str(path)
            for path in sorted(workdir.iterdir())
            if path.is_file() and visible_non_partial(path) and phase_re.match(path.name)
        )
    return found


def version_workdir_artifacts(workdir: Path, version: int) -> list[str]:
    candidates = (
        workdir / f"consolidated-v{version}.md",
        workdir / f"resolutions-v{version}.md",
        workdir / f"completion-report-v{version}.md",
    )
    found = [str(p) for p in candidates if existing_file(p)]
    found.extend(phase_review_artifacts(workdir, version))
    return found


def read_phase_0_state(workdir: Path, version: int) -> dict | None:
    """Return parsed `.phase-0-state-v<version>.json` if present, or `{"status": "corrupt"}` on JSON error."""
    if version < 1 or not workdir.is_dir():
        return None
    state_path = workdir / f".phase-0-state-v{version}.json"
    if not state_path.is_file():
        return None
    try:
        data = json.loads(state_path.read_text())
        return data if isinstance(data, dict) else {"status": "corrupt"}
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return {"status": "corrupt"}


def has_phase_0_checkpoint(
    workdir: Path, reviewed_version: int, target_plan: Path | None = None
) -> bool:
    """Return True when Phase 0 recorded a completed checkpoint for `reviewed_version`.

    Requires explicit `"status": "completed"`, `<plan-name>-v<M>.md` on disk (when
    `target_plan` is supplied), `.resolutions-v<M-1>-extract.md` when `state` is
    `"clean_rerun_start"` or (`"post_final_reopen"` with `"source_resolutions"` set),
    and `.diff-v<M-1>-to-v<M>.patch` when `state` is `"clean_rerun_start"` or
    `"post_final_reopen"` and `diff_mode != "omitted"`.
    """
    if reviewed_version <= 1 or not workdir.is_dir():
        return False
    if target_plan is not None and not existing_file(target_plan):
        return False
    state_data = read_phase_0_state(workdir, reviewed_version)
    if state_data is None:
        return False
    if state_data.get("status") != "completed":
        return False
    state_name = state_data.get("state")
    if state_name not in ("clean_rerun_start", "post_final_reopen", "final_round"):
        return False
    needs_extract = state_name == "clean_rerun_start" or (
        state_name == "post_final_reopen" and bool(state_data.get("source_resolutions"))
    )
    if needs_extract and not (
        workdir / f".resolutions-v{reviewed_version - 1}-extract.md"
    ).is_file():
        return False
    if state_name in ("clean_rerun_start", "post_final_reopen") and state_data.get("diff_mode") != "omitted":
        if not (workdir / f".diff-v{reviewed_version - 1}-to-v{reviewed_version}.patch").is_file():
            return False
    return True


def _is_final_only_report(workdir: Path, version: int) -> bool:
    return (
        version >= 1
        and existing_file(workdir / f"completion-report-v{version}.md")
        and not existing_file(workdir / f"consolidated-v{version}.md")
        and not existing_file(workdir / f"resolutions-v{version}.md")
        and not phase_review_artifacts(workdir, version)
    )


def _normalise_plan_ref(raw: str) -> str:
    cleaned = raw.strip().strip("`*_ ")
    p = Path(cleaned)
    stem = VERSION_SUFFIX_RE.sub(r"\g<stem>", p.stem)
    return str(p.with_name(f"{stem}{p.suffix}"))


def unversioned_has_v1_provenance(plan_path: Path, workdir: Path) -> bool:
    """Return True when workdir provenance already establishes unversioned `plan_path` as v1."""
    if not workdir.is_dir():
        return False
    if existing_file(workdir / "resolutions-v1.md"):
        return True
    cons_v1 = workdir / "consolidated-v1.md"
    if existing_file(cons_v1):
        try:
            for line in cons_v1.read_text().splitlines()[:15]:
                m = PLAN_HEADER_RE.match(line.strip())
                if m and _normalise_plan_ref(m.group(1)) == _normalise_plan_ref(str(plan_path)):
                    return True
        except (OSError, UnicodeDecodeError):
            return False
    return False


def classify_state(
    plan_path: Path, stem: str, version: int, workdir: Path
) -> tuple[str, int, list[str], str]:
    """Classify the run into one authoritative state in priority order:
    `crash_recovery` -> `post_final_reopen` -> `clean_rerun_start` -> `fresh_first_run`.

    Returns `(state, reviewed_version, rerun_artifacts, rerun_hint)`.
    """
    n = version
    is_versioned_input = bool(VERSION_SUFFIX_RE.match(plan_path.stem))
    res_n = existing_file(workdir / f"resolutions-v{n}.md")
    res_prev = n > 1 and existing_file(workdir / f"resolutions-v{n - 1}.md")
    cons_n = existing_file(workdir / f"consolidated-v{n}.md")
    rep_n = existing_file(workdir / f"completion-report-v{n}.md")
    reviews_n = phase_review_artifacts(workdir, n)

    next_plan = plan_path.parent / f"{stem}-v{n + 1}{plan_path.suffix}"
    next_plan_counts = existing_file(next_plan) and (
        is_versioned_input or res_n or unversioned_has_v1_provenance(plan_path, workdir)
    )
    outputs_next: list[str] = []
    if next_plan_counts:
        outputs_next.append(str(next_plan))
    outputs_next.extend(version_workdir_artifacts(workdir, n + 1))

    state_n = read_phase_0_state(workdir, n)
    state_next = read_phase_0_state(workdir, n + 1)

    # 0. Any in-progress or corrupt Phase 0 state file fires crash_recovery immediately.
    if state_next is not None and state_next.get("status") != "completed":
        marker = str(workdir / f".phase-0-state-v{n + 1}.json")
        artifacts = [marker] + outputs_next
        hint = (
            f"Interrupted mid-Phase-0 marker ({Path(marker).name} status="
            f"{state_next.get('status')!r}) -> halt and reconcile with tech lead before replay"
        )
        return "crash_recovery", n + 1, artifacts, hint

    if state_n is not None and state_n.get("status") != "completed":
        marker = str(workdir / f".phase-0-state-v{n}.json")
        artifacts = [marker] + version_workdir_artifacts(workdir, n)
        hint = (
            f"Interrupted mid-Phase-0 marker ({Path(marker).name} status="
            f"{state_n.get('status')!r}) -> halt and reconcile with tech lead before replay"
        )
        return "crash_recovery", n, artifacts, hint

    if res_n:
        if (cons_n or reviews_n) and not rep_n:
            artifacts = version_workdir_artifacts(workdir, n)
            hint = (
                f"Interrupted round on v{n} ({', '.join(Path(p).name for p in artifacts)} present, "
                f"completion-report-v{n}.md missing) -> resume Phase 4 on v{n} before advancing"
            )
            return "crash_recovery", n, artifacts, hint

        if outputs_next or state_next is not None:
            m = n + 1
            artifacts = outputs_next or [str(workdir / f".phase-0-state-v{m}.json")]
            complete_set = (
                existing_file(next_plan)
                and existing_file(workdir / f"consolidated-v{m}.md")
                and existing_file(workdir / f"resolutions-v{m}.md")
                and existing_file(workdir / f"completion-report-v{m}.md")
            )
            names = ", ".join(Path(p).name for p in artifacts)
            if complete_set:
                hint = (
                    f"All v{m} outputs exist ({names}) -> next round belongs on "
                    f"{stem}-v{m}{plan_path.suffix} after approving resolutions-v{m}.md"
                )
            elif existing_file(next_plan) and _is_final_only_report(workdir, m) and state_next is None:
                hint = (
                    f"Final round on v{m} is already complete ({names}) -> "
                    f"any re-open belongs on {stem}-v{m}{plan_path.suffix}"
                )
            elif has_phase_0_checkpoint(workdir, m, next_plan):
                if state_next is not None and state_next.get("state") == "final_round":
                    hint = (
                        f"Interrupted final round on v{m} ({names}); Phase 0 checkpoint present -> "
                        f"ask tech lead to resume at Final Round step 5 on v{m}"
                    )
                else:
                    hint = (
                        f"Partial v{m} run ({names}); Phase 0 checkpoint present -> "
                        f"ask tech lead to resume from first unfinished phase on v{m}"
                    )
            else:
                hint = (
                    f"Partial v{m} artifacts ({names}) without Phase 0 checkpoint -> "
                    f"halt and reconcile with tech lead before replaying Phase 0"
                )
            return "crash_recovery", m, artifacts, hint

        m = n + 1
        hint = f"Clean re-run: resolutions-v{n}.md found, no v{m} outputs -> Phase 0 will produce v{m}"
        return "clean_rerun_start", m, [], hint

    if rep_n and not cons_n and not reviews_n and state_n is None:
        m = n + 1
        if outputs_next or state_next is not None:
            artifacts = outputs_next or [str(workdir / f".phase-0-state-v{m}.json")]
            complete_set = (
                existing_file(next_plan)
                and existing_file(workdir / f"consolidated-v{m}.md")
                and existing_file(workdir / f"resolutions-v{m}.md")
                and existing_file(workdir / f"completion-report-v{m}.md")
            )
            names = ", ".join(Path(p).name for p in artifacts)
            if complete_set:
                hint = (
                    f"All v{m} outputs exist ({names}) -> next round belongs on "
                    f"{stem}-v{m}{plan_path.suffix} after approving resolutions-v{m}.md"
                )
            elif has_phase_0_checkpoint(workdir, m, next_plan):
                hint = (
                    f"Interrupted post-final re-open on v{m} ({names}); Phase 0 checkpoint present -> "
                    f"ask tech lead to resume from first unfinished phase on v{m}"
                )
            else:
                hint = (
                    f"Partial post-final re-open v{m} artifacts ({names}) without Phase 0 checkpoint -> "
                    f"halt and reconcile with tech lead"
                )
            return "crash_recovery", m, artifacts, hint

        hint = (
            f"Completed final round on v{n} (completion-report-v{n}.md present) -> "
            f"re-opening advances to v{m}"
        )
        return "post_final_reopen", m, [], hint

    current_artifacts = version_workdir_artifacts(workdir, n)
    reopen_prev = n > 1 and _is_final_only_report(workdir, n - 1)
    if current_artifacts or outputs_next or res_prev or reopen_prev or state_n is not None:
        artifacts = current_artifacts + outputs_next
        if not artifacts and (res_prev or reopen_prev or state_n is not None):
            artifacts = [str(plan_path)]
        names = ", ".join(Path(p).name for p in artifacts)
        if has_phase_0_checkpoint(workdir, n, plan_path):
            if state_n is not None and state_n.get("state") == "final_round":
                hint = (
                    f"Interrupted final round on v{n} ({names}); Phase 0 checkpoint present -> "
                    f"ask tech lead to resume at Final Round step 5 on v{n} without re-running Phase 0"
                )
            else:
                hint = (
                    f"Mid-round v{n} recovery ({names}); Phase 0 checkpoint present -> "
                    f"ask tech lead to resume on v{n} without re-running Phase 0"
                )
        else:
            hint = (
                f"Present: {names}. Prior round on v{n} ran in part -> "
                f"ask tech lead how to recover without overwriting existing artifacts"
            )
        return "crash_recovery", n, artifacts, hint

    hint = f"Fresh first run on v{n} (no prior artifacts) -> review input plan directly as v{n}"
    return "fresh_first_run", n, [], hint


def find_rerun_artifacts(plan_path: Path, stem: str, version: int, workdir: Path) -> list[str]:
    return classify_state(plan_path, stem, version, workdir)[2]


def highest_versioned_sibling(
    plan_path: Path, stem: str, version: int, workdir: Path | None = None
) -> str | None:
    if version != 1 or VERSION_SUFFIX_RE.match(plan_path.stem):
        return None
    if workdir is not None and unversioned_has_v1_provenance(plan_path, workdir):
        return None
    sibling_re = re.compile(rf"^{re.escape(stem)}-v(?P<version>\d+){re.escape(plan_path.suffix)}$")
    highest: tuple[int, Path] | None = None
    for path in plan_path.parent.iterdir():
        if not path.is_file() or not visible_non_partial(path):
            continue
        match = sibling_re.match(path.name)
        if not match:
            continue
        sibling_version = int(match.group("version"))
        if highest is None or sibling_version > highest[0]:
            highest = (sibling_version, path)
    return str(highest[1]) if highest else None


def run_checks(
    plan_path: Path,
    stem: str,
    version: int,
    workdir: Path,
    models: list[str] | tuple[str, ...],
    state_info: tuple[str, int, list[str], str] | None = None,
) -> dict:
    checks = {
        "model_list_minimum": new_check(True),
        "workdir_valid": new_check(True),
        "round_counter": new_check(True),
        "rerun_guard": new_check(False),
        "versioned_sibling_guard": new_check(False),
    }

    if models and len(models) < 2:
        checks["model_list_minimum"]["failed"].append("fewer_than_2_models")

    if workdir.exists() and not workdir.is_dir():
        checks["workdir_valid"]["failed"].append(f"not_a_directory: {workdir}")
        return _finalise_checks(checks)

    state, reviewed_version, rerun_artifacts, _hint = state_info or classify_state(
        plan_path, stem, version, workdir
    )
    if workdir.is_dir():
        checks["round_counter"]["failed"] = count_round(workdir, reviewed_version)[1]

    checks["rerun_guard"]["failed"] = list(rerun_artifacts)

    sibling = highest_versioned_sibling(plan_path, stem, version, workdir)
    if sibling:
        checks["versioned_sibling_guard"]["failed"].append(sibling)

    return _finalise_checks(checks)


def _finalise_checks(checks: dict) -> dict:
    for check in checks.values():
        check["ok"] = len(check["failed"]) == 0
    return checks


def derive_result(checks: dict) -> str:
    if any(c["blocking"] and not c["ok"] for c in checks.values()):
        return "fail"
    if any(not c["blocking"] and not c["ok"] for c in checks.values()):
        return "needs_review"
    return "pass"


def rerun_hint(plan_path: Path, stem: str, version: int, workdir: Path) -> str:
    return classify_state(plan_path, stem, version, workdir)[3]


def check_plan(plan_path: Path, workdir: Path | None = None, models: list[str] | None = None) -> dict:
    model_list = list(models) if models else []
    stem, version = extract_stem_version(plan_path)
    resolved_workdir = workdir if workdir is not None else default_workdir(stem)
    if resolved_workdir.exists() and not resolved_workdir.is_dir():
        state, reviewed_version, hint = "fresh_first_run", version, ""
        state_info = None
        round_num = 1
    else:
        state_info = classify_state(plan_path, stem, version, resolved_workdir)
        state, reviewed_version, _artifacts, hint = state_info
        round_num = count_round(resolved_workdir, reviewed_version)[0]
    checks = run_checks(plan_path, stem, version, resolved_workdir, model_list, state_info)
    target_plan = (
        plan_path
        if reviewed_version == version
        else plan_path.parent / f"{stem}-v{reviewed_version}{plan_path.suffix}"
    )
    return {
        "plan": str(plan_path),
        "derived": {
            "stem": stem,
            "version": version,
            "reviewed_version": reviewed_version,
            "state": state,
            "phase_0_checkpoint": has_phase_0_checkpoint(
                resolved_workdir, reviewed_version, target_plan
            ),
            "workdir": str(resolved_workdir),
            "round": round_num,
            "model_slugs": derive_model_slugs(model_list) if model_list else {},
        },
        "result": derive_result(checks),
        "rerun_hint": hint,
        "checks": checks,
    }


def print_report(report: dict) -> None:
    derived = report["derived"]
    print(f"Plan: {report['plan']}")
    print(
        f"Derived: stem={derived['stem']} version={derived['version']} "
        f"reviewed_version={derived['reviewed_version']} state={derived['state']} "
        f"round={derived['round']} workdir={derived['workdir']}"
    )
    print("Model slugs: " + ", ".join(f"{model}={slug}" for model, slug in derived["model_slugs"].items()))
    print(f"Result: {report['result'].upper()}")
    print(f"Hint: {report['rerun_hint']}")
    for name, check in report["checks"].items():
        if check["ok"]:
            continue
        kind = "blocking" if check["blocking"] else "advisory"
        print(f"  [{kind}] {name}: {', '.join(str(i) for i in check['failed'])}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("plan", type=Path, help="Path to the input plan file")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON output")
    parser.add_argument(
        "--workdir",
        type=Path,
        default=None,
        help="Override the review workdir (defaults to .github/consensus-review-protocol/<plan-name>)",
    )
    parser.add_argument(
        "--model",
        action="append",
        default=None,
        help="Resolved model name; repeat per model. Omit to skip slug derivation and the model-count check",
    )
    args = parser.parse_args()

    if not args.plan.is_file():
        print(f"error: file not found: {args.plan}", file=sys.stderr)
        return 3

    report = check_plan(args.plan, args.workdir, args.model)

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print_report(report)

    return EXIT_CODES[report["result"]]


if __name__ == "__main__":
    raise SystemExit(main())
