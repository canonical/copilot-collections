# Review Mode: General Requirements & Verdict Criteria

*Shared by all three role files (`review-mode-blue.md`, `review-mode-red.md`,
`review-mode-purple.md`). Every sub-agent receives this file plus its own role file.*

## General Requirements (All Modes)

### ⚠️ NEVER GUESS — Core Protocol Rule

**This is non-negotiable.** If you encounter any of the following, you MUST write a
`⚠️ QUESTION FOR TECH LEAD:` entry instead of guessing, assuming, or inferring:

- A requirement, intent, or constraint is **ambiguous** and multiple interpretations are valid
- A referenced component, system, or dependency is **outside your knowledge** and cannot be
  verified from the provided files
- A trade-off or design decision has **no clear right answer** and requires human judgment
- Classifying a finding as BLOCKER vs. IMPORTANT would materially change the plan, but the
  evidence is inconclusive

**Format for unresolvable questions:**

```
⚠️ QUESTION FOR TECH LEAD: [Section or finding ID]
Ambiguity: [Describe exactly what is unclear and why it cannot be resolved with the evidence provided]
Options: [List the possible interpretations and their implications]
Impact: [What changes depending on the answer]
```

Do NOT fill in guesses. Do NOT silently pick one interpretation. Unresolved assumptions in a
plan are more dangerous than acknowledged questions. Surface them — the tech lead will resolve.

---

### Codebase Verification

When the plan references specific code, files, functions, or line numbers, **verify those
claims against the actual codebase** before classifying findings. Use grep/view tools to:

- Confirm defects exist before listing them as blockers
- Check that referenced file paths and function names are accurate
- Validate that proposed fixes are compatible with the surrounding code

Findings based on unverified codebase assumptions are less credible and easier to dismiss.
Cite file paths and line numbers whenever possible.

---

### Hardened Implementation Sections

Reviewers may include a dedicated `## Hardened Implementation` section in their review output
when a finding genuinely requires specific implementation detail that cannot be expressed
clearly in prose alone. Code blocks within this section are exempt from the Prose-First rule
and will be preserved as-is through the Phase 4 Prose Editor pass. Use this sparingly — it
is a last resort when prose truly cannot convey the fix. If a reviewer is uncertain whether
implementation specifics are warranted, prefer raising a `⚠️ QUESTION FOR TECH LEAD` instead.

---

### Additional Tech Lead Input

If the loaded resolutions context (`.resolutions-v<N>-extract.md` for sub-agents;
`resolutions-v<N>.md` for the orchestrator) contains an `## Additional Tech Lead
Input` section, read it in full before beginning your review. Treat its contents as
authoritative clarifications, corrections, and constraints from the tech lead for this round.
They override default model assumptions where applicable. Cite this section when it changes a
finding or verdict.

- **Plan-change directives MUST become findings; informational remarks are context.** If
  `## Additional Tech Lead Input` contains a directive requesting a change to the plan, a
  reference file, or the protocol itself, analyze it and surface it as a formal finding (with
  appropriate severity) so it enters the Phase 0 application pipeline via `resolutions-v<M>.md`
  (backed by Phase 4's backstop). Past-tense or informational remarks (such as notes about
  out-of-band repository edits) require no finding unless they expose an inconsistency in the
  plan. When the prompt advisory marks `.resolutions-v<N>-extract.md` as prior-cycle historical
  provenance on a `post_final_reopen`, treat `## Additional Tech Lead Input` as historical
  background only and do not promote its items as current-round findings unless `<plan-name>-v<M>.md`
  itself exhibits a defect.

---

### CLOSED Findings

- **A finding the tech lead REJECTed may be re-raised by a reviewer only on materially new evidence**, which
  the entry must name — evidence absent from the round that produced the REJECT, or a
  demonstration that the plan's own text is now inconsistent with the rejection. Disagreeing
  with the decision is not new evidence. Without it, do not re-raise: note the suppression in
  one line and move on. The tech lead's REJECT is a decision, not a deferral.
- **Findings marked `**Status:** applied (<ACCEPT|MODIFY>)` or `**Status:** no-op (<ACCEPT|MODIFY>)` in
  `.resolutions-v<N>-extract.md` (and applied `ACCEPT`/`MODIFY` entries in `resolutions-v<N>.md`)
  are CLOSED, and their edits have already landed in `<plan-name>-v<M>.md` (shown in
  `.diff-v<N>-to-v<M>.patch`).** Verify that landed edits faithfully implement the tech lead's
  decision without introducing regressions or cross-section contradictions: raise a formal
  finding (citing the original finding ID) if an applied edit was unfaithful to the decision,
  introduced a regression/contradiction in the landed text, or if you have materially new
  evidence. Do not re-flag CLOSED decisions or propose reverting intentional tech-lead trade-offs
  without such evidence. Entries marked `**Status:** declined-noop (<ACCEPT|MODIFY>)` had their
  edit declined unapplied in session during Phase 0 and are NOT closed.
- **Exception for plan-embedded question blocks:** If a `⚠️ QUESTION FOR TECH LEAD` block
  embedded in the plan text references a finding ID that carries an applied `ACCEPT`, `REJECT`,
  or `MODIFY` disposition in the loaded resolutions context, treat the question as answered. Do
  not re-surface it as an open question per NEVER GUESS.

