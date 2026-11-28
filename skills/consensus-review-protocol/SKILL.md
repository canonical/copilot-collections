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

**The tech lead is the sole authority on all Resolutions.** Phase 4c prepares the information,
pre-fills evidence-backed recommendations, and writes the `resolutions-v<M>.md` template with
bare `Approved:` gates. The tech lead reviews each entry, edits as needed, and sets
`Approved: yes`. The next run's Phase 0 then executes those approved decisions.

### Plan Mode — Prose-First

**All reviews, consolidated documents, and the new plan version must be written as planning
prose.**

- ❌ No long code blocks or multi-line pseudo-code
- ✅ Findings expressed as prose descriptions of problems and recommendations
- ✅ Implementation details, interface names, function signatures and brief inline references
  where they clarify a finding (e.g., "the `retry()` method in `client.go` must cap at 5
  attempts — currently unbounded")
- ✅ Short blocks labeled as normative specifications — slug derivation, version regex
  patterns, completeness criteria — where prose alone cannot be unambiguous

A finding that seems to need a code block signals the plan lacks prose detail; raise it as a
`⚠️ QUESTION FOR TECH LEAD:`.

### Declarative by Default

**Mechanical content is structured. Explanatory content is prose. Rationale lives outside the
plan.** This binds all text Phase 0 applies and all text Phase 4c drafts.

- **Mechanical** — anything an executing agent must evaluate: thresholds, enumerated
  conditions, ordered steps, failure states, constraint lists, field requirements. Write these
  as numbered or bulleted lists, one condition per line, with concrete nouns rather than
  pronouns crossing a line boundary, and numeric thresholds rather than qualitative ones
  ("exceeds 80,000 words", never "approaches 80,000 words"). Prose compression of a mechanical
  rule is a regression even when it is shorter.
- **Explanatory** — what the protocol is for, who decides, how phases relate. Prose.
- **Rationale** — why a rule exists, what finding prompted it, what alternative was rejected.
  This does not belong in the plan at all. It belongs in `resolutions-v<N>.md` and
  `review-history.md`, which are the durable record and are already read by the orchestrator.
  Writing rationale into a normative rule creates surface area that the next round attacks.
- **Threshold derivations are not rationale.** A clause stating what makes a numeric threshold
  the value it is — "the threshold is three because at two, majority and consensus become the
  same test" — constrains future edits by naming what would have to change for the number to
  change. Keep it with the threshold.

**Style mirroring (normative):** Before authoring any new text — in Phase 0 when applying a
resolution, and in Phase 4c when drafting a template entry — sample the surrounding plan text's
register: declarative specification or narrative prose, `MUST`/`SHOULD` usage, bullets or
paragraphs, typical sentence length. Match it. Sampling happens at the point of authoring, not
once at Setup, so it needs no state carried across phases and reflects the section actually
being edited. A plan written as a declarative specification stays one; the orchestrator does
not migrate it toward narrative because narrative reads more naturally.

### Tech Lead Is the Lead

**AI models are advisors. The tech lead is the decision-maker.** Models surface findings,
raise questions and propose improvements. Only the tech lead approves resolutions, answers open
questions, and declares the plan sound and ready for execution.

### Iterative Protocol

This skill runs repeatedly on the latest plan version until the tech lead declares the plan
sound. On a first run it executes Setup → Blue → Red → Purple → Phase 4a → Phase 4c, then stops
for the tech lead to review and approve `resolutions-v<M>.md`. On subsequent runs Setup
validates `resolutions-v<N>.md`, Phase 0 applies its approved decisions to write
`<plan-name>-v<M>.md` (`M = N + 1`), and Phases 1–4 review `<plan-name>-v<M>.md`. See
§Workflow for all three forms.

**Unified `vM` Version-Indexing Rule (normative):**

Let `N` be the input plan file's version (`1` when unversioned e.g. `plan.md`, or `<N>` from
`<plan-name>-v<N>.md`, supporting external initial versions such as `design-v6.md` where
`N = 6`). Let `M` (`reviewed_version`) be the active reviewed plan version for the round:
`M = N` on a fresh first run (no `resolutions-v<N>.md`), and `M = N + 1` whenever Phase 0 runs
(re-runs, post-final-round re-opens, and final rounds alike).

> **LOOKUP rule:** When starting a run on `<plan-name>-v<N>.md` (or unversioned `<plan-name>.md`
> with `N = 1`), Setup looks for `<workdir>/resolutions-v<N>.md` as the immediately preceding
> resolutions context.
>
> **WRITE rule:** Every artifact produced by the round uses `v<M>`: Phase 0 (when applicable)
> writes `<plan-name>-v<M>.md`; Phases 1–3 write `<model-slug>-{blue,red,purple}-v<M>.md`;
> Phase 4a writes `consolidated-v<M>.md`; Phase 4c writes `resolutions-v<M>.md` and
> `completion-report-v<M>.md` (a final round writes `<plan-name>-v<M>.md` and
> `completion-report-v<M>.md`).
>
> **First-run exception:** When `resolutions-v<N>.md` does not exist (and the workdir is in the
> fresh-first-run state), `M = N`. Phase 0 does not run and writes no dummy plan copy; Phases
> 1–3 review the actual input plan path (e.g. `plan.md` when `N = 1`, or `design-v6.md` when
> `N = 6`), and Phase 4 writes `consolidated-v<N>.md`, `resolutions-v<N>.md`, and
> `completion-report-v<N>.md`.
>
> **Versioned-sibling guard:** Before treating an unversioned file (e.g. `plan.md`) as `v1`,
> check the plan file's directory for `<plan-name>-v<K>.md` siblings. Exempt the unversioned
> file when `<workdir>` provenance (`resolutions-v1.md` or a matching normalized `**Plan:**`
> header in `consolidated-v1.md`) already establishes that unversioned path as `v1` (such as
> Round 2 on `plan.md` or crash recovery after Phase 0 wrote `plan-v2.md`). Otherwise, if any
> versioned sibling exists, halt and ask the tech lead which version the unversioned file
> represents, naming the highest sibling version found.

Example: Round 1 on `plan.md` (`N = 1, M = 1`) reviews `plan.md` directly and writes
`consolidated-v1.md`, `resolutions-v1.md`, and `completion-report-v1.md` → tech lead reviews
and sets `Approved: yes` in `resolutions-v1.md` → Round 2 on `plan.md` (`N = 1, M = 2`) runs
Phase 0 to write `plan-v2.md`, reviews `plan-v2.md`, and writes `*-v2.md`, `consolidated-v2.md`,
`resolutions-v2.md`, and `completion-report-v2.md` → Round 3 runs on `plan-v2.md` (`N = 2,
M = 3`).

Do not pass older resolutions files; their decisions are already baked into the plan text.
**Phase 1–3 sub-agents do not receive `review-history.md` or full `resolutions-v<N>.md`.**
**Phase 4a/4c reads full `resolutions-v<N>.md` on disk (when `M = N + 1` on a re-run) and
defaults to the 5 most recent entries of `<workdir>/review-history.md`**, reading further back
when a cross-round citation needs it and recording the expanded read in the Completion Report.
This is a context budget, not an access restriction: the orchestrator may read the full history
file at its discretion, and NEVER GUESS covers genuine uncertainty.

**Review History archival (normative):** The plan carries no Review History entries at any
round, including round 1. The companion file
`.github/consensus-review-protocol/<plan-name>/review-history.md` is always created from round 1
and is the sole home for review history. Who reads it, and how much, is governed by the rule
above.

**File header and entry boundaries (normative):** On first creation, the orchestrator writes
a `# Review History` heading, a one-line description naming the plan, and a `---` separator.
Everything through that first `---` is the file header, which contains no `### ` headings; new
entries are inserted immediately after it. One entry runs from a `### ` heading to just before
the next, or to end of file — this is what "most recent 5 entries" counts.

**Entry format (normative):** Every entry uses the shape below. Entries predating this format
(including legacy `Phase 4b skips:` lines) are historical record and are not rewritten.

```
### <reviewed-plan-file>.md — <ISO date>

**Round R reviewing plan v<M>** | Input: ... | Output: ... | Resolutions applied from: ...
**Models:** ...
*Supersession note: <the declared edit, citing the resolutions file it is declared in>*
**Live answers:** <field/ID — answer; conditional>
**Key changes from v<N>:**
- [bullet per change/finding, or "- None — first run"]
**Round R Phase 0 skips:** <count> — <finding ID>: <one-clause reason>[; repeat per skip, or
"none"]
**Recorded no-ops:** <finding IDs, or none>
**Sub-agent failures:** <model — phase — error>
**Convergence:** [one-line status]
```

- On a first run (`M = N`), write `Output: none (first run) | Resolutions applied from: none`,
  `**Key changes from v<M>:**`, and `- None — first run` (and similarly `- None — unchanged
  re-open` on a post-final re-open).
- On a final round, write `**Models:** none (final round)` and state in `**Convergence:**` (or
  `**Round R (final round) reviewing plan v<M>**`) that this was a final round.

The template has three conditional lines and no others:

- The Supersession note, immediately after `**Models:**`, written whenever
  §Supersession-note requirement applies.
- `**Live answers:**`, immediately after the Supersession note when both are present (otherwise
  immediately after `**Models:**`), written only when Setup, Phase 0, or Phase 4 obtained a live
  clarification in session; it names each field/ID and its answer.
- `**Sub-agent failures:**`, written only when a sub-agent failed all retries this round, so a
  clean round adds no line.

**Round R Phase 0 skips (normative):** Beyond the count, name every skipped finding ID with a
one-clause reason (e.g. "target deferred by TL", "unsatisfied dependency") — not the verbatim
skip message, which already lives in `resolutions-v<M>.md`'s carried-forward Open Question.

