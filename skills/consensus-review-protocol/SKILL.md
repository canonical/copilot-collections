---
name: consensus-review-protocol
description: >
  Orchestrates a multi-model consensus review of a plan file using three adversarial-collaborative
  phases: blue-team (constructive), red-team (adversarial attack), and purple-team (chaos
  engineering + arbitration). Spawns reviewer sub-agents for each configured AI model (default:
  newest GPT -sol, Gemini -carbon and Claude Opus), writes phase reviews to
  .github/consensus-review-protocol/<plan-name>/, then consolidates findings into a new hardened
  plan version. All output is planning prose — no code. Use when stress-testing an
  architecture plan, technical spec, project proposal, or design document before execution.
  Triggered by: "review my plan", "consensus review", "blue-red-purple review",
  "multi-model plan review", "stress-test this plan", "adversarial plan review",
  "go for another round", "next review iteration", "continue the review", "apply resolutions",
  "start round N", "run another consensus cycle".
compatibility: Optional helper scripts need python3; the skill works without them
metadata:
  author: "Loïc Gomez <loic.gomez@canonical.com>"
  version: "1.0"
  date: "2026-09-08 09:37 UTC"
---

# Consensus Plan Review

## Overview

Runs a structured 3-phase multi-model consensus review of a plan file. Each model independently
reviews in three escalating modes — constructive (blue), adversarial (red), and chaos +
arbitration (purple) — with each phase cross-reading the previous phase's outputs. Approved
resolutions from the preceding round are applied before review begins (`Phase 0`), so reviewers
evaluate the actual landed plan text alongside a compact diff and resolution extract.

---

## Core Protocol

### ⚠️ NEVER GUESS

**AI models must never guess, assume, or silently resolve ambiguity.** On any uncertain
decision, surface a `⚠️ QUESTION FOR TECH LEAD:` entry instead of proceeding on an assumption.
This binds sub-agent reviewers (see `references/review-general.md §General Requirements`) and
the orchestrator when parsing plan intent, classifying findings, or writing resolutions.

**Scope:** NEVER GUESS governs plan-content judgments — interpreting intent, classifying
severity, assessing feasibility, resolving ambiguous requirements, choosing between conflicting
recommendations, and any assertion about a codebase, system, or domain that cannot be verified
from the provided materials. It does not govern fully specified mechanical steps such as file
naming, version incrementing, model-slug derivation, and format validation, which execute per
their defined rules.

**Materiality:**

- Batch unverifiable references that share a system, component, or decision boundary into one
  question.
- Reserve questions for points specific to this implementation that would materially change a
  finding's severity, feasibility, scope, safety, security, data durability, or an execution
  decision if answered differently.
- Standard professional knowledge (well-known database patterns, standard authentication
  flows, common infrastructure) needs no question.
- Inline plan prose defining a component's behaviour counts as provided material.
- If more than a third of the plan's assertions are systemically unverifiable, raise one
  meta-question requesting supplementary context documents.

**The tech lead is the sole authority on all Resolutions.** Phase 4 prepares the round synthesis,
pre-fills evidence-backed recommendations, and writes the `resolutions-v<M>.md` template with
bare `Approved:` gates. The tech lead reviews each entry, edits as needed, and sets
`Approved: yes`. The next run's Phase 0 then executes those approved decisions.

### Plan Mode — Prose-First

**All reviews, resolution syntheses, and the new plan version must be written as planning prose.**

- ❌ No long code blocks or multi-line pseudo-code (except qualifying `Hardened Implementation`
  blocks per `references/review-general.md §Hardened Implementation Sections`)
- ✅ Findings expressed as prose descriptions of problems and recommendations
- ✅ Implementation details, interface names, function signatures, and brief inline references
  where they clarify a finding (e.g., "the `retry()` method in `client.go` must cap at 5
  attempts — currently unbounded")
- ✅ Short blocks labeled as normative specifications — slug derivation, version regex
  patterns, completeness criteria — where prose alone cannot be unambiguous

Outside qualifying `Hardened Implementation` blocks (or when uncertain whether implementation
specifics are warranted), a finding that seems to need a code block signals the plan lacks prose
detail; raise it as a `⚠️ QUESTION FOR TECH LEAD:`.

### Declarative by Default

**Mechanical content is structured. Explanatory content is prose. Rationale lives outside the
plan.** This binds all text Phase 0 applies and all text Phase 4 drafts.

- **Mechanical** — anything an executing agent must evaluate: thresholds, enumerated
  conditions, ordered steps, failure states, constraint lists, field requirements. Write these
  as numbered or bulleted lists, one condition per line, with concrete nouns rather than
  pronouns crossing a line boundary, and numeric thresholds rather than qualitative ones
  ("exceeds 80,000 words", never "approaches 80,000 words"). Prose compression of a mechanical
  rule is a regression even when it is shorter.
- **Explanatory** — what the protocol is for, who decides, how phases relate. Prose.
- **Rationale** — why a rule exists, what finding prompted it, what alternative was rejected.
  This does not belong in the plan at all; it belongs in `resolutions-v<N>.md` and
  `review-history.md`. Writing rationale into a normative rule creates surface area that the
  next round attacks.
- **Threshold derivations are not rationale.** A clause stating what makes a numeric threshold
  the value it is — "the threshold is three because at two, majority and consensus become the
  same test" — constrains future edits by naming what would have to change for the number to
  change. Keep it with the threshold.

**Style mirroring (normative):** Before authoring any new text — in Phase 0 when applying a
resolution, and in Phase 4 when drafting a template entry — sample the surrounding plan text's
register: declarative specification or narrative prose, `MUST`/`SHOULD` usage, bullets or
paragraphs, typical sentence length. Match it at the point of authoring.

### Tech Lead Is the Lead

**AI models are advisors. The tech lead is the decision-maker.** Models surface findings,
raise questions, and propose improvements. Only the tech lead approves resolutions, answers open
questions, and declares the plan sound and ready for execution.

### Iterative Protocol

This skill runs repeatedly on the latest plan version until the tech lead declares the plan
sound. On a first run it executes Setup → Blue → Red → Purple → Phase 4, then stops for the tech
lead to review and approve `resolutions-v<M>.md`. On subsequent runs Setup validates
`resolutions-v<N>.md`, Phase 0 applies its approved Finding decisions to write
`<plan-name>-v<M>.md` (`M = N + 1`), and Phases 1–4 review `<plan-name>-v<M>.md`.

**Unified `vM` Version-Indexing Rule (normative):**

Let `N` (`N >= 1`) be the input plan file's version (`1` when unversioned e.g. `plan.md`, or `<N>` from
`<plan-name>-v<N>.md`, supporting external initial versions `>= 1` such as `design-v6.md` where
`N = 6`; `-v0` suffixes are rejected at Setup). Let `M` (`reviewed_version`) be the active reviewed plan version for the round:
`M = N` on a fresh first run (`resolutions-v<N>.md` absent), and `M = N + 1` whenever Phase 0
runs (re-runs, post-final-round re-opens, and final rounds alike).

