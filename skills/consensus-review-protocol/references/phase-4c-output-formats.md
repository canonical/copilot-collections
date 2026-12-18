# Phase 4 Output Formats

*Read this file only when Phase 4 (or a Final Round report) is reached. Filename `phase-4c-output-formats.md` is retained for path stability; it is not needed during Phases 1–3.*

---

## Resolutions Template Format

The `resolutions-v<M>.md` file is the **single round-synthesis and human-first decision document** generated with the exact structure below, featuring pre-filled orchestrator recommendations gated by bare `Approved:` lines and **zero HTML comments or bracket placeholders on any input slot**.

### 1. Document Header & Instructions

*   **Header:** Identify the plan name, reviewed version `v<M>`, date (ISO format), and round number. The H1 names the plan version `v<M>` the template is written *for*, matching the `**Plan:**` field (which names the actual input path on an unversioned first run).
*   **Instructions:** Write as a short declarative bulleted list covering exactly these topics, stated once here and never repeated per entry:
    - **Explicit per-entry approval (`Rule 0`).** Every Finding and Open Question entry is pre-filled where evidence supports a recommendation (leaving `Answer:` bare when `NEVER GUESS` requires tech-lead input and `Notes:` bare only on non-`CONFLICTED` `REJECT` entries and non-`CONFLICTED` `ACCEPT` entries with `**Target:** none (no-op)`), gated by an empty `Approved:` line. The tech lead reviews each entry (supplying any bare `Answer:` and editing `Resolution:`, `Notes:`, or `Answer:` as needed) and types `yes` after `Approved:` on every entry.
    - **The three resolutions (`Rule 1`).** What `ACCEPT`, `REJECT`, and `MODIFY` each mean (same-line keyword only).
    - **CONFLICTED and multi-option findings (`Rules 2 & 4`).** `CONFLICTED` entries require naming the adopted position in `Notes:`. Entries carrying `**Presents options:**` never take `ACCEPT` — keep `MODIFY` (or `REJECT`) and name the chosen option in `Notes:`.
    - **Write settled decisions.** `Notes:` and `Answer:` must read as settled decisions rather than open questions; any field that still reads as unresolved pauses interactively with the tech lead in session during `Phase 0`.
    - **Execution coordinates live in `Notes:`.** Narrative fields (`Summary`, `Suggested fix`) state real-world behavior in plain prose; exact file paths, section headings, quoted anchors, and self-contained change operations live in `Notes:` and are executed by `SKILL.md §Phase 0` on every actionable `ACCEPT`, `MODIFY`, and `CONFLICTED` entry (when changing an `ACCEPT` or `MODIFY` entry to make no file edit, set `**Target:** none (no-op)`).
    - **`**Depends on:** [finding ID, ...]`** (optional, see §3). Where one finding's correct application requires one or more prerequisites to land first, naming the prerequisite ID(s) (comma-separated when multiple) orders them topologically across Application-order steps 1–4.
    - **Adding Tech Lead items — immediate Phase 0 apply vs. full CRP review:**
      - **Immediate application in Phase 0 (skipping pre-apply review):** append a `### ATL-<K> — <title>` entry under `## Findings for Tech Lead Resolution` with `**Target:** plan | companion — <path> | none (no-op)`, `Approved: yes`, `Resolution: ACCEPT`, and `Notes: <concrete change>`.
      - **Full Blue/Red/Purple review first (or informational remarks):** write numbered or bulleted items under `## Additional Tech Lead Input` at the bottom of the file so reviewers analyze them and surface formal findings next round (or treat past-tense out-of-band notes as context).

    **Scope constraint (normative):** describe only operations `SKILL.md §Phase 0` and `§Setup` actually define.

### 2. Round Synthesis & Dismissed Findings

Immediately after `## Instructions`, write `## Round Synthesis & Dismissed Findings` using **`### ` subheadings only** (never `## `, so `check_resolutions.py --extract` strips this entire section automatically on the next round):

