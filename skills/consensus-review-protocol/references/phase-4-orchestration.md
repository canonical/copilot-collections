# Phase 4 Orchestration & Synthesis Rules

*Read this file in full as Step 1 of Phase 4 (alongside `references/phase-4c-output-formats.md` and `references/completion-report-template.md`) before synthesizing reviews or writing `resolutions-v<M>.md`. Final Rounds skip Phase 4 and do not read this file.*

---

## 1. Orchestrator Inputs & Writing Discipline

At Phase 4, the orchestrator synthesizes:

- The reviewed plan (`<plan-name>-v<M>.md`, or the actual input plan path on a first run)
- Full `resolutions-v<N>.md` on disk (when present on a `clean_rerun_start`; absent on `fresh_first_run` and `post_final_reopen`, where `§2` prior-round deduplication/oscillation and the `§4` ATL backstop are skipped) and `.phase-0-state-v<M>.json`
- All Blue, Red, and Purple review files (`*-v<M>.md`) from this round
- The 5 most recent `### ` entries of `<workdir>/review-history.md` (expanding further back if a cross-round citation requires it — re-checking `scripts/context_budget.py --review-history-entries <K>` or the manual `references/mechanical-fallbacks.md §4` word count against the 80,000-word ceiling first — and noting any expanded read in `Completion Report §Context-Window Report`)
- `references/review-general.md` (`Proportionality` and `Economy of Expression`), plus the orchestrator-specific rules below:
  - **Human-readability carve-out for `resolutions-v<M>.md` (normative):** Because sub-agents read `.resolutions-v<N>-extract.md` rather than full `resolutions-v<M>.md`, `resolutions-v<M>.md` is a human-first decision document for the tech lead and is exempt from maximum token compression. Avoid filler and repetition, but prioritize single-pass human comprehension, visual blank-line spacing, and plain-English prose over minimum word count per `references/phase-4c-output-formats.md §Resolutions Template Format`.
  - **Exempt from compression:** Mandated verbatim strings (`⚠️ QUESTION FOR TECH LEAD`, `⚠️ RECURRING FINDING`, `⚠️ REOPENED RESOLUTION`, soundness notes), quoted target anchors, and required structural fields (`**Target:**`, `**Presents options:**`, `**Depends on:**`, `**Supersedes:**`, `Approved:`, `Resolution:`, `Notes:`, `Answer:`, and the CONFLICTED Hardened-Implementation `Chosen position: | Target anchor: | Change:` triple).
  - **Prose Editor pass (mandatory first step):** Scan all `*-v<M>.md` review files for multi-line code blocks and translate any code quoted or synthesized into `resolutions-v<M>.md` into planning prose — **except** inside a reviewer's dedicated `## Hardened Implementation` section, which is preserved as-is inside `**Suggested fix:**` with its heading demoted to `#### Hardened Implementation` (never `## ` or `### `; divergent `Hardened Implementation` blocks for the same finding become `CONFLICTED` with all versions presented). Never modify the sub-agent review files on disk.

---

## 2. CLOSED-Finding Deduplication & Oscillation Detection

When `resolutions-v<N>.md` is present on disk (`clean_rerun_start`, using effective Phase 0 outcomes from `.phase-0-state-v<M>.json`, including any `live_dispositions` overrides; skipped on `fresh_first_run` and `post_final_reopen`), check every candidate finding against prior entries:

1. **Effective `applied` (`ACCEPT` / `MODIFY`) or intentional `no-op` (`**Target:** none (no-op)`):**
   - If the finding substantially duplicates the closed issue (same plan section and same category of remediation) without new evidence or a landed-edit defect, suppress it from active findings and record it in `### Finding Cross-Reference & Dismissal Table` as `"Previously resolved — see [resolution ID]"`. Entries with `live_dispositions[ID] == "NOOP"` (`declined-noop`) were declined unapplied in session during Phase 0 and are **never** suppressed as `"Previously resolved"`.
   - **Reopened exception (`⚠️ REOPENED RESOLUTION`):** If the finding cites materially new evidence or demonstrates that Phase 0's edit was unfaithful to the tech lead's decision or introduced a regression or cross-section contradiction in `<plan-name>-v<M>.md`, present it as an active finding flagged `⚠️ REOPENED RESOLUTION` with `**Supersedes:** <closed-ID>`.