- **LOOKUP rule:** When starting on `<plan-name>-v<N>.md` (or unversioned `<plan-name>.md` with
  `N = 1`), Setup looks for `<workdir>/resolutions-v<N>.md` as the preceding resolutions file.
- **WRITE rule:** Every artifact produced by the round uses `v<M>`: Phase 0 (when applicable)
  writes `<plan-name>-v<M>.md`; Phases 1–3 write `<model-slug>-{blue,red,purple}-v<M>.md`;
  Phase 4 writes `resolutions-v<M>.md` and `completion-report-v<M>.md` (a final round writes
  `<plan-name>-v<M>.md` and `completion-report-v<M>.md`).
- **First-run exception (`M = N`):** When `resolutions-v<N>.md` is absent on a fresh first run,
  Phase 0 does not run; Phases 1–3 review the actual input plan path directly, and Phase 4
  writes `resolutions-v<N>.md` and `completion-report-v<N>.md`.
- **Versioned-sibling guard:** If the input plan is unversioned (`N = 1`) and `<plan-name>-v<K>`
  siblings exist in its directory without `<workdir>/resolutions-v1.md` provenance establishing
  the unversioned file as `v1`, halt and ask the tech lead which version it represents (see
  `references/mechanical-fallbacks.md §1`).

Do not pass older resolutions files; their decisions are already baked into the plan text.
**Phase 1–3 sub-agents never receive `review-history.md` or full `resolutions-v<N>.md`.**
**Phase 4 reads full `resolutions-v<N>.md` on disk (when `M = N + 1` on a re-run) and defaults
to the 5 most recent entries of `<workdir>/review-history.md`**, reading further back when a
cross-round citation needs it and recording any expanded read in the Completion Report.

**Review History archival (normative):** The plan carries no Review History entries at any
round. `.github/consensus-review-protocol/<plan-name>/review-history.md` is created from round 1
as a lightweight human changelog:

- **Header and entry boundaries:** On first creation, write `# Review History`, a one-line
  description naming the plan, and a `---` separator (containing no `### ` headings). Insert
  each new entry immediately after that first `---`. One entry runs from a `### ` heading to
  just before the next `### ` heading (or EOF) — this is what "5 most recent entries" counts.
- **Lightweight changelog entry format:**
  ```
  ### <reviewed-plan-file>.md — <ISO date>

  **Round R reviewing plan v<M>** | Input: ... | Output: ... | Models: ...
  **Key changes from v<N>:**
  - [concise bullet per key landed change, or "- None — first run" / "- None — unchanged re-open"]
  **Convergence:** [one-line status; note "(final round)" when applicable]
  ```
  Historical entries predating this format remain untouched.
- **Write timing and resume deduplication:** Insert the round's entry immediately after
  `resolutions-v<M>.md` is written and before `completion-report-v<M>.md` is written (in a Final
  Round, immediately after Phase 0). Before inserting, inspect the newest entry in
  `review-history.md`: if a matching `Round R` entry already exists from an interrupted run,
  reuse it without inserting a duplicate; if a conflicting `Round R` entry exists, stop and ask
  the tech lead.

**Soundness prerequisites:** Only the tech lead decides when the plan is sound and ready for
execution (automated Final Round outputs record finalization facts rather than a soundness
verdict). Standard-round Completion Reports report whether these review prerequisites are met:

- No model in any phase returned NO-GO, and all surviving Purple models returned GO (which resolves earlier Blue/Red CONDITIONAL GO blocking conditions once zero BLOCKERs survive below; any surviving Purple CONDITIONAL GO leaves conditions unresolved until applied in Phase 0)
- No findings classified as BLOCKER survive into the consolidated round findings

#### Convergence Controls

**Round counter and display (normative):** The current round number is the trailing round on the first
line ending with `"Round <round> Complete"` (written on the `"✅ Consensus Review <workdir-name>
Round <round> Complete"` title line) in the
highest-versioned `completion-report-v*.md` in `<workdir>` (excluding `completion-report-v<M>.md`
so re-checks never count themselves), plus one (`1` on a fresh workdir; completion reports are
never deleted). If any prior `resolutions-v<K>.md` (`K < M`) above the highest completion report
lacks a matching `completion-report-v<K>.md`, or the highest report lacks a matching title line,
`check_rerun_guard.py` fails `round_counter` and routes through `references/mechanical-fallbacks.md
§1`. Capture the round number at Setup and display:

- **First run (`M = N`):** `"Round R reviewing <input-plan> (vM); outputs: resolutions-vM, completion-report-vM."`
- **Re-run (`M = N + 1`):** `"Round R applying resolutions-vN → reviewing <plan-name>-vM; outputs: resolutions-vM, completion-report-vM."`
- **Post-final re-open (`M = N + 1`):** `"Round R re-opening <plan-name>-vN as <plan-name>-vM; outputs: resolutions-vM, completion-report-vM."`
- **Final round (`M = N + 1`):** `"Round R (final round) applying resolutions-vN → <plan-name>-vM, completion-report-vM."`

**Re-opening a finalized plan (normative):** When Setup classifies a run on finalized
`<plan-name>-v<N>.md` as `post_final_reopen` (`M = N + 1`, `round = last_round + 1`), Phase 0
writes `.phase-0-state-v<M>.json` (`"state": "post_final_reopen"`, transitioning `"status":
"in_progress"` → `"completed"`), copies `<plan-name>-v<N>.md` unchanged to `<plan-name>-v<M>.md`
(preserving `completion-report-v<N>.md` intact), writes `"No plan or
companion-file text changes in this round."` in `.diff-v<N>-to-v<M>.patch`, and by default writes
no `.resolutions` extract — unless the tech lead explicitly requests attaching a prior-version
`--extract` (materialized at `.resolutions-v<N>-extract.md` with `source_resolutions` recorded in
`.phase-0-state-v<M>.json`; `source_resolutions` supplies Phase
1–3 reviewer context only — because `resolutions-v<N>.md` is absent on `post_final_reopen`,
Phase 4 skips prior-round deduplication, oscillation, and ATL-backstop checks and reports the
BLOCKER delta as `n/a (post-final re-open)`).