1. `### Phase 0 Outcomes & In-Session Input`: On re-runs, write a 1-line summary of applied and recorded `no-op` Finding IDs from `resolutions-v<N>.md`, plus full detail on any in-session clarifications (`live_answers`) and live `REJECT` / `no-op` overrides (`live_dispositions`) from `.phase-0-state-v<M>.json` (on first runs, write `"None — first run."`; on `post_final_reopen`, write `"None — post-final re-open (no prior Finding decisions applied)."`).
2. `### Model Verdict Table`: Markdown table of `Blue`, `Red`, and `Purple` verdicts per model (matching Completion Report `## Model Verdicts` rows, including any `FAILED / —` and replacement rows) plus a one-line consolidated verdict.
3. `### Blue & Purple Alignment Summary`: Concise 1–2 paragraph synthesis of Blue-Team alignment/assumptions and Purple-Team chaos/arbitration takeaways.
4. `### Finding Cross-Reference & Dismissal Table`: Markdown table (`Merged ID | Sub-Agent IDs | Title | Severity | Status / Dismissal Rationale`) accounting for every merged ID minted this round — pointing active `CONFIRMED` and `CONFLICTED` IDs to `## Findings for Tech Lead Resolution` below, and stating a 1–2 sentence inline rationale for every `DISMISSED` or `Previously resolved` row.

### 3. Findings for Tech Lead Resolution

List each `CONFIRMED` and `CONFLICTED` finding in priority order (`BLOCKER`s first — with `CONFLICTED BLOCKER`s at the very top of that tier — then `IMPORTANT`, then `NICE-TO-HAVE`), separated by `---` horizontal rules.