2. **Effective `REJECT` (`⚠️ RECURRING FINDING` — oscillation detection, normative):**
   - Never suppress a finding matching a prior `REJECT` (including an item overridden live to `REJECT` in Phase 0). Oscillation detection takes precedence over deduplication at any severity.
   - **Oscillation similarity rule (normative):** Two findings are substantially similar when **both** hold: (a) they identify the same section of the plan as the locus of the defect, and (b) they propose the same category of remediation (e.g. both add a guard clause, both clarify a definition). Title wording differences alone do not distinguish them.
   - Flag the active entry `⚠️ RECURRING FINDING` with `**Supersedes:** <prior-ID>` (scope is the loaded `resolutions-v<N>.md` only; if `resolutions-v<N>.md` carries the Tech Lead override `"Not a recurrence — treat as new finding"`, omit the recurrence flag).

---

## 3. Purple Arbitration, Severity Voting & Conflict Rules

Deduplicate formal findings from all finding-minting phases (Red-Team `B`/`I`/`N` findings and net-new Purple-Team `P` findings) under round-prefixed merged IDs (`R<round>-PLAN-MERGED-B1`, `R<round>-PLAN-MERGED-I1`, `R<round>-PLAN-MERGED-N1`, etc.). If any sub-agent minted an unrecognised finding class letter outside `{B, I, N, P}`, do not merge it — surface a `⚠️ QUESTION FOR TECH LEAD` naming the letter and finding.

Four rules govern arbitration across all successful Purple-Team models:

1. **Severity changes and `CONDITIONAL` rows:** Purple models may elevate or downgrade severity on chaos-engineering and cross-model evidence. An affirmative `CONDITIONAL` arbitration row votes to include the finding at its stated non-blocking severity (`IMPORTANT` or `NICE-TO-HAVE`), consolidating as `CONFIRMED` when all successful Purple models agree on both disposition and severity, and `CONFLICTED` whenever dispositions or severities split (using the majority severity when one commands more than half of successful Purple models). Where no severity commands a majority — whether models split evenly or too few addressed the finding (including a single-model net-new `P` finding) — classify the finding as `CONFLICTED` at the highest asserted severity (including any incoming Red severity) with all positions listed, never a plain `CONFIRMED` finding.
2. **Unanimous dismissal required:** `DISMISSED` requires **every** successful Purple model to affirmatively dismiss the finding; silence is non-agreement. Any contradicting position (`CONFIRMED`, `CONDITIONAL`, or a different severity) or silence makes the finding `CONFLICTED` instead.
3. **Unresolved CONFLICTED BLOCKERs count:** Count every `CONFLICTED` finding where **any** Purple model's position is `BLOCKER`, regardless of majority severity. Report `"Unresolved CONFLICTED BLOCKERs: N"` in `Completion Report §Convergence Status`, and when `N > 0` append verbatim to `§Soundness Status`: `"Note: N CONFLICTED finding(s) with at least one Purple BLOCKER vote await TL resolution — review before finalizing."`
4. **No extra review pass:** Red-phase disagreements are arbitrated by Purple; Purple-phase disagreements go directly to the tech lead as `CONFLICTED` entries in `resolutions-v<M>.md`.

---

## 4. Authoring `resolutions-v<M>.md`

Write `<workdir>/resolutions-v<M>.md` in a single pass per `references/phase-4c-output-formats.md §Resolutions Template Format`:

1. **`## Round Synthesis & Dismissed Findings` (immediately after `## Instructions`, using `### ` subheadings only so `check_resolutions.py --extract` strips the entire section automatically next round):**
   - `### Phase 0 Outcomes & In-Session Input` (on re-runs; write `"None — first run."` on first runs, or `"None — post-final re-open (no prior Finding decisions applied)."` on `post_final_reopen`): a 1-line summary of applied and recorded `no-op` IDs from `resolutions-v<N>.md`, plus full detail on any in-session clarifications (`live_answers`) and live `REJECT`/`no-op` overrides (`live_dispositions`) from `.phase-0-state-v<M>.json`.
   - `### Model Verdict Table`: Blue / Red / Purple verdict per model plus consolidated verdict.
   - `### Blue & Purple Alignment Summary`: concise 1–2 paragraph synthesis of Blue-Team alignment/assumptions and Purple-Team chaos/arbitration takeaways.
   - `### Finding Cross-Reference & Dismissal Table`: every merged ID (`R<round>-PLAN-MERGED-*` and any `R<round>-ATL-INPUT-*`), original sub-agent IDs, severity, status (`CONFIRMED`, `CONFLICTED`, `DISMISSED`, or `Previously resolved`), pointing active IDs to `## Findings for Tech Lead Resolution` below and stating a 1–2 sentence inline dismissal rationale for every `DISMISSED` or `Previously resolved` row.