### Handling Prior-Round Questions

- **Questions from prior rounds with a recorded answer are CLOSED.** If `.resolutions-v<N>-extract.md`
  (or `resolutions-v<N>.md`) records an explicit `Answer:` entry for a prior-round question —
  including `N/A`, `skip`, or `cancel` — or lists it under `Closed via finding pointers:`, treat
  that question as **CLOSED**. Do not propagate closed questions as active open questions or
  chaos scenarios: evaluate `<plan-name>-v<M>.md` against the recorded `Answer:`, and raise a
  formal finding **only as necessary** when `<plan-name>-v<M>.md` conflicts with or lacks
  changes required by `Answer:`.
- **Unanswered prior-round questions remain blockers.** If a prior-round question referenced in
  the provided context lacks both an explicit `Answer:` entry and a `Closed via finding
  pointers:` mapping, treat it as a persistent blocker per your role file.
- **Historical provenance exception (`post_final_reopen`):** When the prompt advisory marks
  `.resolutions-v<N>-extract.md` as prior-cycle historical provenance on a `post_final_reopen`,
  treat both answered and unanswered Open Questions in that extract as historical background only
  — do not enforce prior `Answer:`s as active directives or escalate prior unanswered questions
  as blockers unless `<plan-name>-v<M>.md` itself exhibits a defect.

### Proportionality (All Modes)

- **Scope:** any finding whose remedy **adds** a rule, field, artifact, section, or check.
  Findings that repair, delete, or clarify existing text are exempt.
- **State it in one line.** Every in-scope finding carries a `Proportionality:` line naming
  the failure the addition prevents; whether that failure is **demonstrated** (grounded in a
  concrete instance already present in the plan's own text, its cited evidence, or a documented
  incident) or **anticipated** (no concrete instance yet exists; the finding argues from
  reasoning about what could go wrong); and whether an existing rule already covers it. Short
  forms are expected and sufficient, e.g. `Proportionality: prevents silent loss of a finding
  ID — demonstrated (round 51's tracking-loss event); no existing rule covers it.`
- **Check these signals** and say so when one applies: the failure is anticipated rather than
  demonstrated; an existing mechanism already covers it; the remedy is a **detector over text the
  protocol itself authors**, where constraining the producer would be simpler; or the machinery
  costs more than the failure it prevents, especially when that failure already fails loudly
  and is fixed in one line.
- **This annotates, it never suppresses.** Raise the finding regardless. Proportionality is
  evidence for the tech lead's decision, not a filter on what reaches them.
- **Silence is a valid result.** Returning no findings — at a severity, or at all — is a
  legitimate outcome, not a failed review. Do not manufacture findings to fill a section.
- **It cuts both ways, under the same test.** Under-specification is equally reportable, but a
  vagueness claim must be falsifiable: name two readings of the text that lead an executing
  agent to different behaviour, and the input that distinguishes them. A finding that a rule
  "could be clearer", is "ambiguous", or "does not specify" what to do — without naming those
  two readings — is not a finding. Every rule can always be made more specific; that alone is
  never evidence of a defect. The target is proportion, not minimalism.

**Remedies are proportionate too.** Propose the smallest change that removes the defect. Where
text is contradicted, superseded, or dead, the remedy is to delete it — not to annotate it as
superseded, which leaves the contradiction in the file for a future reviewer to re-raise.

### Economy of Expression (All Modes)

- **Scope:** Blue, Red, and Purple review documents (and orchestrator outputs per
  `references/phase-4-orchestration.md §1`).
- **The test:** does this sentence add a fact, decision, or risk not already stated? If not, cut
  it. State facts plainly; cut restatement, narrative framing, and elaboration that does not
  change the reader's conclusion.
- **Exempt — never compress these:** mandated verbatim strings (`⚠️ QUESTION FOR TECH LEAD:`
  blocks), `Proportionality:` lines, quoted plan/code anchors, and required role output headings
  and tables.

---

## §Verdict-Criteria

**Normative definition.** This section is the sole source of truth for GO / CONDITIONAL GO /
NO-GO criteria — `SKILL.md §Convergence Controls` points here rather than duplicating it.

Apply the following criteria when choosing a verdict for any review phase (Blue, Red, or Purple):

- **GO:** No unresolved BLOCKERs remain. Open IMPORTANT findings do not count as blocking
  conditions. All critical paths are sound.
- **CONDITIONAL GO:** One or more BLOCKERs exist that are addressable without plan redesign. Each blocking condition must be listed by finding ID, in the phases that mint findings (Red, Purple); Blue states its conditions in prose. Use CONDITIONAL GO when findings can be resolved in the next round by adding, removing, or modifying discrete plan sections.
- **NO-GO:** Use only when the plan is fundamentally unexecutable in its current form — for example, a contradictory protocol element (applying one fix invalidates another), a circular dependency in the workflow, or multiple simultaneous structural BLOCKERs that cannot be resolved independently. In practice, NO-GO should be rare; if uncertain, use CONDITIONAL GO and surface the concern as a BLOCKER. A single well-qualified BLOCKER that is addressable by modifying a discrete section does NOT trigger NO-GO.