**Convergence & arbitration rules:** There is no round limit; the BLOCKER delta against the
prior round (`resolutions-v<N>.md §Round Synthesis & Dismissed Findings`) is the convergence
signal. Oscillation detection (`⚠️ RECURRING FINDING`), `⚠️ REOPENED RESOLUTION`, Purple
arbitration, and `Unresolved CONFLICTED BLOCKERs` counting are defined normatively in
`references/phase-4-orchestration.md §§2–3`. GO / CONDITIONAL GO / NO-GO criteria live in
`references/review-general.md §Verdict-Criteria` (CONDITIONAL GO conditions state finding/Question
IDs where minted, or prose in Blue; vague conditions surface a `⚠️ QUESTION FOR TECH LEAD`).

**Final round (normative):** Triggered when the tech lead declares a final round in session
(e.g. "go for a final round", "last round", "wrap it up"). Runs Setup and Phase 0 only — Phases
1–4 are skipped:

1. **Conditional upfront notice:** Inspect `resolutions-v<N>.md` after Setup completeness and
   dependency checks pass. When `resolutions-v<N>.md` contains only reviewer-originated
   non-`CONFLICTED` `ACCEPT` or reviewer-originated `REJECT` findings (with zero primary-severity
   `BLOCKER` entries matching `**Severity:** BLOCKER`), Open Questions with `N/A`, `cancel`,
   `skip`, or `See <ID>`, and an empty `## Additional Tech Lead Input`, proceed directly to step 2
   without an upfront prompt. Pause upfront before writing **only** when `resolutions-v<N>.md`
   contains any primary-severity `BLOCKER` (`**Severity:** BLOCKER`), `MODIFY`, non-`REJECT`
   `CONFLICTED`, or `ATL-<K>` / `R<round>-ATL-INPUT-<K>` entry, a standalone substantive Open Question `Answer:`, or
   non-empty `## Additional Tech Lead Input` — explicitly flagging to the tech lead that (a) any
   non-`REJECT` primary-severity `BLOCKER`, `MODIFY`, non-`REJECT` `CONFLICTED`, or non-`REJECT`
   `ATL-<K>` or `R<round>-ATL-INPUT-<K>` entries will be finalized (applying plan/companion edits or recording
   `none (no-op)`) **without going through a consensus review cycle**, while any `REJECT`ed
   primary-severity `BLOCKER` or `REJECT`ed `ATL-<K>` / `R<round>-ATL-INPUT-<K>` entries will remain unapplied without
   re-review, and (b) any standalone Open Question `Answer:` or `## Additional Tech Lead Input`
   **will not be acted upon** in a Final Round, and asking whether to proceed with the Final Round
   as-is or run a normal review round instead (if the tech lead chooses a normal review round, run
   `§Setup` Step 5 `resolve_models.py` and Step 6 `check_rerun_guard.py` with `--model <name>…`,
   display the `Re-run` round banner, and proceed under `clean_rerun_start`).
2. Always mint `<plan-name>-v<M>.md` (`M = N + 1`), copying `<plan-name>-v<N>.md` unchanged when
   zero plan edits are pending. If `<plan-name>-v<M>.md` already exists, ask before overwriting.
3. Apply `resolutions-v<N>.md` via Phase 0 (per-item ambiguity/anchor stops remain active),
   write `<plan-name>-v<M>.md`, and mark `.phase-0-state-v<M>.json` `"status": "completed"`
   (skipping `.diff-v<N>-to-v<M>.patch` and `.resolutions-v<N>-extract.md`).
4. Write the Review History entry (`Models: none (final round)`) per §Review History archival,
   reusing an existing matching `Round R` entry on resume and recording what applied and any
   Phase 0 live overrides or failures.
5. If `completion-report-v<M>.md.partial` is already present, ask the tech lead before replacing
   or deleting it. On resume, if no `completion-report-v<M>.md.partial` file is present and
   `<workdir>/completion-report-v<M>.md` already exists and returns `pass` on
   `scripts/check_completion_report.py --json --final-round <workdir>/completion-report-v<M>.md`,
   reuse it without overwriting and proceed directly to displaying `completion-report-v<M>.md`
   and deleting `.phase-0-state-v<M>.json` (if an existing `completion-report-v<M>.md` does not
   return `pass`, ask the tech lead before replacing it).
   Otherwise run `scripts/session_stats.py <workdir> --plan <plan-name>-v<M>.md --json`, stage
   the filled report per `references/phase-4c-output-formats.md §Final Round Rules` to
   `<workdir>/completion-report-v<M>.md.partial`, validate with
   `scripts/check_completion_report.py --json --final-round <workdir>/completion-report-v<M>.md.partial`
   (rewriting failed or `needs_review` sections once when `result != "pass"`; if validation still
   does not return `pass`, halt and ask the tech lead while preserving `.partial` and
   `.phase-0-state-v<M>.json`), atomically rename `.partial` to
   `<workdir>/completion-report-v<M>.md`, display `completion-report-v<M>.md`, and delete
   `.phase-0-state-v<M>.json`.

---

## Default Configuration

| Parameter       | Default                                              |
|-----------------|------------------------------------------------------|
| Models          | Newest `gpt-<v>-sol`, `gemini-<v>-carbon`, `claude-opus-<v>` (Setup step 5) |
| Review dir      | `.github/consensus-review-protocol/<plan-name>/`     |
| New plan suffix | `-v<M>` (auto-incremented on Phase 0 runs)           |
| Min models      | 2 (3 recommended — see §Model-loss policy)           |

Custom model lists must produce distinct non-empty model slugs: fewer than 2 models or any duplicate/slug-colliding model IDs are rejected at Setup; exactly
2 models is accepted only when deliberately configured by the tech lead; 3 or more models is
recommended.

## Workflow

Run phases **in strict sequential order between phases**, running all model sub-agents **in
parallel within Phases 1, 2, and 3**. When the harness provides a session todo tracker, record
one todo per phase (`Setup`, `Phase 0` when applicable, `Phase 1`, `Phase 2`, `Phase 3`,
`Phase 4`); on-disk workdir artifacts remain the sole source of truth for state and recovery.

- **First run (`resolutions-v<N>.md` absent; `M = N`):**
  `[Setup] → [Phase 1: Blue] → [Phase 2: Red] → [Phase 3: Purple] → [Phase 4: Consolidation, Resolutions, Review History & Completion Report] → STOP`
- **Re-run (`resolutions-v<N>.md` approved; `M = N + 1`):**
  `[Setup: validate resolutions-vN] → [Phase 0: Apply Findings → write plan-vM, .diff-vN-to-vM.patch, .resolutions-vN-extract.md, .phase-0-state-vM.json] → [Phase 1: Blue] → [Phase 2: Red] → [Phase 3: Purple] → [Phase 4: Consolidation, Resolutions, Review History & Completion Report] → STOP`
- **Final round (`M = N + 1`):**
  `[Setup: validate resolutions-vN & conditional step 1 check] → [Phase 0: Apply Findings → write plan-vM] → [Write Review History & completion-report-vM (--final-round)] → STOP`