**Write timing and resume deduplication (normative):** Phase 0 persists its outcomes in
`.phase-0-state-v<M>.json` and `.resolutions-v<N>-extract.md`. On standard and re-run rounds,
Phase 4c inserts the new Review History entry into `review-history.md` immediately after
`resolutions-v<M>.md` is written and before `completion-report-v<M>.md` is written (so any live
clarifications obtained across Setup, Phase 0, or Phase 4c are captured in a single write; in a
Final Round, insert it immediately after Phase 0). Before inserting, inspect the newest entry in
`review-history.md`: if a matching `Round R` entry already exists from an interrupted Phase 4c
or Final Round run, reuse it without inserting a second copy; if a conflicting `Round R` entry
exists, stop and ask the tech lead. Creation of `review-history.md` from round 1 is exempt from
the re-run guard.

**Supersession-note requirement (normative):** Whenever the loaded resolutions file's `Direct
Companion File Edits Since Last Round` Answer declares an actual edit — as opposed to being
blank, a placeholder, or `None` followed only by an explanatory clause — the round's Review
History entry MUST carry a one-line note naming that edit and citing the resolutions file —
unconditionally, with no judgment about significance.

**The plan is sound when the tech lead explicitly declares it.** Models inform that decision
by returning GO verdicts and reporting no remaining BLOCKERs, but the final call belongs to
the tech lead — not to the AI models.

**Prerequisites for the tech lead to consider declaring the plan sound:**

- All models returned GO or CONDITIONAL GO with their blocking conditions resolved
- No findings classified as BLOCKER survive into the purple-team reviews

#### Convergence Controls

**Round counter and display (normative):** The current round number is the round printed on
the first line matching the title pattern in the highest-versioned `completion-report-v*.md`
in the workdir ("✅ Consensus Review <workdir-name> Round <round> Complete"), plus one —
highest by numeric comparison on the version integer. Every round, final or not, writes
`completion-report-v<M>.md`, and completion reports are never deleted: the counter reads them.
Exclude `completion-report-v<M>.md` (the active target version `M`'s report, not `v<N>` when
`M = N + 1`), so a clean re-run starting on `plan-v<N>.md` reads `completion-report-v<N>.md`
and increments its round by 1, while a re-check does not count itself. The number is cumulative
across the workdir and independent of the plan's version suffix, so a plan entering review at
v6 starts at round 1. With no report and no `consolidated-v*.md` in the workdir the round is 1.
With `consolidated-v*.md` files but no report, when any `consolidated-v<K>.md` exists with `K`
strictly above the highest completion report's version (`0` when no reports exist) and strictly
below `M` without a matching `completion-report-v<K>.md`, or when no line in the highest report
matches the title pattern, the re-run guard fails or routes to crash recovery naming the
situation or file; the tech lead directs recovery. Capture the round number at Setup, reuse it
in every artifact, and display both:
- **First run (`M = N`):** `"Round R reviewing <input-plan> (vM); outputs: consolidated-vM, resolutions-vM, completion-report-vM."`
- **Re-run (`M = N + 1`):** `"Round R applying resolutions-vN → reviewing <plan-name>-vM; outputs: consolidated-vM, resolutions-vM, completion-report-vM."`
- **Post-final re-open (`M = N + 1`):** `"Round R re-opening <plan-name>-vN as <plan-name>-vM; outputs: consolidated-vM, resolutions-vM, completion-report-vM."`
- **Final round (`M = N + 1`):** `"Round R (final round) applying resolutions-vN → <plan-name>-vM, completion-report-vM."`

**Re-opening a sound plan (normative):** A plan the tech lead previously declared sound may be
brought back for review — e.g. new requirements or a post-cutover verification pass. Run Setup
on the finalized `<plan-name>-v<N>.md` in the same workdir: when Setup classifies the run as
`post_final_reopen` (§Re-run guard), Setup sets `M = N + 1` and counts `completion-report-v<N>.md`
(`round = last_round + 1`). Phase 0 writes `.phase-0-state-v<M>.json` with `"state":
"post_final_reopen"` and `"status": "in_progress"` (updated to `"status": "completed"` once the
copy, diff, and any requested audit extract are on disk), copies `<plan-name>-v<N>.md` unchanged
to `<plan-name>-v<M>.md` (preserving `completion-report-v<N>.md` intact), and by default writes
`"No plan or companion-file text changes in this round."` in `.diff-v<N>-to-v<M>.patch`
(recording `"diff_mode": "full"` and `"diff_gate_resolved": true`) with no `.resolutions` extract
— unless the tech lead explicitly requests attaching a prior-version `-U0` diff and `--extract`
(such as auditing an unreviewed Final Round's `v<N-1> → v<N>` changes and `resolutions-v<N-1>.md`,
materialized at the round's canonical `.diff-v<N>-to-v<M>.patch` and
`.resolutions-v<N>-extract.md` paths with `source_resolutions` recorded in
`.phase-0-state-v<M>.json` so Phase 1–3 context budgeting, sub-agent feeds, and cleanup apply
uniformly).

**There is no round limit** — the tech lead decides when to stop. Round count is not the
stuck-review signal; the Convergence Status BLOCKER delta is.

**Convergence detection:** The Completion Report's §Convergence Status states deltas
against the prior round — increased, decreased, unchanged, or n/a for round 1 — by comparing
the current and prior consolidated reviews directly; no delta algorithm is required.

**Unresolved CONFLICTED BLOCKERs.** Count every CONFLICTED finding where any purple model's
position is BLOCKER, whatever the majority severity. This count lands in two separate places:

- **§Convergence Status** → report it as "Unresolved CONFLICTED BLOCKERs: N."
- **§Soundness Status** → when N > 0, append verbatim: "Note: N CONFLICTED BLOCKER(s) at
  minority severity await TL resolution — review before declaring sound."

**Oscillation detection (normative):** If a finding in the current round's consolidated review
is substantially similar (per the similarity rule below) to one carrying `Resolution: REJECT`
in the loaded `resolutions-v<N>.md`, Phase 4a MUST flag it as `⚠️ RECURRING FINDING` with a
`Supersedes:` reference to the prior finding ID (e.g., `Supersedes: R1-PLAN-MERGED-B2`),
signalling that the models dispute the rejection. It applies at any severity. Scope is the
loaded `resolutions-v<N>.md` only; multi-round detection is not supported, and the TL may REJECT
the same finding across consecutive rounds.

**Oscillation similarity rule (normative):** Two findings are substantially similar when BOTH
conditions hold:

1. They identify the same section of the plan as the locus of the defect.
2. They propose the same category of remediation (e.g. both recommend adding a guard clause,
   both recommend clarifying a definition, both recommend adding an inclusion criterion).

Title wording differences alone do not distinguish two findings.

**TL override:** the tech lead may override oscillation classification in the resolutions file
by noting "Not a recurrence — treat as new finding."

**Final round (normative):** The plan is sound when the tech lead says so in session — e.g.
"go for a final round", "last round", "wrap it up". Recognise the intent; do not match a
keyword list. There is no soundness field in any file.

A final round runs Setup and Phase 0 only — Phases 1–3, 4a and 4c are all skipped:

1. Scan `resolutions-v<N>.md`'s `## Findings for Tech Lead Resolution`, `## Open Questions`
   (any `Answer:` other than `N/A`, `cancel`, `skip`, or `See <ID>`), and `## Additional Tech
   Lead Input`. State every pending operation and confirm with the tech lead before writing:
   final-round `MODIFY` wording lands without sub-agent review, and for any uncovered Open
   Question `Answer:` or `Additional Tech Lead Input` item, ask whether to (i) apply it in
   Phase 0 as an explicitly confirmed operation, (ii) record it as an informational no-op, or
   (iii) switch to a normal review round.
2. Always mint `<plan-name>-v<M>.md` (`M = N + 1`), even when nothing is pending (copying
   `<plan-name>-v<N>.md` unchanged so the version and `completion-report-v<M>.md` advance
   cleanly without colliding with `completion-report-v<N>.md`).
3. If `<plan-name>-v<M>.md` already exists, ask before overwriting it.
4. Apply the approved `resolutions-v<N>.md` via Phase 0, write `<plan-name>-v<M>.md`, and mark
   `.phase-0-state-v<M>.json` `"status": "completed"` once `<plan-name>-v<M>.md` and companion
   edits finish (skipping `.diff-v<N>-to-v<M>.patch` and `.resolutions-v<N>-extract.md`).
5. Write the Review History entry (`**Models:** none (final round)`) per §Review History
   archival (reusing an existing matching `Round R` entry on resume), stating that this was a
   final round. Where any resolution failed or was deferred, the entry records what applied and
   what did not, and the sound declaration is withheld.
6. Measure session statistics on `<workdir>` before writing the report (`scripts/session_stats.py
   <workdir> --plan <plan-name>-v<M>.md --json`, or count the same fields manually when Python 3
   is unavailable), then fill, validate (`--final-round`), write
   `<workdir>/completion-report-v<M>.md` (on resume, if `completion-report-v<M>.md` already
   exists, validate `--final-round` and reuse it without overwriting, asking the tech lead before
   replacing if validation fails), display it per `references/phase-4c-output-formats.md §Final
   Round Rules` and §Present to the tech lead, and delete `.phase-0-state-v<M>.json`.

**Anything that goes wrong in a final round goes straight to the tech lead, in session.** If
any resolution cannot be applied cleanly and the tech lead defers it: write `<plan-name>-v<M>.md`
with what did apply, report exactly what did not and why, withhold the sound declaration, and
ask. Do not generate a recovery resolutions file — the tech lead is present.

**Verdict-to-severity mapping:** GO / CONDITIONAL GO / NO-GO criteria are defined normatively
in `references/review-general.md §Verdict-Criteria`, the single source of truth.

**CONDITIONAL GO conditions:** A model returning CONDITIONAL GO states its blocking conditions
as finding or Question IDs where its own phase task mints those IDs, and in prose where the
phase mints none; the Completion Report restates them as plain facts, with no ID-mapping
bookkeeping. If a condition is too vague to identify a specific finding, surface a
`⚠️ QUESTION FOR TECH LEAD`.

---

## Default Configuration

| Parameter       | Default                                              |
|-----------------|------------------------------------------------------|
| Models          | Newest `gpt-<v>-sol`, `gemini-<v>-carbon`, `claude-opus-<v>` (Setup step 5) |
| Review dir      | `.github/consensus-review-protocol/<plan-name>/`     |
| New plan suffix | `-v<M>` (auto-incremented on Phase 0 runs)           |
| Min models      | 2 (3 recommended — see Model-loss policy)            |

