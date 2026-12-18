#!/usr/bin/env python3
"""Deterministic checker for `Depends on:` declarations in a resolutions file.

Implements SKILL.md §Setup and §Phase 0's file-derived `Depends on:` conditions:

  - the named dependency is absent from this pass's resolutions file;
  - the named dependency is REJECTed in this pass's resolutions file;
  - the dependency chain is cyclic;
  - the named dependency itself deterministically fails one of the conditions
    above; the cascade runs transitively to a fixed point.

Phase 0 schedules topological `Depends on:` ordering across Application-order
steps 1-4; this script validates graph integrity (present, non-rejected, acyclic),
so no category-order check exists. Runtime target/anchor failures during Phase 0
pause interactively with the tech lead and stay with the orchestrator.

Structure is verified rather than assumed: a missing `## Findings for Tech Lead
Resolution` section, or duplicate finding IDs (parsed count != raw heading count),
fail the blocking `structure_wellformed` check instead of passing vacuously. An
empty but present findings section is well-formed.

Both `**Depends on:** ID` and `Depends on: ID` are accepted. The template writes the
field bolded, but the declaration is TL/orchestrator-authored and older or manual
files may use the plain form.

Output format (--json):
  {
    "path": "...",
    "counts": {"findings": N, "with_dependencies": M},
    "result": "pass" | "needs_review" | "fail",
    "checks": {
      "<check_name>": {"blocking": bool, "ok": bool, "failed": [...]}
    }
  }

`failed` lists hold IDs only, except where the dependency ID is needed to make the
bare finding ID actionable; those entries use `{"id": finding_id, "value": dep_id}`.

`result` is derived from `checks`, not stored independently:
  - "fail"         - any blocking check has ok == false.
  - "needs_review" - no blocking failures, but a non-blocking check has ok == false.
  - "pass"         - every check ok == true.

Exit status mirrors `result`: pass -> 0, fail -> 1, needs_review -> 2.
File-not-found or other usage errors -> 3.

Usage:
    python3 check_dependencies.py <path-to-resolutions-vN.md>
    python3 check_dependencies.py <path> --json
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

import check_resolutions  # noqa: E402

Entry = check_resolutions.Entry

VALID_RESOLUTIONS = {"ACCEPT", "REJECT", "MODIFY"}
BACKTICKED_RE = re.compile(r"`([^`]+)`")


def normalise_resolution(entry: Entry) -> str | None:
    """Return ACCEPT/REJECT/MODIFY when the Resolution value is mechanically valid."""
    if entry.resolution is None:
        return None
    raw = entry.resolution.strip()
    first_token = raw.split()[0] if raw else ""
    remainder = raw[len(first_token):].strip()
    if first_token.upper() not in VALID_RESOLUTIONS or remainder:
        return None
    return first_token.upper()


def parse_depends_on_item(item: str) -> tuple[str | None, bool]:
    """Return `(normalised_id, malformed_multi_token)` for a single comma-separated item."""
    raw = item.strip()
    if not raw or check_resolutions.is_placeholder(raw):
        return None, False
    quoted_all = BACKTICKED_RE.findall(raw)
    if quoted_all:
        outside = BACKTICKED_RE.sub("", raw).strip().strip(".,;:()[]")
        if len(quoted_all) > 1 or outside:
            return None, True
        inner_tokens = quoted_all[0].strip().split()
        if len(inner_tokens) != 1:
            return None, len(inner_tokens) > 1
        token = inner_tokens[0].strip("`.,;:()[]")
        return (token or None), False
    tokens = [t.strip("`.,;:()[]") for t in raw.split() if t.strip("`.,;:()[]")]
    if not tokens:
        return None, False
    if len(tokens) > 1:
        return None, True
    return tokens[0], False


def normalise_finding_id(value: str | None) -> str | None:
    """Normalise the first dependency ID when well-formed (single-ID helper compatibility)."""
    if value is None:
        return None
    first_item = value.split(",", 1)[0]
    dep_id, malformed = parse_depends_on_item(first_item)
    return None if malformed else dep_id


def depends_on_list(entry: Entry) -> tuple[list[str], bool]:
    """Return `(dependency_ids, has_malformed_item)` from the entry's header metadata block."""
    raw = entry.fields.get("Depends on")
    if raw is None or check_resolutions.is_placeholder(raw):
        return [], False
    deps: list[str] = []
    malformed = False
    for part in raw.split(","):
        dep_id, bad = parse_depends_on_item(part)
        if bad:
            malformed = True
        elif dep_id and dep_id not in deps:
            deps.append(dep_id)
    return deps, malformed


def depends_on(entry: Entry) -> str | None:
    """Return the first declared dependency ID (legacy single-ID helper)."""
    deps, _ = depends_on_list(entry)
    return deps[0] if deps else None


def new_check(blocking: bool) -> dict:
    return {"blocking": blocking, "ok": True, "failed": []}


def dependency_map(findings: list[Entry]) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}
    for entry in findings:
        deps, _ = depends_on_list(entry)
        if deps:
            result[entry.id] = deps
    return result