---

### Setup

**Deterministic helpers and JIT fallback gate (normative):** Run the Python 3 helpers in
`scripts/` (with `--json`) for mechanical checks. `pass` proceeds; whenever Python 3 is
unavailable or **any helper returns `needs_review` or `fail`, read
`references/mechanical-fallbacks.md` in full** before evaluating the fallback or routing recovery.
Empty well-formed sections and non-existent workdirs stay `pass`; missing required structures or
count mismatches return `fail`.

1. **Resolve the plan file.** Use the path given or clearly identifiable from the current
   conversation. Never search the repository to guess: halt with `⚠️ QUESTION FOR TECH LEAD:
   Which plan file should this review target? Provide the file path.`
2. **Extract `<plan-name>` and `<workdir>`:** Strip path, extension, and `-v<N>` suffix to form
   `<plan-name>`; default workdir is `.github/consensus-review-protocol/<plan-name>/`
   (cycle-start override allowed; mid-cycle relocation asks the tech lead per Step 6).
3. **Determine `<N>`:** Positive version integer (`N >= 1`) from `-v<N>` (rejecting `-v0`), or `1` when unversioned.
4. **Create `<workdir>` (once Step 6 permits writes):** Create `<workdir>` if absent once Step 6
   routes to a non-halting execution path (`**Plan:**` header collision checking
   runs at Step 6 via `check_rerun_guard.py`'s `workdir_collision` check, or manually via
   `references/mechanical-fallbacks.md §1` when Python 3 is unavailable). Concurrent execution
   (multiple orchestrators writing to the same workdir or overlapping companion targets
   simultaneously) is not supported.
5. **Resolve models (skipped in Final Rounds):** Confirm the model list (`scripts/resolve_models.py
   --json --available <harness model IDs>` for defaults: highest dot-component numeric version per
   family matching `gpt-<version>-sol`, `gemini-<version>-carbon`, and `claude-opus-<version>`
   with no suffix). If any family or configured alias fails to resolve unambiguously to a specific
   invocable model version, halt under NEVER GUESS with `⚠️ QUESTION FOR TECH LEAD: Cannot
   confidently resolve model '[name]' to a specific version. Please specify the exact model
   version to use.`
6. **Classify workflow state and derive slugs/round:** Run `scripts/check_rerun_guard.py --json
   <plan> --workdir <workdir> [--model <name>…]` (omitting `--model` in Final Rounds) to classify
   the run into exactly one state in priority order (`1. crash_recovery` → `2. post_final_reopen`
   → `3. clean_rerun_start` → `4. fresh_first_run`), check `workdir_collision`, and compute `M`
   (`reviewed_version`), `round`, and `<model-slug>`s:
   - On `needs_review` (`crash_recovery`, `workdir_collision`, or `versioned_sibling_guard`) or
     `fail`, read `references/mechanical-fallbacks.md §1` in full, verify or report present
     artifacts with timestamps without overwriting any file, and follow its routing with the
     tech lead.
   - On `post_final_reopen` (`M = N + 1`), if a Final Round was requested, halt without writing
     and report that no pending `resolutions-v<N>.md` exists to finalize; otherwise proceed per
     §Re-opening a finalized plan.
   - On `clean_rerun_start` (`M = N + 1`), run the Context check below, then Phase 0.
   - On `fresh_first_run` (`M = N`), if a Final Round was requested, halt without writing and
     report that no pending `resolutions-v<N>.md` exists to finalize; otherwise skip Phase 0 and
     proceed to Context budget + Phase 1.

> **⏱️ Setup Heads-up:** Setup and Phase 0 may pause interactively for dependency issues,
> Phase 0 target/decision clarifications, or the 80,000-word phase ceiling (checked before each
> phase as review files accumulate). Leave the session open while Phases 1–4 run.

> **📏 Context budget and 80,000-word ceiling (normative):** Run `scripts/context_budget.py
> --json [--omit-diff] <reviewed-plan> <workdir>` on the active reviewed plan
> (`<plan-name>-v<M>.md` after Phase 0 completes on `M = N + 1` runs, or the input plan path on
> a first run; pass `--omit-diff` whenever `"omit_diff_on_ceiling": true` is active) **before
> launching Phase 1 and re-run it before launching Phase 2, Phase 3, and Phase 4** once
> prior-phase `*-v<M>.md` review files are on disk (taking `Heaviest phase` for the Completion
> Report from the Phase 4 run).
>
> - **Plan size advisory (10,000 words):** If `plan_words > 10,000` before Phase 1, display `📏
>   Plan is approximately [X] words, above the ~10,000-word guidance in §Context budget;
>   consider splitting into standalone plan files with their own review cycles.` and continue
>   without waiting.
> - **80,000-word phase ceiling:** Never review one plan in partial sections. `.diff-v<N>-to-v<M>.patch`
>   is always written and kept intact on disk during a re-run. At each phase boundary (`P = 1,
>   2, 3, 4`), gate strictly on whether the upcoming phase exceeds **80,000 words**
>   (`phases["<P>"]["words"] > 80_000`, i.e., `<P>` in `phase_ceiling_80k.failed`; estimates for
>   other phases in `phase_ceiling_80k.failed` are informational until their own boundary, and
>   already-completed phases are not re-prompted). If the upcoming phase's single-recipient input
>   exceeds **80,000 words**, halt with `⚠️ QUESTION FOR TECH LEAD: Phase [P] input is
>   approximately [X] words, over the 80,000-word ceiling.` When the over-budget phase feed
>   includes `.diff-v<N>-to-v<M>.patch` (Phases 1–3 on a re-run/re-open; Phase 4 does not
>   consume `.diff`), offer omitting `.diff-v<N>-to-v<M>.patch` from the sub-agent prompt feed:
>   if chosen, re-run `scripts/context_budget.py --json --omit-diff <reviewed-plan> <workdir>`
>   to verify phase `P` fits `<= 80,000` words and persist `"omit_diff_on_ceiling": true` in
>   `.phase-0-state-v<M>.json` (leaving `.diff-v<N>-to-v<M>.patch` on disk). If phase `P` still
>   exceeds 80,000 words (or in Phase 4 / on a first run), advise splitting the plan into
>   standalone files or require explicit Tech Lead confirmation before proceeding.

**Context check — run on `clean_rerun_start` (including Final Rounds once Step 6 confirms `clean_rerun_start`) before Phase 0:**