Accept custom models if the user specifies (e.g., "use GPT, Sonnet and Opus"). The model list
is constrained as follows:

- Fewer than 2 models — rejected at Setup with an explanatory error.
- Exactly 2 models — accepted only when the tech lead configures it deliberately.
- 3 or more models — recommended, and what the default provides.

Three or more models is recommended; the derivation of that threshold is stated once, at
§Model-loss policy, and configuring two accepts the cost it names.

## Workflow

Run all phases **in strict sequential order between phases** — each phase depends on the
*successful* outputs of the previous. Within each phase, all model sub-agents **must run in
parallel** to minimise human wait time. When the harness provides a session todo tracker, record
one todo per phase (`Setup`, `Phase 0` when applicable, `Phase 1`, `Phase 2`, `Phase 3`,
`Phase 4a`, `Phase 4c`) to maintain step discipline across context compaction; on-disk workdir
artifacts remain the sole source of truth for state and crash recovery.

First-run workflow (`resolutions-v<N>.md` absent; `M = N`):

`[Setup] → [Phase 1: Blue (parallel)] → [Phase 2: Red (parallel)] → [Phase 3: Purple (parallel)] → [Phase 4a: Consolidated Review] → [Phase 4c: Resolutions Template, Review History & Completion Report] → STOP`

Re-run workflow (`resolutions-v<N>.md` approved and complete; `M = N + 1`):

`[Setup: validate resolutions-vN] → [Phase 0: Apply Prior Approved Resolutions → write plan-vM, .diff-vN-to-vM.patch, .resolutions-vN-extract.md, .phase-0-state-vM.json] → [Phase 1: Blue (parallel)] → [Phase 2: Red (parallel)] → [Phase 3: Purple (parallel)] → [Phase 4a: Consolidated Review] → [Phase 4c: Resolutions Template, Review History & Completion Report] → STOP`

Final-round workflow (tech lead declares final round in session with approved `resolutions-v<N>.md`; `M = N + 1`):

`[Setup: validate resolutions-vN & confirm step 1] → [Phase 0: Apply Prior Approved Resolutions → write plan-vM] → [Write Review History entry & completion-report-vM (--final-round)] → STOP`

---

### Setup

**Deterministic helpers (normative when available):** This skill's `scripts/` directory holds
checkers for the protocol's mechanical rules, invoked by paths relative to this skill's
directory and listed in §References. Where a script runs, act on its parsed `result`: `pass`
proceeds; a non-`pass` result triggers the governing rule's own action; `needs_review` lists
what needs a manual judgment the script cannot make. Otherwise, apply the corresponding rule by
hand. The scripts are accelerators; this plan remains the specification.

A helper's `fail` on a vacuous input means a required structure is absent, the input is
unparseable, or parsed counts mismatch raw counts; an empty well-formed section stays `pass`, and
a non-existent workdir stays `pass`. `session_stats.py` reports data plus a `result` field and a
`problems` list, and exits 1 only on `fail` (missing plan file, unreadable files, unparsed
`Resolution:` decision lines); it never renders a soundness or quality verdict.

1. **Resolve the plan file.** Use the path given, or one clearly identifiable from the current
   conversation (e.g. "go for another round" continuing a review in progress), and read its
   latest version. Never search the repository to guess: halt with `⚠️ QUESTION FOR TECH LEAD:
   Which plan file should this review target? Provide the file path.`
2. Extract `<plan-name>` — the plan file's stem, stripping path, extension and version suffix
   (`plans/my-feature-v2.md` → `my-feature`; `.github/skills/my-skill/SKILL-v21.md` → `SKILL`).
   `<plan-name>` means this stem everywhere in output filenames.

   **Workdir (normative):** `.github/consensus-review-protocol/<plan-name>/`, deterministic from
   the stem and requiring no directory scanning. The tech lead may override the directory name
   when providing the plan path, at the start of a review cycle only, for the rest of that
   cycle; a mid-cycle relocation is not supported and goes to the tech lead. Output filenames
   still use the stem.

3. Determine `<N>` from the file's version suffix (`-v<N>`), or `1` if none (e.g., `plan.md` = v1).
4. Create `.github/consensus-review-protocol/<plan-name>/` if it doesn't exist.

   **Collision detection (normative):** If the workdir already exists, read the `**Plan:**`
   line in the header of its highest-versioned `consolidated-v*.md` — highest by numeric
   comparison on the version integer, not by lexical filename or directory-listing order — and
   compare it to the input plan's path. Normalise incidental Markdown formatting and surrounding
   whitespace on both sides before comparing. The two refer to the same plan when they are equal
   after that normalisation and after removing any `-v<N>` version suffix from either — the same
   path-identity test used for companion-file targets, so switching between `myspec.md` and
   `myspec-v58.md` is not a collision. If they differ, halt:
   ``⚠️ Workdir collision: `.github/consensus-review-protocol/<plan-name>/` already contains
   artifacts from a different plan file (`[other plan path]`). Rename the plan file to use a
   unique stem, or specify a workdir override, then re-run. If this is the same plan relocated,
   update that `**Plan:**` line to the new path instead and re-run.`` Otherwise proceed. With
   no `consolidated-v*.md` present in the workdir there is nothing to compare, and the check
   does not apply. Concurrent execution (multiple orchestrators writing to the same workdir
   simultaneously) is not supported.

5. Confirm the model list, defaulting unless the user specified otherwise, and apply the
   §Default Configuration model-list constraints. **Default resolution (normative):** from the
   model IDs the harness can launch as sub-agents, take per family, in the model-list order
   above, the highest version — compared numerically per dot-separated component — among IDs
   matching `gpt-<version>-sol` or `gemini-<version>-carbon` with those exact suffixes, or
   `claude-opus-<version>` with no suffix. A family with no match, or a version tie, goes to the
   tech lead under NEVER GUESS. Confirm every configured name — including any generic or
   `-latest`-style alias — resolves to a specific model version invocable in the current harness;
   if one does not, apply NEVER GUESS and halt with `⚠️ QUESTION FOR TECH LEAD: Cannot
   confidently resolve model '[name]' to a specific version. Please specify the exact model
   version to use.`
6. **Derive a `<model-slug>` per model (normative):** lowercase the name, replace every `.`,
   `/` and space with a hyphen, collapse consecutive hyphens, strip trailing hyphens. Where two
   or more models yield the same slug, append `-2`, `-3` and so on in model-list order,
   one suffix per colliding model beyond the first. Examples:
   `gpt-5.6-sol` → `gpt-5-6-sol`; `Claude Opus 4.6` → `claude-opus-4-6`.
7. **Read the TL-owned "Direct Companion File Edits Since Last Round" `Answer:` field** from
   `resolutions-v<N>.md`, if it exists, and hold it through all phases for the Completion
   Report's §Tech Lead Direct Edits Since Last Round section.

> **⏱️ Setup Heads-up:** Setup and Phase 0 may pause for interactive confirmations (Setup
> judgment pass, dependency issues, Phase 0 target/anchor clarifications, or the >50% large-diff
> gate) before the unattended parallel sub-agent phases launch. Once Phase 1 starts, phases run
> sequentially with deep-reasoning analysis; leave the session open.

> **📏 Context budget and 50% Large-Diff Gate (normative):** This protocol suits plans up to
> about 10,000 words. Run `scripts/context_budget.py --json <reviewed-plan> <workdir>` on the
> active reviewed plan (`<plan-name>-v<M>.md` after Phase 0 completes, or the actual input plan
> path on a first run).
>
> **Plan size advisory (normative):** If the reviewed plan's word count exceeds 10,000, display
> `📏 Plan is approximately [X] words, above the ~10,000-word guidance in §Context budget;
> consider splitting into standalone plan files with their own review cycles.` then continue
> without waiting for a reply. This is informational only — it never halts or gates a phase.
>
> **50% Large-Diff Gate (normative — evaluated before the 80,000-word ceiling):** After Phase 0
> writes `.diff-v<N>-to-v<M>.patch` and before Phase 1 launches, if `.diff-v<N>-to-v<M>.patch`'s
> word count exceeds **50% of the reviewed plan's word count** (`diff_size_gate_50pct`), pause
> and ask the tech lead to choose:
> - **(a)** send the full `.diff-v<N>-to-v<M>.patch` (persisting `"diff_mode": "full"` and
>   `"diff_gate_resolved": true`);
> - **(b)** send plan-file diff hunks plus a path-only list of modified companion files: first
>   re-run `check_resolutions.py --extract` against the `source_resolutions` path recorded in
>   `.phase-0-state-v<M>.json` with `--retain-applied-fix companion` plus `--live-answer ID=TEXT`
>   and `--skip ID=REASON` reconstructed from `live_answers` and `skips` in
>   `.phase-0-state-v<M>.json` (so applied companion-targeted entries retain `**Suggested fix:**`
>   without losing skips or live clarifications), next persist `"diff_mode": "plan_only"` with
>   `"diff_gate_resolved": false` in `.phase-0-state-v<M>.json`, atomically rewrite
>   `.diff-v<N>-to-v<M>.patch` (via same-directory temporary file and rename) to plan-file hunks
>   plus a single path-only list from `modified companion paths` (replacing any companion hunks
>   or prior path trailer), and finally set `"diff_gate_resolved": true` in
>   `.phase-0-state-v<M>.json`; or
> - **(c)** omit the diff file completely for this round: first re-run `check_resolutions.py
>   --extract` against the `source_resolutions` path recorded in `.phase-0-state-v<M>.json` with
>   `--retain-applied-fix all` plus `--live-answer ID=TEXT` and `--skip ID=REASON` reconstructed
>   from `live_answers` and `skips` in `.phase-0-state-v<M>.json`, next persist `"diff_mode":
>   "omitted"` with `"diff_gate_resolved": false` in `.phase-0-state-v<M>.json`, delete
>   `.diff-v<N>-to-v<M>.patch`, and finally set `"diff_gate_resolved": true` in
>   `.phase-0-state-v<M>.json`.
>
> For options (b) and (c), if a custom `post_final_reopen` supplied only a pre-built extract with
> no full `source_resolutions` file on disk, pause and ask the tech lead before reducing or
> omitting `.diff-v<N>-to-v<M>.patch`. Always resolve `diff_size_gate_50pct` *before* acting on
> `phase_ceiling_80k` so an oversized diff can be reduced or omitted rather than triggering a
> false ceiling halt.
>
> **80,000-word ceiling (normative):** Never review one plan in partial sections. Before
> launching each phase, estimate the input word count of a single recipient in that phase using
> the selected feed — for Phases 1–3: the reviewed plan, `.resolutions-v<N>-extract.md` and
> `.diff-v<N>-to-v<M>.patch` (when selected), prior-phase review files, and
> `references/review-general.md` plus that phase's mode file; for Phase 4: the reviewed plan,
> full `resolutions-v<N>.md` (on re-runs), all review files, Phase 4 reference files, and the
> 5-entry `review-history.md` window. If any phase's estimate **exceeds 80,000 words**, halt and
> surface `⚠️ QUESTION FOR TECH LEAD: Phase [P] input is approximately [X] words, over the
> 80,000-word ceiling. Split the plan into standalone files, or confirm proceeding with reduced
> context quality.` If context runs out mid-synthesis, surface a `⚠️ QUESTION FOR TECH LEAD`
> rather than proceeding on truncated context.