2. **`## Findings for Tech Lead Resolution`:**
   - Include every `CONFIRMED` and `CONFLICTED` finding (`DISMISSED` and `Previously resolved` rows stay solely in `### Finding Cross-Reference & Dismissal Table` above).
   - **Producer disposition prohibition (normative):** Every minted `R<round>-PLAN-MERGED-*` and `R<round>-ATL-INPUT-*` ID MUST appear either as its own entry in `## Findings for Tech Lead Resolution` (with `Approved:` + `Resolution:`), as a `DISMISSED` / `Previously resolved` row in `### Finding Cross-Reference & Dismissal Table`, or absorbed via an entry-level `**Supersedes:** <ID>` line (naming strictly one ID on its own line; file paths belong in `Notes:`, never on `**Supersedes:**`). Never dispose of an ID inside another entry's prose.
   - **Decision guidance & pre-filled recommendations:** On every `CONFLICTED` or multi-option finding, write neutral `**Decision guidance:**` stating core tension, option `*Risk:*`s, and convergence/minority signals, then explain why the pre-filled `Resolution:` and `Notes:` recommendation was chosen. Write `**Presents options:** <labels>` in the header whenever labeled options exist (and pre-fill `Resolution: MODIFY` or `REJECT`, never `ACCEPT`, per Rule 4; omit `**Presents options:**` when models dispute only severity over one agreed remedy).
   - **Self-contained execution `Notes:` (normative):** Pre-fill concrete, self-contained `Notes:` naming target section headings, companion paths, quoted one-line normalized anchors, and the exact change operation (never bare `"Apply Suggested fix"` pointers, so `.resolutions-v<N>-extract.md` remains auditable even if `.diff` is omitted at the 80,000-word ceiling). When target coordinates are genuinely ambiguous, apply `NEVER GUESS` and raise an Open Question rather than guessing.
   - **Additional Tech Lead Input backstop (`R<round>-ATL-INPUT-<K>`):** When `resolutions-v<N>.md` contained plan-change directives in `## Additional Tech Lead Input`, verify every operative clause is covered by an active finding or `DISMISSED` row this round (past-tense informational/out-of-band remarks need no finding). If reviewers missed a directive (or matched a prior `REJECT`, which surfaces as `⚠️ RECURRING FINDING` with `**Supersedes:**`), mint a `CONFIRMED IMPORTANT` entry `R<round>-ATL-INPUT-<K>` carrying `**Source:** resolutions-v<N>.md §Additional Tech Lead Input, item <K> — not raised by any reviewer this round`.
3. **`## Open Questions`:**
   - For any `⚠️ QUESTION FOR TECH LEAD` substantially identical in scope to a Finding in `## Findings for Tech Lead Resolution`, append `*(Related finding: [ID] — this question is also addressed there.)*`, emit bare `Approved:`, and pre-fill `Answer: See <ID>` (never suppress the question). For decision-choice Open Questions with no corresponding Finding, synthesize cross-model rationale from Blue/Red reviews (or write `No cross-model rationale available for synthesis.`).
   - Pre-fill `Answer:` when session context, codebase evidence, or model convergence supports a recommendation; when a question is a pure domain, product, or policy choice with zero evidence supporting a default (`NEVER GUESS`), state in the question prose that tech-lead input is required and leave `Answer:` **bare/empty** alongside bare `Approved:`.
4. **`## Additional Tech Lead Input`:** Emit the `## Additional Tech Lead Input` heading completely empty (zero HTML comments, placeholders, or orchestrator-authored text).