1. **Resolutions completeness (`Rules 0–4`):** Run `scripts/check_resolutions.py --json
   <workdir>/resolutions-v<N>.md` (validation only — `--extract` runs at the end of Phase 0):
   - **Rule 0:** Every Finding in `## Findings for Tech Lead Resolution` and every entry in
     `## Open Questions` carries `Approved: yes`.
   - **Rule 1:** Every Finding carries same-line `Resolution: ACCEPT | REJECT | MODIFY`.
   - **Rule 2:** Non-blank, non-placeholder `Notes:` on every non-`REJECT` entry whose
     `**Target:**` is not `none (no-op)`, every `MODIFY` entry, and every `CONFLICTED` entry.
     Every Finding header carries one canonical `**Target:**` (`plan`, `companion —
     <repo-relative-path>`, `plan, companion — <repo-relative-path>` — comma-separated paths
     when multiple — or `none (no-op)`).
   - **Rule 3:** Non-blank, non-placeholder `Answer:` on every Open Question.
   - **Rule 4:** Entries carrying `**Presents options:**` never take `Resolution: ACCEPT` (offer
     one `MODIFY` rewrite naming an option from the entry's text on failure).
   - On `fail`, **stop immediately:** `"Resolutions file is incomplete. Please review the
     pre-filled recommendations, adjust any Resolution:, Notes:, or Answer: field as needed, set
     Approved: yes on every entry, and address the completeness failure(s) listed below in
     <workdir>/resolutions-v<N>.md before re-running."`
2. **Dependency check:** Run `scripts/check_dependencies.py --json <workdir>/resolutions-v<N>.md`
   (supporting single or comma-separated finding IDs in `**Depends on:**`). Halt and ask the
   tech lead in session if any prerequisite is absent, `REJECT`ed, cyclic, or transitively
   invalid.

---

### Phase 0: Apply Prior Approved Resolutions

**When and what it mutates (normative):** Runs on `clean_rerun_start`, `post_final_reopen`, and
`Final Rounds` (`M = N + 1`; skipped on `fresh_first_run`), always writing `<plan-name>-v<M>.md`
in the input plan's directory (copying `<plan-name>-v<N>.md` unchanged when zero plan edits
apply). **`resolutions-v<N>.md` is strictly immutable on disk.** Phase 0 mutates files **solely**
from `## Findings for Tech Lead Resolution` (regular Findings plus any Tech-Lead-added
`### ATL-<K> — <title>` entries carrying `**Target:**`, `Approved: yes`, `Resolution: ACCEPT |
MODIFY`, and `Notes:`). Neither `## Open Questions` nor `## Additional Tech Lead Input` is ever
applied in Phase 0 (on normal re-runs they pass unapplied via `.resolutions-v<N>-extract.md` to
Phases 1–3 for reviewer evaluation; in a Final Round `§Final round` step 1 flags that they will
not be acted upon).

**Pre-mutation checkpoint, settled-decision check, and companion snapshot (normative):**

1. Before mutating `<plan-name>-v<M>.md` or any companion file on disk, write
   `<workdir>/.phase-0-state-v<M>.json` with `"status": "in_progress"` and `"state":
   "clean_rerun_start" | "post_final_reopen" | "final_round"`, and snapshot every existing
   target companion file's Phase-0-start content in memory for `.diff-v<N>-to-v<M>.patch`
   generation (snapshotting any newly live-clarified companion target immediately on demand before
   editing it).
2. **Pre-mutation per-item settled-decision check:** Immediately before mutating disk for each
   actionable Finding (and checking Open Question `Answer:`s before `--extract` so an
   unanswered-question placeholder is caught), verify `Notes:` reads as a settled decision with
   resolvable target coordinates rather than an open question, unfilled bracket template, or
   unresolved choice — pausing in session if unresolved.

**Application order and `Depends on:` (normative):** Apply approved `## Findings for Tech Lead
Resolution` entries in this default category order, breaking ties by severity (`BLOCKER` →
`IMPORTANT` → `NICE-TO-HAVE`, followed by severity-less `ATL-<K>` entries) and ascending ID:

1. `ACCEPT` (plain findings, including direct `ATL-<K>` entries)
2. `MODIFY` (plain findings, including direct `ATL-<K>` entries)
3. `CONFLICTED` findings carrying a binding TL decision (any non-`REJECT` resolution)
4. Companion-file operations (`**Target:** companion — ...` and companion operations of
   `**Target:** plan, companion — ...`), queued from steps 1–3 unless an explicit `Depends on:`
   requires an earlier topological slot.

`**Depends on:**` accepts one or more comma-separated finding IDs and orders entries
topologically across all of steps 1–4: a prerequisite satisfies `Depends on:` only once **all**
of its required plan and companion operations reach a satisfying outcome (running any queued
companion operation of a prerequisite before its dependents). If any prerequisite failed or was overridden live in
session to `REJECT` or unapplied `no-op` (whereas `applied`, verified `already applied`, and
intentional `none (no-op)` outcomes satisfy the prerequisite), pause immediately on the dependent
finding and ask the tech lead in session before applying it.

**Execution spec, recorded `no-op`, and companion operations (normative):**

- **`Notes:` authority:** Read effective `Notes:` (live-over-disk when clarified in session) on
  every actionable `ACCEPT`, `MODIFY`, and `CONFLICTED` entry. Resolve plain-prose `Notes:`
  coordinates from `**Target:**`, `**Summary:**`, and `**Suggested fix:**` (and prior
  `resolutions-v<N>.md` context), pausing in session under NEVER GUESS only when genuinely
  ambiguous. `REJECT` entries are never applied. Write plan edits in planning prose (except
  approved `Hardened Implementation` blocks per `references/review-general.md §Hardened
  Implementation Sections`).
- **Recorded `no-op`:** An `ACCEPT` or `MODIFY` entry with `**Target:** none (no-op)` logs `<finding ID> <ACCEPT|MODIFY> → no plan change
  (recorded)` in Completion Report `## Resolutions Applied This Round (Phase 0)`, in
  `resolutions-v<M>.md §Phase 0 Outcomes & In-Session Input` (on standard rounds), and as
  `no-op (<ACCEPT|MODIFY>)` in `.resolutions-v<N>-extract.md` (on rounds that produce an extract).