*   **Descriptive entry headings (normative):** Every Finding heading MUST take the form `### <ID> — <concise plain-English title>` (never a bare ID; Tech-Lead-added direct entries use `### ATL-<K> — <title>` and require only `**Target:**`, `Approved:`, `Resolution:`, and `Notes:`).
*   **Entry skeleton & mandatory visual blank-line spacing (normative):** Keep the compact header metadata fields grouped on consecutive lines at the top of the entry, and place **a blank line between every subsequent logical block**:
    1. **Metadata header block** (consecutive lines, each bolded):
       - `**Severity:**` — `BLOCKER` / `IMPORTANT` / `NICE-TO-HAVE`, plus the `CONFLICTED` split when models disagree.
       - `**Source:**` — originating model and finding ID(s), or `Tech lead` for TL-authored entries.
       - `**Target:**` — `plan`, `companion — <repo-relative-path>`, `plan, companion — <repo-relative-path>` (comma-separated paths when multiple), or `none (no-op)`. Read by Setup `Rule 2` and Phase 0.
       - `**Supersedes:** <ID>` — optional; strictly one finding ID on its own line when reopening or absorbing a prior finding (never include file paths here).
       - `**Depends on:** <ID[, ID2, ...]>` — optional; one or more comma-separated finding IDs when execution order depends on prerequisites.
       - `**Presents options:** <labels>` — optional; written whenever labeled options appear in the entry (e.g. `**Presents options:** A, B`).
    2. *(blank line)* `**Summary:**` — plain-English explanation of the defect, evidence, and consequence if unfixed, written in short 3–4 sentence paragraphs separated by blank lines.
    3. *(blank line)* `**Model positions:**` — a single line when models agree (e.g. `"All three models — CONFIRMED IMPORTANT, no dissent"`); a bulleted list (one concise bullet per model or aligned model group) when they differ.
    4. *(blank line)* `**Decision guidance:**` — required on `CONFLICTED` and multi-option findings: state the core tension, option risks, and minority position neutrally, then state why the pre-filled recommendation in `Resolution:` and `Notes:` was chosen.
    5. *(blank line)* `**Suggested fix:**` — plain-English behavior change (or labeled option bullets; if a reviewer's `Hardened Implementation` block is preserved, demote its heading to `#### Hardened Implementation`, never `## ` or `### `), followed after a blank line by `*Risk:* <stated risk, or "None identified">` on its own paragraph.
    6. *(blank line)* **Plain tech-lead decision block** (unbolded, zero HTML comments or bracket placeholders):
       - `Approved:` — always emitted bare/empty; the tech lead types `yes`.
       - `Resolution: <ACCEPT | REJECT | MODIFY>` — pre-filled with the orchestrator's best-supported recommendation (`MODIFY` or `REJECT` whenever `**Presents options:**` is present).
       - `Notes:` — pre-filled with a complete, self-contained, apply-ready execution specification stating the concrete change operation, exact section headings, companion file paths (noting companion file creation explicitly when creating a new file), and quoted one-line normalized anchors (never bare `"Apply Suggested fix"` pointers, so `.resolutions-v<N>-extract.md` stays auditable even if `.diff` is omitted at the 80,000-word ceiling; for CONFLICTED Hardened-Implementation entries, concrete `Chosen position: <model/option> | Target anchor: "<anchor>" | Change: <replace | insert after>`). Left bare only on non-`CONFLICTED` `REJECT` entries and non-`CONFLICTED` `ACCEPT` entries with `**Target:** none (no-op)`.
*   **Prose-first de-referencing & coordinate separation (normative):** `**Summary:**`, `**Decision guidance:**`, and `**Suggested fix:**` MUST explain *what* real behavior breaks, *why* it matters, and *what* behavior changes in self-contained plain prose — naming concepts in words rather than dumping inline chains of raw section numbers, TODO IDs, file paths, or flag expressions, and avoiding nested technical parentheticals. A reader must understand and decide the entry in one pass without opening the plan, codebase, or prior review files. Exact mechanical patch coordinates live in `Notes:`.
*   **Cross-round & ATL reference traceability (normative):** Summarize any cited prior-round finding in 1–2 plain sentences inline in prose so no external file needs opening, keep `**Supersedes:** <ID>` strictly to the single ID, and place repo-root-relative artifact paths (including links for ATL-sourced findings) inside `Notes:` (or `**Source:**` for `R<round>-ATL-INPUT-<K>`).

### 4. Open Questions

List `⚠️ QUESTION FOR TECH LEAD` entries raised across all phases, separated by `---` horizontal rules, with descriptive headings `### Q<K> — <concise plain-English title>`.

*   **Exclusions:** Do NOT include questions whose sole purpose is soliciting a soundness decision or continuation-round selection — continuation and finalization are chosen in session (`SKILL.md §Tech Lead Is the Lead` and `§Final round`).
*   **Decision block & `NEVER GUESS` carve-out (normative):** After a blank line, emit bare `Approved:` followed by `Answer:` with **zero HTML comments**:
    - If substantially identical in scope to a Finding in `## Findings for Tech Lead Resolution`, append `*(Related finding: [ID] — this question is also addressed there.)*` to the question prose and pre-fill `Answer: See <ID>` (never suppress the question).
    - If evidence, codebase inspection, or model convergence supports a default answer, pre-fill `Answer: <recommended answer>`.
    - If the question is a pure domain, product, or policy choice with zero evidence supporting a default (`NEVER GUESS`), state in the question prose that tech-lead input is required and leave `Answer:` **bare/empty** alongside bare `Approved:`.

### 5. Additional Tech Lead Input

Emit `## Additional Tech Lead Input` completely empty (zero HTML comments, placeholders, or orchestrator-authored text — any content here is authored solely by the tech lead for review-first analysis or informational context).

---

## Completion Report Format

**Completion Report output format (normative):** `references/completion-report-template.md` is the literal report structure; `SKILL.md §Phase 4` states how it is filled, validated, and displayed.

### Final Round Rules (normative)

In a final round, omit every section that depends on Phase 1–4 review output (`Phase Outcomes`, `Findings This Round`, `Model Verdicts`, `Convergence Status`, `Soundness Status`, `Context-Window Report`, `Token Cost`, `Sub-Agent Failures`), include the conditional `## Session Statistics` section, list Phase 0's output files and `completion-report-v<M>.md`, and replace the `## Next Step` instructions with a factual statement that the final round completed and `<plan-name>-v<M>.md` is finalized (noting any unapplied Phase 0 live overrides recorded in `## Orchestrator Notes` when applicable, and stating that re-running this skill on `<plan-name>-v<M>.md` re-opens review) without emitting an automated soundness verdict.

**Session statistics block (normative):** The final round's report carries `## Session Statistics`, measured on `<workdir>` before `completion-report-v<M>.md` itself is written (`scripts/session_stats.py <workdir> --plan <plan-name>-v<M>.md --json`, or counted manually when Python 3 is unavailable), reporting:

*   **Rounds** — the current round number, including the final round in progress, read from the title line of the highest-versioned `completion-report-v*.md` + 1 per `SKILL.md §Round counter and display`.
*   **Artifacts generated** — total visible workdir file count, and the review-file count.
*   **Total workdir size** in words.
*   **Model slugs used** — parsed from the `<model-slug>-` prefix of review filenames (`*-{blue,red,purple}-v*.md`), reported as a distinct-slug count with the caveat that alias-style names such as `claude-opus-latest` inflate it above distinct real models.
*   **Plan version span** — first to final.
*   **Final plan size** in words and lines.
*   **Tech-lead decision distribution** across the cycle — entry-scoped, case-insensitive `Rule 1`-normalised counts (`ACCEPT`, `MODIFY`, `REJECT`) across `resolutions-v*.md`, counting entries carrying `Approved: yes` on `Approved:`-format files and anchored `Resolution:` lines on pre-cutover legacy files so unapproved pre-filled templates are never counted as tech-lead decisions.

Findings by severity, the BLOCKER trend, and convergence history require semantic content reads of review/consolidated artifacts and remain out of scope.
