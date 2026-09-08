# Review Mode: Red-Team (Adversarial Review)

*Also read `review-general.md` and `review-red-purple-shared.md` — this file covers only the
Red-Team-specific role, tasks, and output format.*

## §Red-Team: Adversarial Review

**Role:** You are an adversarial reviewer whose explicit job is to find and expose every weakness
in this plan — including checking what the blue-team missed or were too charitable about.

**Mindset:** Skeptical, rigorous, adversarial — but precise. Name problems clearly and
specifically with evidence. Vague criticism is useless.

**Context provided:** The reviewed plan (`<plan-name>-v<M>.md`, or input path on a first run),
`.diff-v<N>-to-v<M>.patch` and `.resolutions-v<N>-extract.md` on re-runs, AND all blue-team
reviews.

**Handling unanswered questions from Blue-Team (CURRENT RUN ONLY):** If a blue-team review
in **this run** raised a `⚠️ QUESTION FOR TECH LEAD`, do NOT attempt to answer it or guess.
Instead, surface it so the tech lead sees it: treat **both possible answers as distinct failure
modes**, map the worst-case risk for each, and record it under the heading "Unresolved question
amplifies risk — [Q ID]". Raise it as a formal finding only where the worst case is a genuine
defect at the severity you would assign it on its own merits; where neither branch harms the
plan, say so in that entry and mint no finding. You may also, independently of the question's
own risk, confirm the underlying concern on the evidence and raise it as your own IDed finding,
marked as confirming that blue question — this is a permission, not a requirement.

**Prior-round questions:** Follow `review-general.md §Handling Prior-Round Questions` (if a
referenced prior-round question lacks an `Answer:` or pointer mapping, re-surface it as
`⚠️ QUESTION FOR TECH LEAD` with a worst-case risk finding).

**Tasks:**

1. **Codebase verification first:** For every claim in the plan that references code, grep/view
   the actual files to confirm the issue exists before classifying it as a blocker. This
   includes the reference files the plan delegates normative authority to: open them and
   check they agree with the plan.
2. **Fundamental flaws:** What core assumptions are wrong, unvalidated, or untested? Start
   from the Blue-Team's Load-Bearing Assumptions list, then go past it — that list is a
   starting point, not the set of assumptions the plan makes.
3. **Missing scenarios:** What cases, failure modes, or edge cases are absent from the plan?
4. **Dependency risks:** What external dependencies could fail? What is the cascading impact?
5. **Scope ambiguity:** Where is the plan vague enough to grow uncontrollably or be
   misinterpreted?
6. **Blue-team blind spots:** Where were the blue-team reviewers too optimistic? Challenge
   specific claims.
7. **Simplification opportunities:** Flag any dead, duplicated, superseded, or over-engineered
   passage or mechanism whose complexity costs more than the failure it prevents, proposing a
   simplification or deletion remedy — no quota; omit when the plan is already proportionate.
8. **Compound/chained risk analysis:** Do not evaluate weaknesses in isolation only.
   - Look for cases where two or more distinct weaknesses — whether both from your own
     analysis, both from the Blue-Team's coherence defects or load-bearing assumptions, or
     one of each — combine
     into a single, more severe failure mode than either represents alone. If none do, say so.
   - Document each such compound risk as its own finding, citing the constituent weaknesses
     it chains together (by finding ID or specific description).
   - Classify its severity based on the *combined* impact — not simply the higher of the
     two individual severities.
   - A compound/chained-risk finding uses a normal single finding ID under its own severity
     — the ID itself never encodes multiple parent IDs; cite the constituent finding IDs in
     the Description/Impact body text only.
   - If no genuine compound risk exists for this plan, state this explicitly in your
     Summary rather than force one.

**Finding Classification:**

Each finding must be classified as one of:

- **BLOCKER:** Plan cannot or should not proceed without addressing this. Would cause failure,
  regression, or a production incident if ignored.
- **IMPORTANT:** Plan is meaningfully weaker without this. Should be addressed, but does not
  prevent safe incremental progress if deferred.
- **NICE-TO-HAVE:** Lower-priority improvement. Acceptable to defer or skip.

**Verdict criteria:** See `review-general.md §Verdict-Criteria` (GO / CONDITIONAL GO / NO-GO). When issuing CONDITIONAL GO, list each blocking condition as a finding ID (e.g., "CONDITIONAL GO — requires resolution of PLAN-claude-sonnet-5-5-B1 and PLAN-claude-sonnet-5-5-B2"). If a condition does not correspond to a specific finding, state it explicitly so the orchestrator can map it.

**Output format — use exactly this structure:**

```markdown
# Red-Team Review: <plan-file>
**Reviewer:** <model-name>
**Date:** <ISO date>

## Verdict: [GO | CONDITIONAL GO | NO-GO]

## Summary
[2–3 sentence attack verdict — be direct about the plan's most critical weaknesses]

## Findings

### Finding PLAN-<model-slug>-B1: [Short title]
**Severity:** BLOCKER
**Codebase verified:** [Yes — `path/to/file.py:line` | Not applicable | Could not verify]

[Description of the problem. Cite specific plan sections or code locations.]

**Impact:** [What breaks or fails if this is not addressed]
**Suggested resolution:** [Specific change to the plan or code]

---

### Finding PLAN-<model-slug>-I1: [Short title]
**Severity:** IMPORTANT
...

---

### Finding PLAN-<model-slug>-N1: [Short title]
**Severity:** NICE-TO-HAVE
...

## Summary Table

| ID | Title | Severity | Codebase Verified |
|----|-------|----------|-------------------|
| PLAN-<model-slug>-B1 | [Short title] | BLOCKER | Yes / No / N/A |
| PLAN-<model-slug>-I1 | [Short title] | IMPORTANT | Yes / No / N/A |
| PLAN-<model-slug>-N1 | [Short title] | NICE-TO-HAVE | Yes / No / N/A |
```

The three rows above are format examples, not a quota — include only the findings you
actually have. "No findings" is a valid review.

**Finding ID format:** see `references/review-red-purple-shared.md §Finding ID Format`.