- **Companion reference file operations:** Repo-root-relative paths resolving to the plan file
  itself are plan edits, never companion targets. Phase 0 **never deletes** pre-existing companion
  files. In step 4, execute in order:
  1. **Existence / explicit creation check:** For edits, confirm the target file exists. When
     `Notes:` explicitly directs creating a new companion file in an existing parent directory,
     skip (`"companion create: already applied — skipped"`) if already present with identical
     whitespace-normalized content, pause and ask the tech lead if present with differing
     content, or otherwise write the file, verify presence, and include its `--- /dev/null` /
     `+++ b/<path>` hunk in `.diff-v<N>-to-v<M>.patch` (on rounds that write
     `.diff-v<N>-to-v<M>.patch`).
  2. **Anchor check (edits):** Locate the quoted anchor (normalizing all whitespace runs,
     newlines, and indentation to a single space on both sides, case-sensitively); for an
     in-file text deletion, an absent anchor logs as already applied, and for a replacement edit
     where the quoted anchor is absent, if the replacement text is already present verbatim in the
     target section, log `"companion edit: already applied — skipped"` and continue (pausing on a
     missing anchor only when neither the anchor nor the target-section replacement is present).
  3. **Pre-write idempotency check (edits):** When the anchor is present and the target post-edit
     text is already present verbatim at the anchor, log `"companion edit: already applied —
     skipped"` and continue.
  4. **Apply the change.**
  5. **Post-write verification:** Re-read the file to confirm the change is present (or deleted
     text absent) and record `Verified: [path]`.

**Immediate interactive failure handling (normative — no silent skipping):** Whenever any
operation in steps 1–4 fails or is ambiguous (missing anchor, unsettled `Notes:`, missing
CONFLICTED Hardened-Implementation coordinates, unapplied prerequisite, or companion failure),
**pause immediately on that item and ask the tech lead in session** (if a disk write itself is
interrupted, preserve `.partial` output and stop):

- **Live clarification / anchor supplied:** Apply immediately, record in `live_answers`
  (`{ID: effective_text}`) inside `.phase-0-state-v<M>.json`, pass `--live-answer ID=TEXT` to
  `check_resolutions.py --extract` **on rounds that produce an extract**, and log in
  `resolutions-v<M>.md §Phase 0 Outcomes & In-Session Input` (on standard rounds) and
  `Completion Report §Orchestrator Notes`.
- **Live decline (`REJECT` or `no-op` in session):** Never edit `resolutions-v<N>.md` on disk. If
  earlier plan or companion operations for this same entry already mutated disk during Phase 0,
  revert only this entry's own landed mutations in those target files (including removing any
  companion file proven to have been newly created by this entry and untouched by other entries)
  while preserving all edits from other entries, and verify the reversion before recording the
  unapplied override (halting to reconcile with the tech lead if overlapping edits prevent a clean
  verified reversal).
  Record `live_dispositions` (`{ID: "REJECT" | "NOOP"}`) and the reason in `live_answers` inside
  `.phase-0-state-v<M>.json`, pass `--live-disposition ID=REJECT|NOOP` and `--live-answer
  ID=REASON` to `check_resolutions.py --extract` (on rounds that produce an extract), pause any
  `Depends on:` dependents, and log the override in `resolutions-v<M>.md §Phase 0 Outcomes &
  In-Session Input` (on standard rounds) and `Completion Report §Orchestrator Notes` as `"Live
  decline: [ID] — [REJECT|NOOP] — [reason]."` (including in Final Round reports whenever a live
  override occurs).

**Phase 0 completion artifacts (written atomically before Phase 1; item 1 skipped in Final Rounds; item 2 skipped in Final Rounds and on default `post_final_reopen`):**

1. **`.diff-v<N>-to-v<M>.patch`:** Full, never-truncated zero-context diff annotated with
   nearest preceding `^#` section headings (`"YAML frontmatter"` before the first heading) from
   `<input-plan>` (`v<N>`) to `<plan-name>-v<M>.md`, followed by pre/post zero-context hunks
   for each modified or newly created (`--- /dev/null` / `+++ b/<path>`) companion file — or
   `"No plan or companion-file text changes in this round."` when no file text changed. Treat
   `diff -U0` exit codes `0` and `1` as success (`>= 2` as error); Python `difflib.unified_diff(...,
   n=0)` with section-heading annotations is equally conforming. Always keep `.diff-v<N>-to-v<M>.patch`
   intact on disk until round-end cleanup.
2. **`.resolutions-v<N>-extract.md`:** Outcome-tiered extract written on `clean_rerun_start`
   (from `<workdir>/resolutions-v<N>.md`) and on `post_final_reopen` when `source_resolutions`
   was explicitly requested (from `<source_resolutions>` `resolutions-v<K>.md`, inspecting
   `<workdir>/completion-report-v<K+1>.md` (`## Resolutions Applied This Round (Phase 0)`,
   `## Orchestrator Notes`, and `## Next Step`) when present to pass any unambiguously recorded
   `--live-disposition` / `--live-answer` overrides — pausing to ask the tech lead under NEVER
   GUESS if `completion-report-v<K+1>.md` is absent or any override's `REJECT` vs. `NOOP` tier or
   text is ambiguous) via `scripts/check_resolutions.py <source-resolutions-path> --extract
   <workdir>/.resolutions-v<N>-extract.md [--live-answer ID=TEXT ...] [--live-disposition
   ID=REJECT|NOOP ...]` (written only on `pass` or `needs_review` — if `--extract` returns `fail`
   on `source_resolutions` during `post_final_reopen`, pause and ask the tech lead whether to
   proceed without `source_resolutions` by recording `"source_resolutions": null` in
   `.phase-0-state-v<M>.json` and omitting the `source_resolutions` prompt advisory, or abort;
   strips `## Instructions` and
   `## Round Synthesis & Dismissed Findings`; keeps `**Status:** applied (<res>)` + `Notes:` on
   applied findings, keeps full `Summary` + `Suggested fix` + `Notes:` (on-disk when
   `live_dispositions` is set, plus `**Decline reason:**` from `live_answers`; effective
   otherwise) on `REJECT`,
   `declined-noop`, and `no-op` findings, collapses `Answer: See <ID>` Open Questions into
   `Closed via finding pointers:`, keeps other Open Questions and `## Additional Tech Lead Input`
   in full, and appends `## Live Clarifications Applied This Round` for non-`live_dispositions`
   `live_answers` entries when applicable).
3. **`.phase-0-state-v<M>.json`:** Updated atomically from `"status": "in_progress"` to
   `"status": "completed"` once required Phase 0 outputs are on disk, recording `source_version`
   (`N`), `reviewed_version` (`M`), `source_resolutions`, `state`, `outcomes`, `live_answers`,
   `live_dispositions`, `modified_companions`, and optional `omit_diff_on_ceiling`.

All three dot-files live in `<workdir>`, are excluded from visible File Listing and
`session_stats.py`, and are deleted after the Completion Report is displayed.

---

### Sub-Agent Feed Rule & Phases 1–3

**Sub-Agent Feed Rule (normative):**

- **First run (`M = N`):** Pass the actual input plan path, role reference files below, and
  prior-phase `*-v<M>.md` reviews.
