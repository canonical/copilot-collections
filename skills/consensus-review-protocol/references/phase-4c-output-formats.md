# Phase 4c Output Formats

*Read this file only when Phase 4c (or a Final Round report) is reached. It is not needed during Phases 1–3.*

---

## Resolutions Template Format

The `resolutions-v<M>.md` file is a **human-first decision document** generated with the exact structure below, featuring pre-filled orchestrator recommendations gated by bare `Approved:` lines and **zero HTML comments or bracket placeholders on any input slot**.

### 1. Document Header & Instructions

*   **Header:** Identify the plan name, reviewed version `v<M>`, date (ISO format), and round number. The H1 names the plan version `v<M>` the template is written *for*, matching the `**Plan:**` field (which names the actual input path on an unversioned first run).
*   **Instructions:** Write as a short declarative bulleted list covering exactly these topics, stated once here and never repeated per entry:
    - **Explicit per-entry approval (`Rule 0`).** Every Finding and Open Question entry is pre-filled with a recommended decision and concrete execution notes, gated by an empty `Approved:` line. The tech lead reviews each recommendation (editing `Resolution:`, `Notes:`, or `Answer:` as needed) and types `yes` after `Approved:` on every entry.
    - **The three resolutions (`Rule 1`).** What `ACCEPT`, `REJECT`, and `MODIFY` each mean (same-line keyword only).
    - **CONFLICTED and multi-option findings (`Rules 2 & 4`).** `CONFLICTED` entries require naming the adopted position in `Notes:`. Entries carrying `**Presents options:**` never take `ACCEPT` — keep `MODIFY` (or `REJECT`) and name the chosen option in `Notes:`.
    - **Write settled decisions.** `Notes:` and `Answer:` must read as settled decisions rather than open questions; any field that still reads as unresolved is raised directly with the tech lead in session at Setup.
    - **Execution coordinates live in `Notes:`.** Narrative fields (`Summary`, `Suggested fix`) state real-world behavior in plain prose; exact file paths, section headings, and target anchors live in `Notes:` and are read by `SKILL.md §Phase 0` on every actionable `ACCEPT`, `MODIFY`, and `CONFLICTED` entry.
    - **`**Depends on:** [finding ID]`** (optional, see §2). Where one finding's correct application requires another to land first, naming the dependency orders them topologically across Application-order steps 1–4, regardless of category or finding-ID order.

    **Scope constraint (normative):** describe only operations `SKILL.md §Phase 0` and `§Setup` actually define.

### 2. Findings for Tech Lead Resolution

List each `CONFIRMED` and `CONFLICTED` finding in priority order (`BLOCKER`s first — with `CONFLICTED BLOCKER`s at the very top of that tier — then `IMPORTANT`, then `NICE-TO-HAVE`), separated by `---` horizontal rules.

*   **Descriptive entry headings (normative):** Every Finding heading MUST take the form `### <ID> — <concise plain-English title>` (never a bare ID).
*   **Entry skeleton & mandatory visual blank-line spacing (normative):** Keep the compact header metadata fields grouped on consecutive lines at the top of the entry, and place **a blank line between every subsequent logical block**:
    1. **Metadata header block** (consecutive lines, each bolded):
       - `**Severity:**` — `BLOCKER` / `IMPORTANT` / `NICE-TO-HAVE`, plus the `CONFLICTED` split when models disagree.
       - `**Source:**` — originating model and finding ID(s), or `Tech lead` for TL-authored entries.
       - `**Target:**` — `plan`, `companion — <repo-relative-path>`, `plan, companion — <repo-relative-path>` (comma-separated paths when multiple), or `none (no-op)`. Read by Setup `Rule 2` and Phase 0.
       - `**Supersedes:** <ID>` — optional; strictly one finding ID on its own line when reopening or absorbing a prior finding (never include file paths here).
       - `**Depends on:** <ID>` — optional; single finding ID when execution order depends on another finding.
       - `**Presents options:** <labels>` — optional; written whenever labeled options appear in the entry (e.g. `**Presents options:** A, B`).
    2. *(blank line)* `**Summary:**` — plain-English explanation of the defect, evidence, and consequence if unfixed, written in short 3–4 sentence paragraphs separated by blank lines.
    3. *(blank line)* `**Model positions:**` — a single line when models agree (e.g. `"All three models — CONFIRMED IMPORTANT, no dissent"`); a bulleted list (one concise bullet per model or aligned model group) when they differ.
    4. *(blank line)* `**Decision guidance:**` — required on `CONFLICTED` and multi-option findings: state the core tension, option risks, and minority position neutrally, then state why the pre-filled recommendation in `Resolution:` and `Notes:` was chosen.
    5. *(blank line)* `**Suggested fix:**` — plain-English behavior change (or labeled option bullets), followed after a blank line by `*Risk:* <stated risk, or "None identified">` on its own paragraph.
    6. *(blank line)* **Plain tech-lead decision block** (unbolded, zero HTML comments or bracket placeholders):
       - `Approved:` — always emitted bare/empty; the tech lead types `yes`.
       - `Resolution: <ACCEPT | REJECT | MODIFY>` — pre-filled with the orchestrator's best-supported recommendation (`MODIFY` or `REJECT` whenever `**Presents options:**` is present).
       - `Notes:` — pre-filled with a complete, apply-ready execution specification (exact section headings, companion file paths, quoted anchors, and concrete operation, plus adopted option/position on multi-option or `CONFLICTED` entries; for CONFLICTED Hardened-Implementation entries, concrete `Chosen position: <model/option> | Target anchor: "<anchor>" | Change: <replace | insert after>`). Left bare only on non-`CONFLICTED` `REJECT` entries and `**Target:** none (no-op)` entries.