**Re-run guard and workflow state classification (normative):**

Before starting, classify the run into exactly one workflow state (evaluated in strict priority
order 1 → 4; `.partial` and dot-prefixed files never count as visible outputs, except
`.phase-0-state-v*.json` inspected for Phase 0 checkpoint status; run
`scripts/check_rerun_guard.py --json <plan> --workdir <workdir> --model <name>…` when
available):

1. **`crash_recovery` (`needs_review` — checked first):** Fires when:
   - `.phase-0-state-v<N>.json` or `.phase-0-state-v<N+1>.json` exists with `"status" !=
     "completed"` (an interrupted mid-Phase-0 write);
   - `resolutions-v<N>.md` exists alongside `consolidated-v<N>.md` or any `*-v<N>.md` review
     while `completion-report-v<N>.md` is absent (`M = N`, interrupted Phase 4);
   - `resolutions-v<N>.md` exists and `<plan-name>-v<N+1>.md` or any `v<N+1>` workdir output
     (`*-v<N+1>.md`, `consolidated-v<N+1>.md`, `resolutions-v<N+1>.md`,
     `completion-report-v<N+1>.md`) already exists (`M = N + 1`);
   - `completion-report-v<N>.md` exists (with `consolidated-v<N>.md` and `resolutions-v<N>.md`
     absent) and `<plan-name>-v<N+1>.md` or any `v<N+1>` workdir output already exists (`M = N +
     1`, interrupted `post_final_reopen` invoked on `<plan-name>-v<N>.md`);
   - `resolutions-v<N>.md` is absent while either (i) `.phase-0-state-v<N>.json` exists (even if
     `completion-report-v<N>.md` is already present), or (ii) `completion-report-v<N>.md` is
     absent alongside `resolutions-v<N-1>.md` or a final-round-only `completion-report-v<N-1>.md`
     exists (`M = N`, mid-round invocation directly on `<plan-name>-v<M>.md`);
   - `resolutions-v<N>.md` is absent while partial `v<N>` outputs exist (excluding
     `post_final_reopen` below; `M = N`); or
   - any `consolidated-v<K>.md` strictly above the highest completion report's version (`0` when
     no reports exist) and below the active target version lacks a matching
     `completion-report-v<K>.md` (`round_counter` blocking `fail`).

   Do not overwrite any existing artifact without explicit tech-lead confirmation (such as
   replacing a validation-failed report in §Final round step 6). Report which files are present
   with timestamps:
   - If `<plan-name>-v<M>.md`, `consolidated-v<M>.md`, `resolutions-v<M>.md`, and
     `completion-report-v<M>.md` all exist, direct the tech lead to review and set
     `Approved: yes` in `resolutions-v<M>.md` and re-run on `<plan-name>-v<M>.md` (likewise, if
     `<plan-name>-v<M>.md` and a final-round-only `completion-report-v<M>.md` exist with no
     `.phase-0-state-v<M>.json`, report that Final Round `v<M>` is already complete and direct
     any re-open to `<plan-name>-v<M>.md`).
   - Otherwise, if `.phase-0-state-v<M>.json` exists with `"status": "completed"` and
     `<plan-name>-v<M>.md` on disk (plus `.diff-v<M-1>-to-v<M>.patch` when `"state"` is
     `"clean_rerun_start"` or `"post_final_reopen"` and `"diff_mode" != "omitted"`, and
     `.resolutions-v<M-1>-extract.md` when `"state"` is `"clean_rerun_start"` or `"state"` is
     `"post_final_reopen"` with `"source_resolutions"` recorded), or on an interrupted
     `fresh_first_run` with no prior resolutions or completion reports, offer resuming without
     re-running Phase 0 edits: at Final Round step 5 when `"state"` is `"final_round"`, or from
     the first unfinished phase on `v<M>` otherwise. When resuming from Phase 1 on a `"status":
     "completed"` checkpoint whose `"diff_gate_resolved"` is not `true`, complete the §Context
     budget and 50% Large-Diff Gate step before launching Phase 1 (if `"diff_mode"` was already
     persisted as `"plan_only"` or `"omitted"`, finish that patch rewrite or deletion
     idempotently and set `"diff_gate_resolved": true` without re-prompting, then check the
     80,000-word ceiling).
   - If Phase 0 crashed mid-flight (`"status" != "completed"` or missing checkpoint on a Phase 0
     branch), halt and ask the tech lead to reconcile before any replay.

2. **`post_final_reopen` (`pass`, `M = N + 1`):** `completion-report-v<N>.md` exists while
   `.phase-0-state-v<N>.json`, `consolidated-v<N>.md`, `resolutions-v<N>.md`,
   `<plan-name>-v<N+1>.md`, and all `v<N+1>` workdir outputs (and `.phase-0-state-v<N+1>.json`)
   are absent. Proceed per §Re-opening a sound plan.
3. **`clean_rerun_start` (`pass`, `M = N + 1`):** `resolutions-v<N>.md` exists, no orphan
   `consolidated-v<K>.md` exists, and `<plan-name>-v<N+1>.md` plus all `v<N+1>` workdir outputs
   (and in-progress Phase 0 markers) are absent. Validate `resolutions-v<N>.md` below, then run
   Phase 0.
4. **`fresh_first_run` (`pass`, `M = N`):** `resolutions-v<N>.md`, `resolutions-v<N-1>.md`,
   final-round `completion-report-v<N-1>.md`, `.phase-0-state-v<N>.json`, and all `v<N>` /
   `v<N+1>` outputs are absent. Skip Phase 0 and proceed to Phase 1 on the input plan path.

**Context check — run on `clean_rerun_start` and in Final Rounds before Phase 0:**

Validate `<workdir>/resolutions-v<N>.md`:

- **Complete** → proceed to the Dependency check, Setup judgment pass, and Phase 0.
- **Incomplete** → **stop immediately:** `"Resolutions file is incomplete. Please review the
  pre-filled recommendations, adjust any Resolution:, Notes:, or Answer: field as needed, set
  Approved: yes on every entry, and address the completeness failure(s) listed below in
  <workdir>/resolutions-v<N>.md before re-running."`

**Resolutions completeness definition (normative):** A resolutions file is complete when
mechanical Rules 0–4 are satisfied. The Setup judgment pass below is a separate, non-mechanical
decision-quality check.

**Optional accelerator:** `scripts/check_resolutions.py --json <workdir>/resolutions-v<N>.md`
evaluates Rules 0–4 (Setup runs validation only — `--extract` runs at the end of Phase 0 once
live clarifications and `PHASE-0-SKIP` outcomes are known). On `fail`, apply the stop message
above, citing the failed check names and IDs from `checks` verbatim. On `needs_review`, check
each ID under `rule_2_companion_target_advisory` against Rule 2 before proceeding.

**Rule 0 (explicit approval):** Every Finding entry in `## Findings for Tech Lead Resolution`
and every entry in `## Open Questions` MUST carry an `Approved:` line whose whitespace-trimmed,
case-insensitive value is `yes` (canonical lowercase `yes`). Blank or any other value — or a
missing/duplicate `Approved:` line (`structure_wellformed`) — fails completeness, identifying
the entry ID and offending value. Missing `Approved:` lines NEVER infer legacy exemption.

**Rule 1:** Every `Resolution:` field has a same-line value exactly matching `ACCEPT`,
`REJECT`, or `MODIFY` (case-insensitive, whitespace-trimmed). Any other value — including
blank, prose phrases, or option labels — fails completeness, identifying the finding ID and
invalid value.

**Rule 2:** A non-blank, non-placeholder `Notes:` field is required on:

- every non-`REJECT` entry whose `**Target:**` is not `none (no-op)` (covering actionable
  `ACCEPT` and `MODIFY` plan, companion, and mixed plan+companion edits alike);
- every entry with `Resolution: MODIFY`;
- every `CONFLICTED` entry, whatever its `Resolution:` value;
- every non-`REJECT` entry meeting the §Target metadata and companion-target test below.

A `Notes:` value is a placeholder when whitespace-only or matching `<!-- ... -->`. Blank or
placeholder `Notes:` on any of the above fails completeness, identifying the finding ID. Non-`CONFLICTED`
entries with `Resolution: REJECT` (and `**Target:** none (no-op)` `ACCEPT` entries) may leave
`Notes:` bare.

**§Target metadata and companion-target test (normative):** Every Finding entry header block
MUST carry one of four canonical values (`structure_wellformed` fails when missing or
unrecognised on `Approved:`-format entries): `**Target:** plan`, `**Target:** companion —
<repo-relative-path>`, `**Target:** plan, companion — <repo-relative-path>` (comma-separated
paths when multiple), or `**Target:** none (no-op)`. An entry meets the companion-target test
whenever its `**Target:**` is `companion — ...` or `plan, companion — ...` (for entries lacking
`**Target:**`, a backticked file-path mention in a non-`REJECT` entry is surfaced as
non-blocking `rule_2_companion_target_advisory` for manual verification).