- **Re-run (`M = N + 1`):** Pass `<plan-name>-v<M>.md` (evaluated in full as a standalone plan,
  never diff-only), `.diff-v<N>-to-v<M>.patch` (unless `"omit_diff_on_ceiling": true` omitted it
  from the feed at the 80,000-word ceiling), `.resolutions-v<N>-extract.md` (when generated),
  role reference files below, and prior-phase `*-v<M>.md` reviews. **Never pass
  `review-history.md` or full `resolutions-v<N>.md` to sub-agents.**
- **Re-run prompt advisory (normative):** On `clean_rerun_start`, include:
  `"Note: Phase 0 has already applied the approved Finding decisions from resolutions-v<N>.md
  into <plan-name>-v<M>.md (applied only where marked **Status:** applied in
  .resolutions-v<N>-extract.md; **Status:** REJECT and **Status:** no-op are unapplied and
  closed, and **Status:** declined-noop was declined unapplied in Phase 0 and remains open;
  changes are shown in .diff-v<N>-to-v<M>.patch [or: diff omitted from feed at the 80,000-word
  ceiling]). Evaluate <plan-name>-v<M>.md in full as a standalone plan, verify that applied
  edits landed faithfully without regressions or contradictions, evaluate the plan against any
  answered Open Questions (raising findings only where the plan conflicts with or lacks what
  Answer: requires), analyze any ## Additional Tech Lead Input items, and obey
  references/review-general.md §CLOSED Findings."` On `post_final_reopen` when
  `source_resolutions` is attached, pass this full advisory instead: `"Note: <plan-name>-v<M>.md
  is an unchanged post-final re-open of <plan-name>-v<N>.md (as shown in
  .diff-v<N>-to-v<M>.patch [or: diff omitted from feed at the 80,000-word ceiling]);
  .resolutions-v<N>-extract.md (extracted from <source_resolutions>, incorporating any live
  overrides recorded in completion-report-v<K+1>.md when present) provides prior-cycle historical
  provenance rather than edits applied in this round's Phase 0. Evaluate <plan-name>-v<M>.md in full as a standalone plan:
  treat prior-cycle Open Question Answer:s and ## Additional Tech Lead Input in the extract as
  historical background rather than active current-round directives (do not promote them unless
  <plan-name>-v<M>.md itself is defective), and obey references/review-general.md §CLOSED
  Findings without suppressing any defect still present in <plan-name>-v<M>.md."`

#### Phase 1: Blue-Team Reviews

**Goal:** Independent constructive review — strengths, feasibility, internal coherence,
load-bearing assumptions, and clarifying questions.

Check `scripts/context_budget.py` per §Context budget before launching Phase 1. For each model
in parallel: feed per the Sub-Agent Feed Rule plus `references/review-general.md` and
`references/review-mode-blue.md §Blue-Team`, and save output to
`<workdir>/<model-slug>-blue-v<M>.md`. Wait until all successful Blue files are written.

#### Phase 2: Red-Team Reviews

**Goal:** Adversarial cross-review — attack the plan, find flaws, challenge blue-team optimism.

Re-run `scripts/context_budget.py` per §Context budget now that `*-blue-v<M>.md` files are on
disk. For each model in parallel: feed per the Sub-Agent Feed Rule plus all `*-blue-v<M>.md`
files, `references/review-general.md`, `references/review-red-purple-shared.md` (passing each
model's `<model-slug>` for `PLAN-<model-slug>-<TYPE><N>` finding IDs — never a model-less ID
prefix), and
`references/review-mode-red.md §Red-Team`, and save output to
`<workdir>/<model-slug>-red-v<M>.md`. Wait until all successful Red files are written.

#### Phase 3: Purple-Team Reviews

**Goal:** Chaos engineering + full arbitration — stress-test with failure scenarios and
arbitrate all prior-phase findings.