*   **Prose-first de-referencing & coordinate separation (normative):** `**Summary:**`, `**Decision guidance:**`, and `**Suggested fix:**` MUST explain *what* real behavior breaks, *why* it matters, and *what* behavior changes in self-contained plain prose — naming concepts in words rather than dumping inline chains of raw section numbers, TODO IDs, file paths, or flag expressions, and avoiding nested technical parentheticals. A reader must understand and decide the entry in one pass without opening the plan, codebase, or prior review files. Exact mechanical patch coordinates live in `Notes:`.
*   **Cross-round & ATL reference traceability (normative):** Summarize any cited prior-round finding in 1–2 plain sentences inline in prose so no external file needs opening, keep `**Supersedes:** <ID>` strictly to the single ID, and place repo-root-relative artifact paths (including links for ATL-sourced findings) inside `Notes:` (or `**Source:**` for `R<round>-ATL-INPUT-<M>`).

### 3. Open Questions

List `⚠️ QUESTION FOR TECH LEAD` entries raised across all phases, separated by `---` horizontal rules, with descriptive headings `### Q<K> — <concise plain-English title>`.

*   **`**Finding ID:**` field (normative):** Every **finding-originated** Open Question entry (`PHASE-0-SKIP` carry-forwards) MUST carry `**Finding ID:** <original finding ID>` on its own line above the question prose (plain `Finding ID:` is also accepted by `check_resolutions.py`). Locus-free questions omit it.
*   **Exclusions:** Do NOT include questions whose sole purpose is soliciting a soundness declaration or continuation-round selection — soundness is declared in session (`SKILL.md §Final round`).
*   **Decision block & `NEVER GUESS` carve-out (normative):** After a blank line, emit bare `Approved:` followed by `Answer:` with **zero HTML comments**:
    - If substantially identical in scope to a Finding in Section 2, append `*(Related finding: [ID] — this question is also addressed there.)*` to the question prose and pre-fill `Answer: See <ID>` (never suppress the question).
    - If evidence, codebase inspection, or model convergence supports a default answer, pre-fill `Answer: <recommended answer>`.
    - If the question is a pure domain, product, or policy choice with zero evidence supporting a default (`NEVER GUESS`), state in the question prose that tech-lead input is required and leave `Answer:` **bare/empty** alongside bare `Approved:`.

### 4. Additional Tech Lead Input

Include an HTML comment inviting remarks/corrections as a numbered list with a blank line between items.

### 5. Direct Companion File Edits Since Last Round

Plain italic format guidance (`*Format: file path, what changed, reason; leave blank or write "None" if none.*`) followed by a bare `Answer:` line (no `Approved:` line and no HTML comment on `Answer:`). Phase 0's own edits are listed in the Completion Report's §Companion Files Changed, never here.

---

## Completion Report Format

**Completion Report output format (normative):** `references/completion-report-template.md` is the literal report structure; `SKILL.md §Present to the tech lead` states how it is filled, validated, and displayed.

### Final Round Rules (normative)

In a final round, omit every section that depends on Phase 1–3 or 4a output (`Phase Outcomes`, `Findings This Round`, `Model Verdicts`, `Convergence Status`, `Token Cost`, `Sub-Agent Failures`), include the conditional `## Session Statistics` section, list Phase 0's output files and `completion-report-v<M>.md`, and replace the `## Next Step` instructions with either the sound declaration or — if anything failed or was deferred — a plain statement of what did not apply and why.

**Session statistics block (normative):** The final round's report carries `## Session Statistics`, measured on `<workdir>` before `completion-report-v<M>.md` itself is written (`scripts/session_stats.py <workdir> --plan <plan-name>-v<M>.md --json`, or counted manually when Python 3 is unavailable), reporting:

*   **Rounds** — the current round number, including the final round in progress, read from the title line of the highest-versioned `completion-report-v*.md` + 1 per `SKILL.md §Round counter and display`.
*   **Artifacts generated** — total visible workdir file count, and the review-file count.
*   **Total workdir size** in words.
*   **Model slugs used** — parsed from the `<model-slug>-` prefix of review filenames (`*-{blue,red,purple}-v*.md`), reported as a distinct-slug count with the caveat that alias-style names such as `claude-opus-latest` inflate it above distinct real models.
*   **Plan version span** — first to final.
*   **Final plan size** in words and lines.
*   **Tech-lead decision distribution** across the cycle — entry-scoped, case-insensitive `Rule 1`-normalised counts (`ACCEPT`, `MODIFY`, `REJECT`) across `resolutions-v*.md`, counting entries carrying `Approved: yes` on `Approved:`-format files and anchored `Resolution:` lines on pre-cutover legacy files so unapproved pre-filled templates are never counted as tech-lead decisions.

Findings by severity, the BLOCKER trend, and convergence history require semantic content reads of review/consolidated artifacts and remain out of scope.