**Rule 3:** Every Open Questions entry has a non-blank, non-placeholder `Answer:` field
(placeholder as in Rule 2); a blank or placeholder one fails completeness, identifying the
question ID (ensuring zero-evidence `NEVER GUESS` bare `Answer:` entries block even if
`Approved: yes` was typed prematurely). With no question entries, Rule 3 is vacuously satisfied.

**Rule 4 (decision determinism):** `Resolution: ACCEPT` on an entry carrying a
`**Presents options:**` (or plain `Presents options:`) header field fails completeness,
identifying the finding ID and quoting the labels: `ACCEPT` alone selects no option, so the tech
lead must use `MODIFY` and name their choice in `Notes:`. On a Rule 4 failure, offer one
suggested `MODIFY` rewrite drawn from the finding's own text, which the tech lead may take,
replace, or `REJECT`.

**Resolution parsing contract (normative):** In the trailing decision block, `Approved:` (and
`Resolution:` on Findings; Open Questions carry no `Resolution:` line) MUST appear *before*
`Notes:` or `Answer:`. The authoritative `Resolution:` value is the same-line keyword only,
case-insensitive and whitespace-trimmed. Once `Notes:` or `Answer:` begins, every line up to the
next `---` separator or `### ` heading is collected completely verbatim as multi-line content
(never re-matching `Approved:` or `Resolution:` lines inside `Notes:` or `Answer:`).

**Direct Companion File Edits completeness (normative):** This section carries no `Approved:`
line and is advisory; blank or placeholder `Answer:` values read as `'None'` and never fail
completeness. Emit: `"Direct Companion File Edits field was blank — assuming no out-of-band
edits since last round."`

**Dependency check (normative):** After Rules 0–4 (`scripts/check_dependencies.py --json
<workdir>/resolutions-v<N>.md`), stop and ask the tech lead in session when a `**Depends on:**`
(or `Depends on:`) field names a dependency that is `REJECT`ed, absent from the file, or cyclic
(including transitive cascades). Do not leave these to Phase 0.

**Setup judgment pass (normative, not a mechanical rule):**

- **When:** read-only preflight after Rules 0–4 and the Dependency check pass, before Phase 0
  mutates any plan or companion file on disk (in both normal re-runs and final rounds).
- **What to check:** every actionable `Notes:` field (per Rule 2) and every Open Question
  `Answer:`.
- **The test:** does this field still read as an open question, an unfilled bracket template, or
  an unresolved choice rather than a settled decision?
- **Not checked:** the Direct Companion File Edits `Answer:`.

Where a field looks unresolved:

1. Ask the tech lead in session. Do not halt with a formatted completeness failure.
2. Treat the live answer as the authoritative effective value for this round (live-over-disk
   precedence across Phase 0, `.resolutions-v<N>-extract.md`, and Phase 4c resurfacing). Do not
   edit `resolutions-v<N>.md` on disk.
3. Record each live answer in `.resolutions-v<N>-extract.md` under `## Live Clarifications
   Applied This Round`, in the Completion Report's `## Orchestrator Notes`, and in the round's
   Review History entry under `**Live answers:**`.

---

### Phase 0: Apply Prior Approved Resolutions

**When it runs:** Executed on every `clean_rerun_start` and in every `Final Round` (`M = N + 1`),
always writing `<plan-name>-v<M>.md` in the same directory as the input plan (copying
`<plan-name>-v<N>.md` unchanged when zero plan-text edits were pending). On `post_final_reopen`,
Phase 0 writes `.phase-0-state-v<M>.json` (`"state": "post_final_reopen"`, transitioning
`"status": "in_progress"` → `"completed"`), copies `<plan-name>-v<N>.md` unchanged to
`<plan-name>-v<M>.md`, and writes `.diff-v<N>-to-v<M>.patch` per §Re-opening a sound plan. On
`fresh_first_run` (`M = N`), Phase 0 is skipped completely.

**Pre-mutation checkpoint and companion snapshot (normative):** Before Phase 0 mutates
`<plan-name>-v<M>.md` or any companion file on disk, write `<workdir>/.phase-0-state-v<M>.json`
with `"status": "in_progress"` and `"state": "clean_rerun_start" | "post_final_reopen" |
"final_round"`, and snapshot every target companion file's pre-edit content in memory (so
`.diff-v<N>-to-v<M>.patch` can be built cleanly without relying on `git diff`, even when a
`Depends on:` prerequisite executes a companion edit early). If a live tech-lead clarification
during Setup or Phase 0 resolves plain-prose `Notes:` to a companion file not yet in the
snapshot map, snapshot that companion file's current on-disk content immediately on demand
before applying its edit so its full before/after hunk is captured in `.diff-v<N>-to-v<M>.patch`.

**Application order (normative):** Apply approved decisions from `resolutions-v<N>.md` in this
default category order, breaking ties by finding ID (`BLOCKER`, then `IMPORTANT`, then
`NICE-TO-HAVE`; ascending within each severity):

1. `ACCEPT` (plain findings)
2. `MODIFY` (plain findings)
3. `CONFLICTED` findings carrying a binding TL decision — `CONFLICTED` status decides the
   category, whatever the resolution value
4. Companion-file changes (`**Target:** companion — ...` and the companion operations of
   `**Target:** plan, companion — ...`), queued from steps 1–3 and applied here unless an
   explicit `Depends on:` requires an earlier topological slot.

**`Depends on:` (normative):** A finding naming a dependency defers until that dependency is
applied; topological `Depends on:` ordering governs across all of Application-order steps 1–4
(including intra-Step-4 companion dependencies and cross-step `plan ↔ companion` dependencies,
with Steps 1–4 and finding-ID order serving as the default tie-breaker when no `Depends on:`
overrides them), subject to Setup's cycle/present/not-rejected check. If a named dependency
emitted `⚠️ PHASE-0-SKIP` earlier in this pass (deferred by the tech lead), pause on the
dependent finding and surface the unsatisfied skipped dependency to the tech lead in session as
well.

**Execution spec and `Notes:` authority (normative):** Phase 0 reads `Notes:` (using any Setup
or Phase 0 live clarification when one superseded the on-disk text) as the authoritative
execution specification on **every** actionable `ACCEPT`, `MODIFY`, and `CONFLICTED` entry
(`**Target:** plan`, `companion — ...`, or `plan, companion — ...`). When tech-lead-edited
`Notes:` state a decision or adjustment in plain prose without repeating target coordinates,
resolve the target path and section from the entry's `**Target:**`, `**Summary:**`, and
`**Suggested fix:**` (and `consolidated-v<N>.md` if needed), pausing in session only when the
target location remains genuinely ambiguous under `NEVER GUESS`. `REJECT` entries are never
applied. Write all plan prose in planning prose without introducing long code blocks.

**Recorded no-op (normative):** An `ACCEPT` or `MODIFY` entry with `**Target:** none (no-op)`
(or explicitly stating no plan/companion change is required) names no target content and is not
a location failure. List it in the Completion Report as `<finding ID> <ACCEPT|MODIFY> → no plan
change (recorded)`, record its status as `no-op (<ACCEPT|MODIFY>)` in
`.resolutions-v<N>-extract.md`, and list it under `**Recorded no-ops:**` in `review-history.md`.

**Companion reference file edits (normative):** A path that resolves to the plan file itself, in
any versioned or unversioned form, is a plan-file edit and never a companion target; decide path
identity by repo-root-relative comparison, not by basename. In step 4, each discrete companion
edit executes these five steps in order:

1. **Existence check.** Confirm the target file exists — Phase 0 never creates companion files.
2. **Anchor check.** Locate the quoted anchor in the file — except for a deletion, where an
   absent anchor means the deletion is already applied (log as already applied and continue).
3. **Pre-write idempotency check.** Read the target file; if the change is already present
   verbatim, log `"companion edit: already applied — skipped"`, make no change, and continue.
4. **Apply the change.**
5. **Post-write verification.** Re-read the file and confirm the change is present (or the
   deleted text is absent); record `Verified: [path]`.

**Anchor matching (normative):** When comparing a quoted anchor against file content — for
plan-file targets, companion-file targets, and the idempotency check alike — normalize all runs
of whitespace, including newlines and leading indentation, to a single space on both sides;
otherwise the match is exact and case-sensitive. Phase 4c writes quoted anchors normalized onto
one logical line.

**Immediate interactive failure handling (normative — no silent batching):** Whenever any
plan-file or companion-file operation in steps 1–4 fails (target anchor not found, `Notes:`
still ambiguous at application time, CONFLICTED Hardened-Implementation `Notes:` missing target
anchor or change operation, unsatisfied skipped dependency, or companion existence/anchor/post-write
verification failure), **pause immediately on that item and ask the tech lead in session**,
naming the finding ID, failure reason, and target section context:

- Where the tech lead supplies a live clarification or target anchor, apply it immediately,
  record it under `## Live Clarifications Applied This Round` in `.resolutions-v<N>-extract.md`,
  `## Orchestrator Notes` in the Completion Report, and `**Live answers:**` in
  `review-history.md`, and continue in Application Order (unlocking any `Depends on:`
  dependents).
- Only where the tech lead explicitly instructs in session to defer/skip the item does Phase 0
  emit `⚠️ PHASE-0-SKIP: [finding ID] — [reason]`, recorded verbatim in the Completion Report
  under `## Skipped Findings (PHASE-0-SKIP)`, stamped on that entry in
  `.resolutions-v<N>-extract.md`, carried forward into `resolutions-v<M>.md` Open Questions at
  Phase 4c, and logged with a one-clause reason in `review-history.md`.

**Failure recovery:** If a file write fails or is interrupted, preserve partial output with a
`.partial` suffix, stop, and tell the tech lead exactly what was and was not written.