Re-run `scripts/context_budget.py` per §Context budget now that `*-red-v<M>.md` files are on
disk. For each model in parallel: feed per the Sub-Agent Feed Rule plus all `*-blue-v<M>.md` and
`*-red-v<M>.md` files, `references/review-general.md`, `references/review-red-purple-shared.md`
(passing each model's `<model-slug>` for `PLAN-<model-slug>-<TYPE><N>` finding IDs), and `references/review-mode-purple.md §Purple-Team`,
and save output to `<workdir>/<model-slug>-purple-v<M>.md`. Wait until all successful Purple files
are written.

**Sub-agent failure, voting thresholds, and Model-loss policy (normative across Phases 1–3):**

- **Failure & retries:** A sub-agent fails only if it errors, returns empty/unreadable output,
  or omits its required phase header (`# Blue-Team Review:`, `# Red-Team Review:`, `# Purple-Team
  Review:`) or `## Verdict:` line (`GO`, `CONDITIONAL GO`, or `NO-GO`). Elapsed time is never a
  failure signal. Retry a failed sub-agent up to twice (retaining `<workdir>/<model-slug>-<phase>-v<M>.md` on disk
  only when valid and removing any partial or failed current-phase output once retries are
  exhausted), recording all failures in the Completion Report.
- **Voting thresholds:** Purple severity changes require a majority (more than half) of
  successful Purple models (no-majority splits become `CONFLICTED` at the highest asserted
  severity per `references/phase-4-orchestration.md §3`); dismissal requires unanimous consensus
  of all successful Purple models (silence is not agreement).
- **Model-loss policy:** The threshold is three models because at two, majority and consensus
  become the same test:
  - **Configured `2`-model runs:** Proceed without halting when both models succeed (including
    `## Consensus Protocol Degraded Mode` in Phase 4); if fewer than two succeed after retries,
    halt in session and offer `swap model` or `abort` below.
  - **`3+`-model runs (`>= 3` survivors):** Proceed and record the loss (retiring any failed
    model from later phases, recorded as `FAILED` in the failing phase and `—` in unrun phases
    in `## Model Verdicts`).
  - **`3+`-model runs (`< 3` models):** Halt in session whenever a model failure in the current
    phase leaves fewer than three survivors, and before launching each subsequent phase whose
    active roster has two models after an earlier loss, asking the tech lead to choose:
    1. **Proceed with 2 models (for that phase only — offered only when `2` models remain, never
       on `< 2`):** retire any failed model from later phases while keeping its completed
       prior-phase files on disk (recording `FAILED` / `—` in `## Model Verdicts`, with no
       second halt at the end of an already-approved 2-model phase unless another model fails),
       and include `## Consensus Protocol Degraded Mode` in Phase 4.
    2. **Swap model:** propose an available replacement model per failed slot being replaced —
       with its `<model-slug>` distinct from all active and failed models in this round — for tech-lead confirmation (or use one named by the tech lead),
       keeping all completed prior-phase `*-v<M>.md` files intact, and run the replacement(s)
       from the current phase onward, re-checking the survivor count after replacement runs
       (keeping the replaced model's row with `FAILED` / `—` and adding the replacement model's row with `—` for earlier phases in `## Model Verdicts`, plus `## Consensus Protocol
       Degraded Mode` in Phase 4 if any earlier phase completed with only 2 models).
    3. **Abort.**

---

### Phase 4: Consolidation, Resolutions, Review History & Completion Report

**Mandatory Step 1 JIT read gate and budget check (normative):** On entering Phase 4, re-run
`scripts/context_budget.py` per §Context budget now that `*-purple-v<M>.md` files are on disk,
and **read `references/phase-4-orchestration.md`, `references/phase-4c-output-formats.md`, and
`references/completion-report-template.md` in full** (alongside `references/review-general.md`)
before synthesizing findings or writing any Phase 4 file.

Execute in order:

1. **Write `<workdir>/resolutions-v<M>.md`:** Following `references/phase-4-orchestration.md`
   and `references/phase-4c-output-formats.md §Resolutions Template Format`, run the Prose Editor
   pass, apply CLOSED-finding deduplication, oscillation detection, and Purple arbitration, and
   write `resolutions-v<M>.md` atomically via `.partial` + rename (preserving `.partial` if
   interrupted) containing `## Instructions`, `## Round Synthesis & Dismissed Findings` (`### `
   subheadings only, starting with `### Phase 0 Outcomes & In-Session Input`), `## Findings for
   Tech Lead Resolution`, `## Open Questions`, and an empty `## Additional Tech Lead Input` —
   with bare `Approved:` gates and zero HTML comments or bracket placeholders. If `resolutions-v<M>.md.partial`
   is already present on entering Step 1, ask the tech lead before replacing or deleting it. On an
   authorized Phase 4 resume, if no `resolutions-v<M>.md.partial` file is present and
   `resolutions-v<M>.md` already exists and passes `scripts/check_resolutions.py --json`'s
   `structure_wellformed`, `rule_1_resolution_valid`, `rule_2_notes_required`, and
   `rule_4_accept_vs_options` checks (ignoring unapproved `Rule 0` and NEVER-GUESS bare `Rule 3`)
   with the trailing `## Additional Tech Lead Input` heading present outside code fences, reuse
   `resolutions-v<M>.md` without overwriting unless the tech lead explicitly requests regeneration,
   and proceed to Step 2 (if any check fails on an existing `resolutions-v<M>.md`, ask the tech
   lead before replacing it).
2. **Insert `<workdir>/review-history.md` entry:** Insert the round's lightweight changelog
   entry per §Review History archival (reusing an existing matching `Round R` entry on resume).
3. **Write, validate, and display `<workdir>/completion-report-v<M>.md`:**
   - If `completion-report-v<M>.md.partial` is already present on entering Step 3, ask the tech
     lead before replacing or deleting it. On an authorized Phase 4 resume, if no
     `completion-report-v<M>.md.partial` file is present and `<workdir>/completion-report-v<M>.md`
     already exists and returns `pass` on `scripts/check_completion_report.py --json
     <workdir>/completion-report-v<M>.md`, reuse it without overwriting and proceed to display and
     dot-file cleanup below (if an existing report does not return `pass`, ask the tech lead
     before replacing it).
   - Otherwise fill `references/completion-report-template.md` (removing everything above the
     first `---`, HTML comments, bracketed instruction lines, inapplicable conditional sections,
     and unselected conditional messages; keeping section order unchanged) into
     `<workdir>/completion-report-v<M>.md.partial`, validate with
     `scripts/check_completion_report.py --json <workdir>/completion-report-v<M>.md.partial`
     (rewriting failed or `needs_review` sections once when `result != "pass"`; if validation
     still does not return `pass`, halt and ask the tech lead while preserving `.partial` and any
     Phase 0 dot-files), and atomically rename `.partial` to
     `<workdir>/completion-report-v<M>.md`.
   - Display `completion-report-v<M>.md` verbatim as rendered markdown, delete temporary Phase 0
     dot-files (`.diff-v<N>-to-v<M>.patch`, `.resolutions-v<N>-extract.md`,
     `.phase-0-state-v<M>.json`) from `<workdir>`, then **STOP**. Do not restate its contents.

---

## References

- `references/review-general.md` — Universal reviewer requirements (`NEVER GUESS`, `Codebase
  Verification`, `Hardened Implementation`, `Additional Tech Lead Input`, `CLOSED Findings`,
  `Handling Prior-Round Questions`, `Proportionality`, `Economy of Expression`) and
  `§Verdict-Criteria`. Read by all Phase 1–3 sub-agents and at Phase 4.
- `references/review-red-purple-shared.md` — `Finding ID Format` (`B`/`I`/`N`/`P`) and
  `Anti-Echo-Chamber Discipline` (including Blue promotion). Read by Phase 2 and Phase 3
  sub-agents only.
- `references/review-mode-blue.md` — Blue-Team role, tasks, and output format.
- `references/review-mode-red.md` — Red-Team role, tasks, severity classification, and output format.
- `references/review-mode-purple.md` — Purple-Team chaos scenarios, arbitration rules, and output format.
- `references/phase-4-orchestration.md` — Orchestrator-only Phase 4 synthesis, deduplication,
  oscillation, arbitration, and `resolutions-v<M>.md` authoring rules (read JIT at Phase 4).
- `references/phase-4c-output-formats.md` — Exact `resolutions-v<M>.md` structure and Final
  Round Completion Report rules (retained filename for path stability; read JIT at Phase 4 /
  Final Round).
- `references/completion-report-template.md` — Literal Completion Report template.
- `references/mechanical-fallbacks.md` — Manual fallback procedures and `crash_recovery` routing
  (read JIT when Python 3 is unavailable or any helper returns `needs_review` or `fail`).
- `scripts/` — Deterministic Python 3 (stdlib) helpers, invoked with `--json`:
  - `resolve_models.py --available <harness model IDs>` — Setup step 5 default model resolution.
  - `check_rerun_guard.py <plan> --workdir <workdir> [--model <name>…]` — stem, `N`, `M`, workflow
    state, round counter, slugs, and sibling guard.
  - `context_budget.py [--omit-diff] <reviewed-plan> <workdir>` — word counts, reference check,
    10K plan advisory, and 80K phase ceiling.
  - `check_resolutions.py <resolutions> [--extract <output> [--live-answer ID=TEXT ...]
    [--live-disposition ID=REJECT|NOOP ...]]` — Rules 0–4 and `.resolutions-v<N>-extract.md`
    generation.
  - `check_dependencies.py <resolutions>` — single and comma-separated `Depends on:` validation.
  - `check_completion_report.py <report> [--final-round]` — Completion Report conformance.
  - `session_stats.py <workdir> --plan <final plan>` — Final-Round session statistics.