def cyclic_finding_ids(deps: dict[str, list[str]]) -> list[str]:
    """Return sorted IDs participating in any directed cycle across `deps`."""
    in_cycle: set[str] = set()
    state: dict[str, int] = {}  # 0/absent=unvisited, 1=visiting, 2=done

    def dfs(node: str, stack: list[str], pos: dict[str, int]) -> None:
        state[node] = 1
        pos[node] = len(stack)
        stack.append(node)
        for nxt in deps.get(node, ()):
            nxt_state = state.get(nxt, 0)
            if nxt_state == 1:
                in_cycle.update(stack[pos[nxt] :])
            elif nxt_state == 0 and nxt in deps:
                dfs(nxt, stack, pos)
        stack.pop()
        pos.pop(node, None)
        state[node] = 2

    for node in deps:
        if state.get(node, 0) == 0:
            dfs(node, [], {})
    return sorted(in_cycle)


def failed_dependency_ids(checks: dict) -> set[str]:
    failed: set[str] = set()
    for name, check in checks.items():
        if name in ("depends_on_dependency_not_skipped", "structure_wellformed") or not check["blocking"]:
            continue
        for item in check["failed"]:
            if isinstance(item, dict):
                failed.add(item["id"])
            else:
                failed.add(item)
    return failed


def has_findings_section(text: str) -> bool:
    return check_resolutions.FINDINGS_SECTION in check_resolutions.split_sections(text)


def run_checks(findings: list[Entry], text: str | None = None) -> dict:
    entries = {entry.id: entry for entry in findings}
    deps = dependency_map(findings)
    checks = {
        "depends_on_present": new_check(True),
        "depends_on_not_rejected": new_check(True),
        "depends_on_acyclic": new_check(True),
        "structure_wellformed": new_check(True),
        "depends_on_dependency_not_skipped": new_check(True),
    }

    for entry_id, dep_ids in deps.items():
        for dep_id in dep_ids:
            dep_entry = entries.get(dep_id)
            if dep_entry is None:
                checks["depends_on_present"]["failed"].append({"id": entry_id, "value": dep_id})
                continue
            if normalise_resolution(dep_entry) == "REJECT":
                checks["depends_on_not_rejected"]["failed"].append({"id": entry_id, "value": dep_id})

    checks["depends_on_acyclic"]["failed"] = cyclic_finding_ids(deps)

    structure = checks["structure_wellformed"]["failed"]
    if text is not None and not has_findings_section(text):
        structure.append("findings_section_missing")
    seen_ids: set[str] = set()
    for finding in findings:
        if finding.id in seen_ids and finding.id not in structure:
            structure.append(finding.id)
        seen_ids.add(finding.id)
        _f_deps, malformed = depends_on_list(finding)
        if malformed and finding.id not in structure:
            structure.append(finding.id)

    for check in checks.values():
        check["ok"] = len(check["failed"]) == 0

    skipped = failed_dependency_ids(checks)
    cascaded_edges: list[dict[str, str]] = []
    changed = True
    while changed:
        changed = False
        for entry_id, dep_ids in deps.items():
            for dep_id in dep_ids:
                if dep_id in skipped and entry_id not in skipped:
                    skipped.add(entry_id)
                    changed = True
    for entry_id, dep_ids in deps.items():
        if entry_id not in failed_dependency_ids(checks):
            for dep_id in dep_ids:
                if dep_id in skipped:
                    cascaded_edges.append({"id": entry_id, "value": dep_id})
    checks["depends_on_dependency_not_skipped"]["failed"] = cascaded_edges
    checks["depends_on_dependency_not_skipped"]["ok"] = len(cascaded_edges) == 0

    return checks


def derive_result(checks: dict) -> str:
    if any(c["blocking"] and not c["ok"] for c in checks.values()):
        return "fail"
    if any(not c["blocking"] and not c["ok"] for c in checks.values()):
        return "needs_review"
    return "pass"


def check_file(path: Path) -> dict:
    text = path.read_text()
    findings, _questions = check_resolutions.load_entries(text)
    checks = run_checks(findings, text)
    return {
        "path": str(path),
        "counts": {
            "findings": len(findings),
            "with_dependencies": len(dependency_map(findings)),
        },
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
    print(
        f"Findings: {report['counts']['findings']}   "
        f"With dependencies: {report['counts']['with_dependencies']}"
    )
    print(f"Result: {report['result'].upper()}")
    for name, check in report["checks"].items():
        if check["ok"]:
            continue
        kind = "blocking" if check["blocking"] else "advisory"
        ids = ", ".join(format_failed_item(i) for i in check["failed"])
        print(f"  [{kind}] {name}: {ids}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("path", type=Path, help="Path to resolutions-vN.md")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON output")
    args = parser.parse_args()

    if not args.path.is_file():
        print(f"error: file not found: {args.path}", file=sys.stderr)
        return 3

    report = check_file(args.path)

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print_report(report)

    return {"pass": 0, "needs_review": 2, "fail": 1}[report["result"]]


if __name__ == "__main__":
    raise SystemExit(main())