**Phase 0 completion artifacts (written atomically before Phase 1; items 1–2 skipped in Final Rounds):**

1. **`.diff-v<N>-to-v<M>.patch`:** Full, never-truncated zero-context diff annotated with
   section headings from `<input-plan>` (`v<N>`) to `<plan-name>-v<M>.md`, followed by pre/post
   zero-context hunks (from the pre-mutation in-memory companion snapshots) for each companion
   file modified during Phase 0 — or the single line `"No plan or companion-file text changes in
   this round."` when no file text changed. Direct `diff -U0 -F '^#'` invocations MUST treat
   exit codes `0` and `1` as success (`>= 2` as error); deterministic generation via Python
   `difflib.unified_diff(..., n=0)` (annotating each `@@` header with the nearest preceding
   `^#` heading, or `"YAML frontmatter"` before the first heading) is equally conforming when
   Python 3 is available. If section-headed diffing is unavailable, pause and ask the tech lead
   before omitting headings.
2. **`.resolutions-v<N>-extract.md`:** Deterministic outcome-tiered extract of
   `resolutions-v<N>.md` generated at the end of Phase 0 via `scripts/check_resolutions.py
   <workdir>/resolutions-v<N>.md --extract <workdir>/.resolutions-v<N>-extract.md [--live-answer
   ID=TEXT ...] [--skip ID=REASON ...] [--retain-applied-fix {none,companion,all}]` (written
   only when `result` is `pass` or `needs_review`, never on `fail`, leaving `resolutions-v<N>.md`
   untouched on disk; see §Sub-Agent Feed Rule below).
3. **`.phase-0-state-v<M>.json`:** Temporary Phase 0 checkpoint created with `"status":
   "in_progress"` before the first disk mutation and updated atomically to `"status":
   "completed"` once that state's required Phase 0 outputs are on disk (`<plan-name>-v<M>.md`
   and companion edits in all Phase 0 states; `.diff-v<N>-to-v<M>.patch` on `clean_rerun_start`
   and `post_final_reopen`; and `.resolutions-v<N>-extract.md` on `clean_rerun_start` and on
   `post_final_reopen` when `source_resolutions` is recorded), recording `source_version` (`N`),
   `reviewed_version` (`M`), `source_resolutions` (when a source resolutions file was loaded),
   `state`, per-entry outcomes (`applied`, `no-op`, `PHASE-0-SKIP`), `live_answers` (`{ID:
   effective_text}`), `skips` (`{ID: skip_reason}`), modified companion paths, `diff_mode`
   (`full`, `plan_only`, or `omitted`), and `diff_gate_resolved`.

All three dot-prefixed files live in `<workdir>`, are excluded from visible File Listing and
`session_stats.py`, and are deleted after the Completion Report is displayed (in a Final Round,
only `.phase-0-state-v<M>.json` is created and deleted).

---

**Sub-Agent Feed Rule (normative — governs Phases 1, 2, and 3):**

- **First run (`M = N`):** Every sub-agent receives the actual input plan path,
  `references/review-general.md`, that phase's own mode file, and the phase-specific prior-phase
  `*-v<M>.md` review files.
- **Re-run (`M = N + 1`):** Every sub-agent receives `<plan-name>-v<M>.md` (primary review
  artifact — evaluated in full as a standalone plan, never diff-only), `.diff-v<N>-to-v<M>.patch`
  (unless omitted at the 50% gate), `.resolutions-v<N>-extract.md` (when `resolutions-v<N>.md`
  existed or was explicitly supplied on re-open), `references/review-general.md`, that phase's
  mode file, and prior-phase `*-v<M>.md` reviews. **Sub-agents NEVER receive
  `<workdir>/review-history.md` or full `resolutions-v<N>.md`.**

**Outcome-tiered `.resolutions-v<N>-extract.md` specification (normative):** Keeps the document
header (`Plan`, `Round`, routing notes), `## Additional Tech Lead Input` (comments stripped),
`## Direct Companion File Edits Since Last Round` (`Answer:` or `"None"`), and `## Live
Clarifications Applied This Round` (when Setup or Phase 0 obtained live answers), strips
`## Instructions`, `**Source:**`, `**Depends on:**`, `**Presents options:**`, `**Model
positions:**`, `**Decision guidance:**`, and `Approved:`, and tiers entries by disposition:

1. **Applied `ACCEPT` / `MODIFY` findings:** Keep `### <ID> — <title>`, `**Severity:**`,
   optional `**Supersedes:**`, `**Target:**`, `**Status:** applied (<ACCEPT|MODIFY>)`, and
   `Notes:` (effective value) — stripping `**Summary:**` and `**Suggested fix:**` (except when
   `--retain-applied-fix companion | all` retains `**Suggested fix:**` because diff hunks were
   omitted at the 50% Large-Diff Gate).
2. **`REJECT`, `PHASE-0-SKIP`, and recorded `no-op` (`**Target:** none (no-op)`) findings:**
   Keep `### <ID> — <title>`, `**Severity:**`, optional `**Supersedes:**`, `**Target:**`,
   `**Status:** REJECT | no-op (<ACCEPT|MODIFY>) | PHASE-0-SKIP: <reason>`, `**Summary:**`,
   `**Suggested fix:**`, and `Notes:` (when non-blank), preserving the section and remediation
   category needed for §Oscillation similarity rule and exposing unapplied skips.
3. **`## Open Questions`:** Collapse pure single-finding pointer answers (`Answer: See <ID>`)
   under `Closed via finding pointers:` as one-line bullets retaining each question's
   descriptive heading title (`- <Q-ID> (<title>) → See <ID>`), while keeping `### <Q-ID> —
   <title>`, full question prose (including bold lines and `**Finding ID:**` when present), and
   the explicit `Answer:` line in full for `N/A`, `skip`, `cancel`, and standalone substantive
   answers.

**Sub-agent prompt advisory on re-runs (normative):** Include this note in every Phase 1–3
sub-agent prompt when `.resolutions-v<N>-extract.md` is passed: `"Note: Phase 0 has already
applied the approved decisions from resolutions-v<N>.md into <plan-name>-v<M>.md (applied
unless marked **Status:** PHASE-0-SKIP: <reason> or **Status:** no-op (<ACCEPT|MODIFY>) in
.resolutions-v<N>-extract.md; changes are shown in .diff-v<N>-to-v<M>.patch [or: diff file
omitted/reduced by tech lead at the 50% gate]). Evaluate <plan-name>-v<M>.md in full as a
standalone plan, verify that applied edits landed faithfully to the tech lead's decisions
without introducing regressions or cross-section contradictions, and obey
references/review-general.md §CLOSED Findings (do not re-raise CLOSED ACCEPT/MODIFY/REJECT
decisions or propose reverting intentional tech-lead choices without materially new evidence or
a demonstrated landed-edit defect)."` If `## Additional Tech Lead Input` is non-empty, surface
its contents explicitly as `"Additional guidance from the tech lead."`

### Phase 1: Blue-Team Reviews

**Goal:** Independent constructive review — what is strong, feasible, and well-reasoned.

For each model in the model list:

1. Launch a sub-agent with that model.
2. Feed it per the Sub-Agent Feed Rule above — Phase 1 has no prior-phase review files to add.
3. Instruct it to write a **Blue-Team Review** per `references/review-general.md` and
   `references/review-mode-blue.md §Blue-Team`.
4. Save output to `.github/consensus-review-protocol/<plan-name>/<model-slug>-blue-v<M>.md`.

**Failure handling:** If a sub-agent fails to produce output, retry up to twice, then apply
the Model-loss policy below. Record all failures in the Completion Report.

**Voting thresholds (normative):** Severity changes in purple-team arbitration require a
majority (more than half) of successful models. Dismissal requires consensus (all successful
models agree; silence is not agreement). Both use the successful-model count, not the configured
model count, as the denominator — so a model failure raises the effective bar, which is why the
Model-loss policy below treats dropping below three models as a decision for the tech lead
rather than an automatic degradation.

**Sub-agent failure definition (normative):** A sub-agent has failed only if it returns an
error, returns an empty or unreadable response, or produces output missing the required
phase-specific header (e.g., `# Blue-Team Review:` for Phase 1). Only format-validated output
counts. **Elapsed time is never a failure signal:** a sub-agent waiting on a pending approval
or interactive prompt is working, not stalled, and must never be dropped for waiting — a
genuinely hung sub-agent is visible to the tech lead in session, and failing visibly is better
than silently losing a model. Sub-agents must not block on plan-content decisions; those
become `⚠️ QUESTION FOR TECH LEAD` entries in their output so the sub-agent completes.

**Model-loss policy (normative):** The threshold is three models because at two, "majority"
and "consensus" become the same test, and purple arbitration can no longer distinguish a
majority severity change from a unanimous dismissal. When a model fails all retries:

- **Three or more models still successful** → proceed, recording the loss in the Completion
  Report.
- **Fewer than three** → halt at the failing phase and ask the tech lead, naming the failed
  model, the error, and the attempt count, and offering: proceed with the survivors — available
  only with at least two survivors, since consensus is impossible below two — swap the model,
  or abort.
- The tech lead may pre-authorise degradation at Setup, in which case proceed with two or more
  survivors and record it. A deliberately configured two-model review is unaffected — this
  policy governs unplanned loss, not an informed configuration choice. Pre-authorisation is
  scoped to the run it is given in; a later round is asked again, whether or not the same model
  still fails.

**Do not proceed to Phase 2 until all successful blue files for this round are written.**

---

### Phase 2: Red-Team Reviews

**Goal:** Adversarial cross-review — attack the plan, find flaws, challenge blue-team optimism.

For each model in the model list:

1. Launch a sub-agent with that model.
2. Feed it per the Sub-Agent Feed Rule above, plus all `*-blue-v<M>.md` files.
3. Instruct it to write a **Red-Team Review** per `references/review-general.md` and
   `references/review-mode-red.md §Red-Team`.
4. Save output to `.github/consensus-review-protocol/<plan-name>/<model-slug>-red-v<M>.md`.

**Failure handling:** Same as Phase 1: retry up to twice, then apply the Model-loss policy.
Record all failures in the Completion Report.

