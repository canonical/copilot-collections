# Mechanical Fallback Procedures

*Read this file in full whenever Python 3 is unavailable or any helper script under `scripts/` returns `result: "needs_review"` or `result: "fail"`.*

---

## 1. Setup, Model Resolution & Versioned-Sibling Provenance (`resolve_models.py`, `check_rerun_guard.py`)

When `scripts/resolve_models.py` or `scripts/check_rerun_guard.py` is unavailable or returns `needs_review` / `fail`, evaluate the mechanical Setup rules below by hand (for `resolve_models.py`, match exact `gpt-<v>-sol`, `gemini-<v>-carbon`, and suffix-less `claude-opus-<v>` in `(gpt, gemini, opus)` order, comparing dot-separated integers zero-padded to equal length so `5` and `5.0` tie — halting under `NEVER GUESS` if any family has zero matches or ties across distinct IDs; for `check_rerun_guard.py`, fail immediately if `--model` is supplied with fewer than 2 entries or any empty, duplicate, or colliding model slugs (or fewer than 2 distinct-slug models are configured on a non-Final-Round run; Final Rounds omit `--model`) or `<workdir>` exists as a non-directory).

### Stem, Version `N`, and Slug Derivation

1. **Stem and `<N>`:** Strip directory path and extension from the input plan path. If the stem ends with `-v<digits>`, `<plan-name>` is the prefix before `-v<digits>` and `N` is that integer (if `N < 1`, fail Setup immediately and ask the tech lead to rename the file or version from `v1+`); otherwise `<plan-name>` is the full stem and `N = 1`.
2. **Model slugs:** Lowercase each model name, replace every `.`, `/`, and space with `-`, collapse consecutive `-` into one, and strip leading and trailing `-`. Every configured model must produce a non-empty, unique slug; fail Setup if two or more models produce the same slug.

### Versioned-Sibling Guard (`N = 1` unversioned input)

Before treating an unversioned file (such as `plan.md`) as `v1`, scan the plan file's parent directory for visible non-`.partial` files matching `<plan-name>-v<K>.<ext>`:

1. **Provenance exemption:** Exempt the unversioned file when `<workdir>/resolutions-v1.md` exists with either no `**Plan:**` header or a normalized candidate path in its `**Plan:**` header matching the unversioned path per §Workdir Collision Check below (or a legacy `<workdir>/consolidated-v1.md` has a normalized candidate path in its `**Plan:**` header matching the unversioned path).
2. **Halt on ambiguous sibling:** Otherwise, if any versioned sibling exists, halt and ask the tech lead which version the unversioned file represents, naming the highest sibling version found.

### Workdir Collision Check

When `<workdir>` already exists and contains one or more `resolutions-v*.md` files (or legacy `consolidated-v*.md` files when no `resolutions-v*.md` exists), open the highest-versioned file by numeric comparison on the version integer and read its `**Plan:**` header line:

1. Extract all backticked `.md`/path spans on `**Plan:**` (spans containing `/` or a filename extension); when no backticked path span is present, take the text before any parenthetical note ` (` and strip surrounding Markdown emphasis and whitespace.
2. Normalize each candidate path and the current input plan path relative to repo root / `cwd`, and strip any `-v<digits>` suffix from the stem. Proceed when any candidate matches the normalized input plan path (supporting synced mirror paths noted in parentheses).
3. When `workdir_collision` returns `needs_review` or manual comparison finds no matching candidate, ask the tech lead in session whether this is a legitimate relocated or synced plan (proceeding without modifying `resolutions-v<N>.md` on disk if confirmed; only the tech lead edits `**Plan:**` out-of-band) — or, on a real stem collision with a different plan, halt with:
   ``⚠️ Workdir collision: `.github/consensus-review-protocol/<plan-name>/` already contains artifacts from a different plan file (`[other plan path]`). Rename the plan file to use a unique stem, or specify a workdir override, then re-run. If this is the same plan relocated, update that `**Plan:**` line to the new path instead and re-run.``

### Four-State Workflow Classification & Crash Recovery Routing

Evaluate states `1 → 4` in strict priority order (ignoring dot-files except `.phase-0-state-v*.json`, and ignoring `.partial` files):

