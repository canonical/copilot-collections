#!/usr/bin/env python3
"""Deterministic default-model resolver for the consensus-review-protocol skill.

SKILL.md §Default Configuration names model *families*, not pinned versions, so the
defaults never go stale. At Setup the orchestrator passes the model IDs its harness
can launch as sub-agents (read from its own sub-agent tool's model list - no network
call, no cost) and this script picks the newest member of each family:

  gpt    - `gpt-<version>-sol`
  gemini - `gemini-<version>-carbon`
  opus   - `claude-opus-<version>`, no suffix

A family member carries exactly the listed suffix and no other, so variants such as
`claude-opus-4.8-fast`, `gemini-3.8-flash`, `gpt-5.4-mini` or `gpt-5.3-codex` never
qualify. Versions compare numerically per dot-separated component (`5.5` > `5` >
`4.8`; `6.2` > `6.1` > `6`), never lexically.

This script deliberately does NOT choose a model when the rule is not decisive:

  - a family with no qualifying ID fails `family_resolved` (blocking) - the tech
    lead must name a model;
  - two distinct IDs tying on the highest version (e.g. `claude-opus-5` and
    `claude-opus-5.0`) fail `family_unambiguous` (non-blocking) and the family
    resolves to null - the tech lead picks. This is NEVER GUESS applied to the
    resolver itself.

It does not check that a model is suitable for reviewing, nor price or quota.

Output format (--json):
  {
    "available": N,
    "families": {"gpt": "<id>" | null, "gemini": "<id>" | null, "opus": "<id>" | null},
    "result": "pass" | "needs_review" | "fail",
    "checks": {
      "family_resolved":    {"blocking": true,  "ok": bool, "failed": ["<family>"]},
      "family_unambiguous": {"blocking": false, "ok": bool, "failed": ["<family>"]}
    }
  }

`families` keeps the skill's default model-list order (gpt, gemini, opus), which
model-slug collision suffixing depends on. Its non-null values are the model list.

`result` is derived from `checks`, not stored independently:
  - "fail"         - any blocking check has ok == false.
  - "needs_review" - no blocking failures, but a non-blocking check has ok == false.
  - "pass"         - every check ok == true.

Exit status mirrors `result`: pass -> 0, fail -> 1, needs_review -> 2.
Missing `--available` or other usage errors -> 3.

Usage:
    python3 resolve_models.py --json --available gpt-6.2-sol gemini-4-carbon claude-opus-5.5 ...
"""

from __future__ import annotations

import argparse
import json
import re
import sys

# (family key, ID prefix, required suffix or None for "no suffix"), in the skill's
# default model-list order.
DEFAULT_FAMILIES = (
    ("gpt", "gpt", "sol"),
    ("gemini", "gemini", "carbon"),
    ("opus", "claude-opus", None),
)

MODEL_ID_RE = re.compile(
    r"^(?P<prefix>[a-z]+(?:-[a-z]+)*?)-(?P<version>\d+(?:\.\d+)*)(?:-(?P<suffix>[a-z0-9]+(?:-[a-z0-9]+)*))?$"
)

EXIT_CODES = {"pass": 0, "fail": 1, "needs_review": 2}


def parse_model_id(model_id: str) -> tuple[str, tuple[int, ...], str | None] | None:
    """Split an ID into (prefix, version, suffix), or None if it has no version."""
    match = MODEL_ID_RE.match(model_id.strip().lower())
    if not match:
        return None
    version = tuple(int(part) for part in match.group("version").split("."))
    return match.group("prefix"), version, match.group("suffix")


def version_key(version: tuple[int, ...]) -> tuple[int, ...]:
    """Pad with zeros so `5` and `5.0` compare equal and `5.5` beats `5`."""
    return version + (0,) * (4 - len(version))


def family_candidates(available: list[str], prefix: str, suffix: str | None) -> list[tuple[tuple[int, ...], str]]:
    candidates = []
    for model_id in available:
        parsed = parse_model_id(model_id)
        if parsed is None:
            continue
        id_prefix, version, id_suffix = parsed
        if id_prefix == prefix and id_suffix == suffix:
            candidates.append((version_key(version), model_id.strip()))
    return candidates


def new_check(blocking: bool) -> dict:
    return {"blocking": blocking, "ok": True, "failed": []}


def resolve(available: list[str], families=DEFAULT_FAMILIES) -> tuple[dict, dict]:
    """Return (families -> chosen ID or None, checks)."""
    checks = {
        "family_resolved": new_check(True),
        "family_unambiguous": new_check(False),
    }
    chosen: dict[str, str | None] = {}

    for key, prefix, suffix in families:
        candidates = family_candidates(available, prefix, suffix)
        if not candidates:
            chosen[key] = None
            checks["family_resolved"]["failed"].append(key)
            continue
        best = max(version for version, _ in candidates)
        top = sorted({model_id for version, model_id in candidates if version == best})
        if len(top) > 1:
            chosen[key] = None
            checks["family_unambiguous"]["failed"].append(key)
        else:
            chosen[key] = top[0]

    for check in checks.values():
        check["ok"] = len(check["failed"]) == 0

    return chosen, checks


def derive_result(checks: dict) -> str:
    if any(c["blocking"] and not c["ok"] for c in checks.values()):
        return "fail"
    if any(not c["blocking"] and not c["ok"] for c in checks.values()):
        return "needs_review"
    return "pass"


def build_report(available: list[str]) -> dict:
    chosen, checks = resolve(available)
    return {
        "available": len(available),
        "families": chosen,
        "result": derive_result(checks),
        "checks": checks,
    }


def print_report(report: dict) -> None:
    print(f"Available models: {report['available']}")
    for key, model_id in report["families"].items():
        print(f"  {key}: {model_id if model_id else '(unresolved)'}")
    print(f"Result: {report['result'].upper()}")
    for name, check in report["checks"].items():
        if check["ok"]:
            continue
        kind = "blocking" if check["blocking"] else "advisory"
        print(f"  [{kind}] {name}: {', '.join(check['failed'])}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--available",
        nargs="*",
        default=[],
        help="Model IDs the harness can launch as sub-agents (space- or comma-separated)",
    )
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON output")
    args = parser.parse_args()

    available = [part for item in args.available for part in item.split(",") if part.strip()]
    if not available:
        print("error: --available requires at least one model ID", file=sys.stderr)
        return 3

    report = build_report(available)

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print_report(report)

    return EXIT_CODES[report["result"]]


if __name__ == "__main__":
    raise SystemExit(main())