**Do not proceed to Phase 3 until all successful red files for this round are written.**

---

### Phase 3: Purple-Team Reviews

**Goal:** Chaos engineering + full arbitration — stress-test with failure scenarios, synthesize
all findings, and produce prioritized change recommendations.

For each model in the model list:

1. Launch a sub-agent with that model.
2. Feed it per the Sub-Agent Feed Rule above, plus all `*-blue-v<M>.md` and `*-red-v<M>.md`
   files.
3. Instruct it to write a **Purple-Team Review** per `references/review-general.md` and
   `references/review-mode-purple.md §Purple-Team`.
4. Save output to `.github/consensus-review-protocol/<plan-name>/<model-slug>-purple-v<M>.md`.

**Failure handling:** Same as Phase 1: retry up to twice, then apply the Model-loss policy.
Record all failures in the Completion Report.

**Do not proceed to Phase 4 until all successful purple files for this round are written.**

---

### Phase 4: Orchestration

**Goal:** The orchestrating model synthesizes all reviews, the tech lead's prior resolutions,
and the reviewed plan to produce the consolidated review (`4a`), the next resolutions template
with pre-filled recommendations, the Review History entry, and the Completion Report (`4c`).

The orchestrator receives:

- The reviewed plan (`<plan-name>-v<M>.md`, or the actual input path on a first run)
- The tech lead's full prior resolutions (`resolutions-v<N>.md` on disk, when `M = N + 1` on a
  re-run) and `.phase-0-state-v<M>.json`
- All blue, red, and purple review files (`*-v<M>.md`) from this round
- `references/review-general.md`, read before writing the consolidated review or the resolutions
  file — Proportionality and Economy of Expression (including the human-readability carve-out
  for `resolutions-v<M>.md` defined there) govern the orchestrator's own output.

Phase 4 executes two sub-phases sequentially: `4a` (consolidated review) and `4c` (resolutions
template, inserting the round's `review-history.md` entry, and Completion Report; sub-phase
label `4c` and `references/phase-4c-output-formats.md` are retained for companion-path
stability). The tech-lead gate is inter-run: the TL reviews and sets `Approved: yes` in
`resolutions-v<M>.md` between runs, and the next run's Phase 0 applies it.

#### 4a: Consolidated Review

**Prose Editor pass (mandatory first step):** Before synthesising anything, the orchestrator
scans all review files for multi-line code blocks and translates them into prose, **except
inside a dedicated `## Hardened Implementation` section**, which intentionally holds fix code
and is preserved as-is. Translation happens when the content is quoted or synthesised into
`consolidated-v<M>.md`; the review files themselves are never modified. Divergent
`## Hardened Implementation` sections for the same finding are CONFLICTED, with all versions
presented to the tech lead.

**Rationale-deletion cross-check (normative):** When consolidating a finding whose Suggested
fix proposes deleting explanatory or rationale prose from the plan, check the flagged passage
against the loaded `review-history.md` entries. Annotate in the consolidated finding whether
the rationale is independently preserved there, so the tech lead's resolution reflects a
checked fact rather than a generic risk caveat.

Write `.github/consensus-review-protocol/<plan-name>/consolidated-v<M>.md`
per `references/phase-4a-output-formats.md §Consolidated-Review-Format`. Include:

- Model verdict table (Blue / Red / Purple per model)
- **Carried Forward Findings section**: every finding carried into this round's resolutions
  template from a prior round — a prior `QUESTION FOR TECH LEAD` or `PHASE-0-SKIP`, for instance
  — listed with its original finding ID and a `Carried from: [source resolutions file path]`
  annotation, so the TL can trace its origin without opening prior files. Omit the section when
  nothing was carried forward.
- Blue team consensus
- Deduplicated formal findings from every finding-minting phase — red-team findings and
  net-new purple findings alike — under round-prefixed merged IDs
  (`R<round>-PLAN-MERGED-B1`, `R<round>-PLAN-MERGED-I1`, and so on), each recurrence of a
  previously REJECTED finding carrying a `Supersedes:` field naming the prior round's ID
- Purple team synthesis
- Read-only finding cross-reference table

**CLOSED-finding deduplication (normative):** Check each finding against the loaded
`resolutions-v<N>.md` (and Phase 0's outcomes), and branch on the prior disposition:

- **Deferred (`PHASE-0-SKIP`)** → never suppress as resolved; carry forward per §PHASE-0-SKIP
  carry-forward and allow active findings addressing it.
- **Applied `ACCEPT` or `MODIFY` (or recorded `no-op`)** → where the finding substantially
  duplicates the closed issue (same section, same category of remediation), annotate
  `"Previously resolved — see [resolution ID]"` and do not present it as active.
- **`REJECT`** → never suppress. Re-raise as a `⚠️ RECURRING FINDING`; oscillation detection
  takes precedence over deduplication.

**Exception, overriding the `ACCEPT`/`MODIFY` branch only:** a finding that cites materially new
evidence, or demonstrates that the applied edit was unfaithful to the tech lead's decision or
introduced a regression or cross-section contradiction in `<plan-name>-v<M>.md`'s landed text,
is presented as active, flagged `⚠️ REOPENED RESOLUTION`, with a `Supersedes:` reference to the
closed finding ID.

Four conflict-resolution rules govern how findings from all phases are presented:

**Severity changes and `CONDITIONAL` arbitration rows.** Purple-team models may elevate or
downgrade a severity on chaos-engineering evidence and cross-model analysis, and the merged
entry reflects the majority severity where they disagree. An affirmative `CONDITIONAL` Purple
arbitration row casts a vote to include the finding at its stated non-blocking severity
(`IMPORTANT` or `NICE-TO-HAVE`), consolidating as `CONFIRMED` when models agree and `CONFLICTED`
when dispositions or severities split without a majority. Where no severity commands a majority
— whether models split evenly or too few addressed the finding — the finding is `CONFLICTED` at
the highest asserted severity with all positions listed, never a plain `CONFIRMED` finding at a
chosen level. This preserves the "Unresolved CONFLICTED BLOCKERs: N" count.

**Full dismissal requires consensus.** `DISMISSED` requires every successful purple-team model
to affirmatively dismiss it; silence is non-agreement. Any contradicting position — `CONFIRMED`,
`CONDITIONAL`, or a different severity — or any model not addressing it makes the finding
`CONFLICTED` instead, with all positions listed. A net-new finding raised by a single purple
model stays `CONFLICTED` under the rule above.

**Red-phase conflicts are resolved by the purple phase**, which cross-reads all red reviews and
is explicitly tasked with synthesis. No extra review round is needed.

**Purple-phase conflicts go directly to the tech lead.** Where purple models disagree on
disposition, the finding is labelled `CONFLICTED` with all positions presented, and the tech lead
resolves it via `resolutions-v<M>.md`. No further review pass is run.

**After writing `consolidated-v<M>.md`:** proceed to Phase 4c (`Resolutions Template, Review
History & Completion Report`).

#### 4c: Resolutions Template

Write `.github/consensus-review-protocol/<plan-name>/resolutions-v<M>.md` formatted for
single-pass human readability per `references/phase-4c-output-formats.md §Resolutions Template
Format`, with pre-filled orchestrator recommendations gated by bare per-entry `Approved:` lines
and **zero HTML comments or bracket placeholders on any tech-lead input slot**:

- **CONFIRMED findings** → include with descriptive heading `### <ID> — <concise plain-English
  title>`, compact header metadata (including `**Target:** plan | companion — <path> | plan,
  companion — <path> | none (no-op)`), spaced plain-English `**Summary:**` and `**Suggested
  fix:**` (with `*Risk:*` on its own paragraph), bare `Approved:`, pre-filled `Resolution:
  <ACCEPT | REJECT | MODIFY>`, and concrete apply-ready `Notes:` whenever actionable (left bare
  only on plain `REJECT` or `**Target:** none (no-op)` entries). When target coordinates are
  genuinely ambiguous, apply NEVER GUESS and surface an Open Question requesting the target
  path/anchor rather than guessing.
- **CONFLICTED findings** → include every purple-model position, neutral trade-off synthesis in
  `**Decision guidance:**`, bare `Approved:`, pre-filled `Resolution: <ACCEPT | REJECT | MODIFY>`
  (`MODIFY` or `REJECT` whenever `**Presents options:**` is present), and concrete pre-filled
  `Notes:` naming the adopted model position/option, exact target section or companion path, and
  concrete change operation (for CONFLICTED `## Hardened Implementation` findings, fill concrete
  `Chosen position: <actual model/option> | Target anchor: "<verbatim heading or first line>" |
  Change: <replace | insert after>` — never bracket placeholders).
- **DISMISSED / FALSE POSITIVE findings** → exclude; the cross-reference table in
  `consolidated-v<M>.md` already records them and no tech lead action is needed.

**Producer disposition prohibition (normative):** Phase 4c MUST NOT dispose of a finding by
describing it inside another entry's prose. Each ID in the closed set below receives either its
own entry with `Approved:` + `Resolution:` slots, a `DISMISSED` row in this round's
cross-reference table, or an entry-level `**Supersedes:** <ID>` line — its own line, naming
exactly one ID (prior-round artifact paths live in `Notes:`, never on the `**Supersedes:**`
line) — in the entry that absorbs it.

**Scope (normative):** the closed set is the `R<round>-PLAN-MERGED-*` and `R<round>-ATL-INPUT-*`
IDs the orchestrator minted in this round's consolidated review, plus the IDs listed in that
round's Carried Forward Findings section. Sub-agent review IDs are inputs to consolidation and
are not separately tracked.

**Decision guidance and pre-filled recommendations.** Write `**Decision guidance:**` after
`**Model positions:**` on every `CONFLICTED` or multi-option finding:

- **Content:** state the core tension, the key risk of each option, and any convergence signal
  or minority risk neutrally, then state why the pre-filled recommendation in `Resolution:` and
  `Notes:` was selected (using session context, codebase evidence, and purple convergence).
- **Options:** where disagreement is not solely over severity, enumerate every concrete option
  as a labeled entry stating what changes and its `*Risk:*`. A `CONFLICTED` entry disputing only
  severity over one agreed remedy carries decision guidance without labels and takes no
  `**Presents options:**` field.
- **Header field:** write a matching `**Presents options:** <labels>` field in the entry's
  header block whenever labeled options are written; omit it on single-path entries.
- **Decision-choice Open Questions with no CONFLICTED finding:** synthesize from the blue and
  red reviews that raised the question; where no cross-model rationale exists, write
  `No cross-model rationale available for synthesis.`

**Additional Tech Lead Input conversion backstop (normative):** Once all findings are compiled,
when `resolutions-v<N>.md` was loaded this round, Phase 4c scans its `## Additional Tech Lead
Input` section for numbered plan-change directives (`review-general.md §Additional Tech Lead
Input`) and checks each against existing entries for full operative-clause correspondence:

- active `CONFIRMED` or `CONFLICTED` findings in this round's consolidated review (or a
  `DISMISSED` row), which suppress the directive **only** when every operative clause of the
  directive is covered;