1. **`crash_recovery` (`needs_review`):** Fires on the first matching condition below:
   - `.phase-0-state-v<N+1>.json` (`M = N + 1`, checked first) or `.phase-0-state-v<N>.json` (`M = N`) exists with `"status" != "completed"` (or corrupt JSON);
   - `resolutions-v<N>.md` exists while `completion-report-v<N>.md` is absent or `.phase-0-state-v<N>.json` is still present (`M = N`, interrupted Phase 4);
   - `resolutions-v<N>.md` exists and `<plan-name>-v<N+1>.md`, `.phase-0-state-v<N+1>.json`, or any `v<N+1>` workdir output (`*-{blue,red,purple}-v<N+1>.md`, `resolutions-v<N+1>.md`, `completion-report-v<N+1>.md`, or legacy `consolidated-v<N+1>.md`) already exists (`M = N + 1`);
   - `completion-report-v<N>.md` exists (with `.phase-0-state-v<N>.json`, `resolutions-v<N>.md`, `*-v<N>.md` reviews, and legacy `consolidated-v<N>.md` absent) and `<plan-name>-v<N+1>.md`, `.phase-0-state-v<N+1>.json`, or any `v<N+1>` workdir output already exists (`M = N + 1`, interrupted `post_final_reopen`);
   - `resolutions-v<N>.md` is absent while either (i) `.phase-0-state-v<N>.json` exists, or (ii) `completion-report-v<N>.md` is absent alongside `resolutions-v<N-1>.md` or a final-round-only `completion-report-v<N-1>.md` (meaning `completion-report-v<N-1>.md` with `resolutions-v<N-1>.md`, `*-{blue,red,purple}-v<N-1>.md`, and legacy `consolidated-v<N-1>.md` absent; `M = N`, mid-round invocation directly on `<plan-name>-v<M>.md`); or
   - `resolutions-v<N>.md` is absent while (excluding the interrupted `post_final_reopen` case above and the clean `post_final_reopen` case in state 2 below) any non-`.partial` `v<N>` or `v<N+1>` workdir output, or `<plan-name>-v<N+1>.md` (when the input plan is versioned or has `v1` provenance), exists (`M = N`).

   **Recovery routing (`crash_recovery`):** Never overwrite existing artifacts without explicit tech-lead confirmation. Report present files with timestamps:
   - **Already complete standard round:** `<plan-name>-v<M>.md`, `resolutions-v<M>.md`, and `completion-report-v<M>.md` all exist with no `.phase-0-state-v<M>.json`, and `completion-report-v<M>.md` passes `check_completion_report.py` (or manual §4 validation when Python 3 is unavailable) → direct the tech lead to set `Approved: yes` in `resolutions-v<M>.md` and re-run on `<plan-name>-v<M>.md` (if `.phase-0-state-v<M>.json` remains or `completion-report-v<M>.md` fails validation, offer resuming Phase 4 Step 3 to validate/repair the report and clean up Phase 0 dot-files).
   - **Already complete Final Round:** `<plan-name>-v<M>.md` and final-round-only `completion-report-v<M>.md` exist with no `.phase-0-state-v<M>.json` → report that Final Round `v<M>` is already complete and direct any re-open to `<plan-name>-v<M>.md`.
   - **Valid completed Phase 0 checkpoint:** `.phase-0-state-v<M>.json` has `"status": "completed"`, `<plan-name>-v<M>.md` exists on disk, `.diff-v<M-1>-to-v<M>.patch` exists on disk (when `"state"` is `"clean_rerun_start"` or `"post_final_reopen"`), and `.resolutions-v<M-1>-extract.md` exists on disk (when `"state"` is `"clean_rerun_start"`, or `"post_final_reopen"` with `"source_resolutions"` set) — or an interrupted `fresh_first_run` with no prior-version (`< v<M>`) resolutions or completion reports → offer resuming without re-playing Phase 0 edits (at Final Round step 4 when `"state": "final_round"`, or from the first unfinished phase on `v<M>` otherwise — where Phases 1–3 count as finished only when every model on that phase's active roster — after reconciling with the tech lead in session any prior `>= 3`-survivor retirement or completed `Swap model` replacement slug — has a valid `*-v<M>.md` file on disk, or `2` valid `*-v<M>.md` files exist for that phase and the tech lead confirms per-phase `2`-model continuation in session (a confirmed `Swap model` leaves the phase unfinished until each replacement has a valid `*-v<M>.md` file on disk) — reusing a well-formed existing `resolutions-v<M>.md` at Phase 4 Step 1 per `SKILL.md §Phase 4` and honoring `"omit_diff_on_ceiling": true` when recorded).
   - **Interrupted Phase 0:** `"status" != "completed"` or missing required Phase 0 checkpoint files → halt and ask the tech lead to reconcile before any replay.

2. **`post_final_reopen` (`pass`, `M = N + 1`):** `completion-report-v<N>.md` exists while `.phase-0-state-v<N>.json`, `resolutions-v<N>.md`, `*-v<N>.md` reviews, legacy `consolidated-v<N>.md`, `<plan-name>-v<N+1>.md`, `.phase-0-state-v<N+1>.json`, and all `v<N+1>` workdir outputs are absent.
3. **`clean_rerun_start` (`pass`, `M = N + 1`):** `resolutions-v<N>.md` and `completion-report-v<N>.md` exist, and `.phase-0-state-v<N>.json`, `<plan-name>-v<N+1>.md`, `.phase-0-state-v<N+1>.json`, and all `v<N+1>` workdir outputs are absent.
4. **`fresh_first_run` (`pass`, `M = N`):** No `resolutions-v<N>.md`, `resolutions-v<N-1>.md`, final-round `completion-report-v<N-1>.md`, `.phase-0-state-v<N>.json`, or `v<N>` / `v<N+1>` outputs exist.

### Round Counter Edge Cases

Using `M` (`N` or `N + 1`) from the workflow state classified above, evaluate `round_counter` as an independent blocking `fail` check across all four states. Scan visible non-`.partial` files in `<workdir>`, excluding `completion-report-v<M>.md`, `resolutions-v<M>.md`, and legacy `consolidated-v<M>.md`:

1. If no `completion-report-v*.md` exists and no `resolutions-v*.md` (or legacy `consolidated-v*.md`) exists with `version < M`, `round = 1`.
2. If `resolutions-v*.md` (or legacy `consolidated-v*.md`) files exist with `version < M` and **no** `completion-report-v*.md` exists, fail `round_counter` and ask the tech lead to confirm the round number (suggesting `distinct_versions_below_M + 1`).
3. Otherwise let `K_max` be the highest version integer among remaining `completion-report-v*.md` files:
   - If any `resolutions-v<K>.md` (or legacy `consolidated-v<K>.md`) exists with `K_max < K < M` and lacks a matching `completion-report-v<K>.md`, fail `round_counter` naming the orphan file and ask the tech lead how to recover.
   - Read the trailing `Round <round> Complete` at the end of the first matching line in `completion-report-v<K_max>.md`; if unreadable, empty, or missing that title pattern, fail `round_counter` naming `completion-report-v<K_max>.md`. Otherwise `round = <round> + 1`.

---

## 2. Manual Resolutions Completeness & Extract Rules (`check_resolutions.py`)

When `scripts/check_resolutions.py` is unavailable or returns `fail` / `needs_review`:

1. **Required sections (`structure_wellformed`):** Confirm top-level `## Findings for Tech Lead Resolution` and `## Open Questions` sections exist (optional numeric prefix `## 2. ` accepted), with no orphan `Approved:` or `Resolution:` lines before the first `### ` entry heading and no unclosed fenced code block (`unclosed_code_fence`). Headings, `---` separators, and `Approved:` / `Resolution:` lines inside CommonMark fenced code blocks (3+ leading `` ` `` or `~` with up to 3 leading spaces, where backtick info strings contain no `` ` ``, closed only by a line of at least as many matching fence characters) are ignored throughout section, entry, and pre-entry orphan scanning.
2. **Positional entry parsing:** Within each `### <ID> — <title>` entry:
   - **Header block:** Bold `**<Field>:** <value>` (or plain `Target:`, `Depends on:`, `Presents options:`, `Supersedes:`) lines before prose fields. Every Finding entry must carry a single non-blank valid `**Target:**` in the header block before prose or decision fields (rejecting blank, duplicate, or post-header `Target` lines outside `Notes:` and code fences; valid values are `plan`, `companion — <repo-relative-path>`, `plan, companion — <repo-relative-path>` — comma-separated paths when multiple — or `none (no-op)`).
   - **Prose block:** `**Summary:**`, `**Model positions:**`, `**Decision guidance:**`, `**Suggested fix:**` (optional on Tech-Lead-added `### ATL-<K>` entries).
   - **Trailing decision block:** `Approved:` (exactly once per Finding and Open Question) and `Resolution:` (exactly once per Finding; forbidden on Open Questions) MUST appear before `Notes:` or `Answer:`. Once `Notes:` or `Answer:` begins, collect every remaining line up to the next `---` separator or `### ` heading verbatim without re-matching `Approved:` or `Resolution:` inside multi-line prose.
3. **Rules 0–4:**
   - **Rule 0:** Every Finding and Open Question has `Approved: yes` (case-insensitive, whitespace-trimmed).
   - **Rule 1:** Every Finding has same-line `Resolution:` matching `ACCEPT`, `REJECT`, or `MODIFY` only.
   - **Rule 2:** Non-blank, non-HTML-comment `Notes:` required on every non-`REJECT` entry whose `**Target:**` is not `none (no-op)`, every `MODIFY` entry, and every `CONFLICTED` entry (any `Resolution:`). On `rule_2_companion_target_advisory` (`needs_review`), confirm backticked file paths on legacy entries lacking `**Target:**` carry explicit `Notes:`.
   - **Rule 3:** Every Open Question has non-blank, non-HTML-comment `Answer:`.
   - **Rule 4:** `Resolution: ACCEPT` on an entry carrying `**Presents options:**` fails; suggest one `MODIFY` rewrite naming an option from the entry's text.
4. **Manual `.resolutions-v<N>-extract.md` construction (when Python 3 is unavailable and Rules 0–4 above return `pass` or `needs_review`; on `fail` during `post_final_reopen`, pause per `SKILL.md §Phase 0 completion artifacts` item 2):**
   - Keep the document preamble before the first `## ` heading (HTML comments stripped), and strip `## Instructions` and `## Round Synthesis & Dismissed Findings`.
   - For each Finding, apply `live_dispositions` (`REJECT` or `NOOP`) and `live_answers` overrides:
     - Effective `applied (<ACCEPT|MODIFY>)`: keep `### <heading>`, `**Severity:**`, optional `**Supersedes:**`, `**Target:**`, `**Status:** applied (<res>)`, and effective `Notes:` (or `**Suggested fix:**` if `Notes:` is empty).
     - Effective `REJECT`, `declined-noop (<res>)` (`live_dispositions[ID] == "NOOP"`), or `no-op (<res>)` (`**Target:** none (no-op)`): keep the same header fields with `**Status:** REJECT`, `**Status:** declined-noop (<res>)`, or `**Status:** no-op (<res>)`, plus `**Summary:**`, `**Suggested fix:**`, non-blank on-disk `Notes:` (effective `Notes:` when `live_dispositions` is unset), and `**Decline reason:** <live_answers[ID]>` when `live_dispositions[ID]` is set.
   - Under `## Open Questions`: collapse `Answer: See <ID>` entries into one-line bullets under `Closed via finding pointers:` (`- <Q-ID> (<title>) → See <ID>`) and keep all other Open Questions in full with effective `Answer:`.
   - Keep `## Additional Tech Lead Input` (HTML comments stripped) when non-empty, and append `## Live Clarifications Applied This Round` when `live_answers` contains entries not in `live_dispositions`.

---

## 3. Manual Dependency Graph Validation (`check_dependencies.py`)

When `scripts/check_dependencies.py` is unavailable or fails:

1. Verify `## Findings for Tech Lead Resolution` exists and no two Finding entries share the same ID.
2. For each Finding carrying `**Depends on:**` (or `Depends on:`), split the value on commas `,`. Each comma-separated item must contain a single finding ID token (strip surrounding whitespace and backticks; multiple whitespace-separated tokens without a comma fail `structure_wellformed`).
3. Verify every prerequisite ID:
   - exists in `## Findings for Tech Lead Resolution` (`depends_on_present`);
   - does not carry `Resolution: REJECT` (`depends_on_not_rejected`);
   - introduces no directed cycle across the multi-edge dependency graph (`depends_on_acyclic`); and
   - does not transitively depend on any entry failing the checks above (`depends_on_dependency_not_skipped`).
4. Halt and ask the tech lead in session if any check fails.

---

## 4. Manual Context Budget, Report Validation & Session Stats

- **Context budget (`context_budget.py`):** Count whitespace-delimited words for each phase's single-recipient feed:
  - Phase 1: reviewed plan + (when `M > 1`: `.resolutions-v<M-1>-extract.md` when present on disk, plus `.diff-v<M-1>-to-v<M>.patch` when present on disk unless `--omit-diff` is active) + `review-general.md` + `review-mode-blue.md`.
  - Phase 2: Phase 1 base (swapping `review-mode-blue.md` for `review-red-purple-shared.md` + `review-mode-red.md`) + all `*-blue-v<M>.md`.
  - Phase 3: Phase 1 base (swapping `review-mode-blue.md` for `review-red-purple-shared.md` + `review-mode-purple.md`) + all `*-blue-v<M>.md` + all `*-red-v<M>.md`.
  - Phase 4: reviewed plan + (`resolutions-v<M-1>.md` when `M > 1` and present on disk) + all `*-{blue,red,purple}-v<M>.md` + `review-general.md` + `phase-4-orchestration.md` + `phase-4c-output-formats.md` + `completion-report-template.md` + top `<K>` (default `5`) `### ` entries of `review-history.md` when present on disk (or the full file if non-empty with no `### ` headings).
  - Verify all reference files above plus `mechanical-fallbacks.md` exist on disk. Emit the 10,000-word plan advisory before Phase 1 when `plan_words > 10,000`, and if upcoming phase `P` exceeds `80,000` words (ignoring later-phase estimates until their own launch boundary), apply `SKILL.md §Context budget`'s 80,000-word ceiling routing (halting to ask the tech lead, offering a manual diff-omitted recount where applicable, or requiring explicit Tech Lead confirmation before proceeding).
- **Completion report (`check_completion_report.py`):** Verify title line `✅ Consensus Review <workdir-name> Round <round> Complete`, `Date: YYYY-MM-DD`, parseable `## ` headings in exact `references/completion-report-template.md` order with no unknown `## ` sections (standard rounds require every template section except optional `Orchestrator Notes` and `Consensus Protocol Degraded Mode`, and omit `Session Statistics`; `--final-round` requires `Plan Reviewed`, `Resolutions Applied This Round (Phase 0)`, `Companion Files Changed`, `Session Statistics`, `File Listing`, and `Next Step`, keeps `Orchestrator Notes` and `Consensus Protocol Degraded Mode` optional, and omits Phase 1–4 dependent sections), no surviving template header scaffolding above the first `---`, literal `[...]` placeholder strings from `completion-report-template.md`, unsubstituted heading placeholders, or `<!--` comments, and no triple-backtick code fences.
- **Session stats (`session_stats.py`):** Verify `round_counter` passes, `<final-plan>` exists, and all counted files parse cleanly (exempting `missing_target`, `invalid_target`, `duplicate_target`, and `misplaced_target` errors on historical `Approved:`-format `resolutions-v*.md` files when `Approved:` and `Resolution:` parse cleanly; failing otherwise); then count visible non-dot, non-`.partial` files in `<workdir>` (excluding `completion-report-v<M>.md`), review files matching `*-{blue,red,purple}-v*.md`, total words, distinct `<model-slug>` prefixes, min/max plan version integers across `resolutions-v*.md` (and legacy `consolidated-v*.md`) plus versioned `<final-plan>` `M`, final plan words/lines, and `ACCEPT` / `MODIFY` / `REJECT` counts across Finding entries carrying `Approved: yes` on `Approved:`-format `resolutions-v*.md` files (or anchored `^Resolution:` lines in `## Findings for Tech Lead Resolution` outside `Notes:`, `Answer:`, and `> ` blockquotes on pre-cutover legacy files).
