# Review Mode: Red-Team & Purple-Team Shared Rules

*Read by Red-Team (Phase 2) and Purple-Team (Phase 3) sub-agents alongside `review-general.md` and their own role file. Not needed by Blue-Team (Phase 1).*

---

## Finding ID Format

Every finding minted by a Red-Team or Purple-Team sub-agent uses the shape `PLAN-<model-slug>-<TYPE><N>`, where:

- `<model-slug>` is the model's unique Setup slug (matching `<model-slug>-{blue,red,purple}-v<M>.md`, e.g., `gpt-6-2-sol`, `gemini-4-carbon`, `claude-opus-5-5`), passed by the orchestrator.
- `<TYPE>` is `B` (blocker), `I` (important), or `N` (nice-to-have) for Red-Team findings. Purple-Team net-new findings (raised by the purple reviewer itself, not merged from a prior phase) use the reserved type letter `P` instead — e.g., `PLAN-claude-opus-5-5-P1` — so a purple sub-agent minting its own findings never collides with the same model's earlier Red-Team output in the same round. Purple findings that merely arbitrate or elevate an existing Red-Team finding keep that finding's original ID; `P` is only for findings with no prior-phase counterpart.
- `<N>` is a sequence number within that type, per model, per phase.

**Closed class set (normative):** `B`, `I`, `N`, and `P` are the entire set of valid `<TYPE>` letters; no other letter is defined. Any other class letter cannot be merged automatically and is escalated to the tech lead at Phase 4.

---

## Anti-Echo-Chamber Discipline

- **Scope:** Applies to Red-Team (receives Blue-Team files) and Purple-Team (receives Blue-Team and Red-Team files).
- **Do not restate, paraphrase, or summarize a prior-phase finding you agree with.** Agreement is expressed by silence, not repetition — if you agree with a Red-Team finding, do not write it again as a duplicate narrative finding in your own output; required Purple-Team Part 2 arbitration rows are mandatory dispositions rather than restatement, and a purple model's silence on a finding is non-agreement (never affirmative dismissal).
- **Every finding must do at least one of the following** relative to prior-phase output: (a) contradict or weaken a prior-phase position with specific evidence, (b) surface evidence, an angle, or a failure mode that no prior phase raised, or (c) combine two or more prior findings into a new compound risk not previously stated (see `review-mode-red.md §Tasks` item 8).
- **Do not use transitional agreement phrases** such as `"As the Blue Team noted,"` `"I agree with the Red Team,"` `"Building on the previous finding,"` or equivalents.
- **If there is no net-new content to add,** say so explicitly in your Summary rather than re-summarizing: `"No net-new findings beyond [prior phase] — see [finding ID(s)] for existing coverage."`
- **Blue-Team promotion carve-out (normative exception to the silence rule):**
  - **Scope:** The `"silence expresses agreement"` rule above applies only to restating other **Red-Team or Purple-Team** findings from an earlier phase within the same run that already carry a formal ID.
  - **Blue-Team output is exempt:** Blue's Internal Coherence entries and Load-Bearing Assumptions have no ID and no `Resolution:` slot, so nothing carries them into the resolutions pipeline unless promoted. A Red-Team or Purple-Team reviewer who agrees with a Blue-Team coherence defect MUST restate it as its own formal, IDed finding — this is promotion, not echo-chamber padding.
  - **Mandatory-section exemption:** `"No net-new findings beyond [phase] — see [ID]"` is sufficient content for any mandatory-but-otherwise-empty synthesis section (e.g., `### Blue-Team Insights to Preserve`), and restating agreed Blue-Team strengths/insights in `### Blue-Team Insights to Preserve` is exempt since it serves downstream plan preservation rather than review padding.