- any entry in the loaded `resolutions-v<N>.md` **except** a `REJECT`, where an `ACCEPT` or
  `MODIFY` entry corresponds **only** if its Phase 0 applied operation (or recorded no-op)
  carried every operative clause of the directive — a `REJECT` match surfaces the directive as
  `⚠️ RECURRING FINDING` with `**Supersedes:** <prior ID>`;
- a non-blank, non-placeholder `Direct Companion File Edits Since Last Round` `Answer:` carrying
  every operative clause of the directive.

Where full correspondence is found, the item is not duplicated. Otherwise Phase 4c surfaces the
directive (or its uncovered operative clauses) as a `CONFIRMED IMPORTANT` finding carrying ID
`R<round>-ATL-INPUT-<M>`, verbatim body text, and `**Source:** resolutions-v<N>.md §Additional
Tech Lead Input, item <M> — not raised by any reviewer this round`. Surface under the same rule
whenever uncertain; the scan runs before Open Questions cross-reference annotation.

**PHASE-0-SKIP carry-forward.** Carry every `⚠️ PHASE-0-SKIP` from this run into `## Open
Questions` of `resolutions-v<M>.md` as an open `### Q<K> — <concise title>` entry carrying:

- the verbatim skip message and context that caused the deferral;
- a plain-English description of the proposed change, so the TL need not re-open prior files;
- a labeled `**Finding ID:** <original finding ID>` line (required on finding-originated
  questions; omitted on locus-free NEVER GUESS halts and clarifying questions);
- bare `Approved:` and pre-filled `Answer:` (or bare `Answer:` when NEVER GUESS forbids
  guessing, with zero HTML comments).

**Open Question resurfacing (normative):** When `resolutions-v<N>.md` was loaded, for every
answered Open Question (using live-over-disk effective `Answer:` values), Phase 4c checks
whether the settled `Answer:` still calls for a plan or companion-file change that nothing in
this round's coverage set carries:

- an active finding in this round's consolidated review carrying that operative change;
- an `ACCEPT` or `MODIFY` resolution applied in this round's Phase 0 (or recorded no-op) whose
  applied operation carried the `Answer:`'s operative change.

Where neither carries it, Phase 4c MUST mint a `CONFIRMED` finding in `resolutions-v<M>.md`:

- **Skip condition:** an `Answer:` of `N/A`, `cancel`, or `skip` (case-insensitive,
  whitespace-trimmed) decides not to act and is never resurfaced.
- **Pointer answers:** an `Answer:` consisting only of an unambiguous reference to one finding
  ID (e.g. `See R65-PLAN-MERGED-B3`) defers to that finding's disposition (a `PHASE-0-SKIP` is
  already carried forward above). Zero or multiple candidate IDs surface a `⚠️ QUESTION FOR TECH
  LEAD`; text beyond the pointer runs the ordinary resurfacing test.
- **ID, severity, and body:** reuse the originating finding ID with one `-RESUBMIT` suffix at
  its original severity (or mint a new `IMPORTANT` ID when none exists), writing plain-English
  `Summary`/`Suggested fix` and concrete execution coordinates + the tech lead's `Answer:` in
  `Notes:`.

Before finalising `## Open Questions`, annotate cross-references and pre-fill answers:

- **Cross-referenced questions:** for any `⚠️ QUESTION FOR TECH LEAD` substantially identical in
  scope to a Finding in Section 2, append `*(Related finding: [ID] — this question is also
  addressed there.)*` after the question text, emit bare `Approved:`, and pre-fill `Answer: See
  <ID>` (never suppress the question).
- **Standalone questions (`NEVER GUESS` carve-out):** pre-fill `Answer:` whenever session
  context, codebase evidence, or model convergence supports a recommendation; when a question is
  a pure domain, product, or policy decision with zero evidence supporting a default, state in
  the question prose that tech-lead input is required and leave `Answer:` **bare/empty**
  alongside bare `Approved:` (so Rule 3 blocks until answered, with zero HTML comments).

**Direct Companion File Edits (mandatory section in every resolutions template):** Include
`## Direct Companion File Edits Since Last Round` at the bottom of `resolutions-v<M>.md` with
plain italic format instructions above a bare `Answer:` line (no `Approved:` line and no HTML
comment on the `Answer:` line; Phase 0's own edits belong in the Completion Report's
`## Companion Files Changed`, never here).

**Present to the tech lead (normative):** After writing `resolutions-v<M>.md`, insert the
round's Review History entry into `<workdir>/review-history.md` per §Review History archival,
then write, validate, and display the Completion Report from disk:

1. Fill in `references/completion-report-template.md`: substitute every placeholder and remove
   everything above the first `---`, HTML instruction comments, bracketed instruction
   paragraphs, inapplicable conditional sections (`## Session Statistics` is final-round only;
   `## Consensus Protocol Degraded Mode` is 2-model degraded only), and unselected conditional
   messages. Keep template section order unchanged.
2. Write it to `<workdir>/completion-report-v<M>.md`, keyed to the round's reviewed version `M`
   alongside `consolidated-v<M>.md` and `resolutions-v<M>.md`. Completion reports are durable
   artifacts and are never deleted.
3. Validate it with `scripts/check_completion_report.py --json
   <workdir>/completion-report-v<M>.md` (adding `--final-round` in a final round). On `fail`,
   rewrite the failed sections and re-run once; if it still fails, display the report with a
   one-line note of the remaining failures. On `needs_review`, verify each flagged section
   against the template. Where Python is unavailable, check `## ` headings against applicable
   template sections in order with no unsubstituted placeholder.
4. Display `completion-report-v<M>.md` verbatim as rendered markdown, delete temporary Phase 0
   dot-files (`.diff-v<N>-to-v<M>.patch`, `.resolutions-v<N>-extract.md`,
   `.phase-0-state-v<M>.json`) from `<workdir>`, then **STOP**. Do not restate its contents
   separately. **The tech lead leads from here.**

---

### Resolutions Template Format and Completion Report Format

See `references/phase-4c-output-formats.md` for the exact normative structure of both
`resolutions-v<M>.md` (§Resolutions Template Format) and `completion-report-v<M>.md`
(§Completion Report Format). Read this file when Phase 4c (or a Final Round report) is reached —
not needed during Phases 1–3.

---

## References

- `references/review-general.md` — Shared General Requirements (NEVER GUESS rule, Additional
  Tech Lead Input handling, CLOSED-finding rules, Proportionality, Economy of Expression with
  human-readability carve-out for `resolutions-v<M>.md`, Finding ID Format, Anti-Echo-Chamber
  Discipline) and §Verdict-Criteria. Read by every sub-agent in Phases 1–3 and by the
  orchestrator at Phase 4.
- `references/review-mode-blue.md` — Blue-Team role, tasks, and output format
- `references/review-mode-red.md` — Red-Team role, tasks, finding classification
  (BLOCKER/IMPORTANT/NICE-TO-HAVE), codebase verification requirements, and output format
- `references/review-mode-purple.md` — Purple-Team role, chaos-engineering scenarios,
  arbitration rules, and output format
- `references/phase-4a-output-formats.md` — Read-only consolidated review format
- `references/phase-4c-output-formats.md` — Exact resolutions template structure (`Approved: yes`
  gate, `**Target:**` metadata, visual spacing, prose-first de-referencing) and Completion Report
  format. Orchestrator-only; read at Phase 4c / Final Round.
- `references/completion-report-template.md` — Literal Completion Report template text
  (including conditional Final-Round `## Session Statistics`). Orchestrator-only.
- `scripts/` — Optional deterministic helpers, each run with `--json`:
  - `resolve_models.py --available <harness model IDs>` — Setup step 5 default resolution.
  - `check_rerun_guard.py <plan> --workdir <workdir> --model <name>…` — stem, `N`, `M`
    (`reviewed_version`), state classification, workdir, round, slugs, re-run and
    versioned-sibling guards.
  - `context_budget.py <reviewed-plan> <workdir>` — §Context budget and 50% Large-Diff Gate word
    counts.
  - `check_resolutions.py <resolutions file> [--extract <output> [--live-answer ID=TEXT ...]
    [--skip ID=REASON ...] [--retain-applied-fix {none,companion,all}]]` — Rules 0–4 and Phase 0
    outcome-tiered `.resolutions-v<N>-extract.md` generation (written only on `pass` or
    `needs_review`).
  - `check_dependencies.py <resolutions file>` — `Depends on:` presence, non-rejection, and
    cycle checks.
  - `check_review_history.py <workdir>/review-history.md` — entry format and ordering.
  - `check_completion_report.py <report> [--final-round]` — §Present to the tech lead.
  - `session_stats.py <workdir> --plan <final plan>` — final-round statistics.
- `<workdir>/completion-report-v<M>.md` — Filled Completion Report; written at round end, never
  deleted.
- `.github/consensus-review-protocol/<plan-name>/review-history.md` — Per-plan workdir artifact
  holding all Review History entries from round 1 onward; Phase 4c (or a Final Round) writes new
  entries directly to it. Readership and read depth are defined by the Unified `vM`
  Version-Indexing Rule.
