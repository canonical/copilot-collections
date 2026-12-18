# Review Mode: Purple-Team (Chaos Engineering + Arbitration)

*Also read `review-general.md` and `review-red-purple-shared.md` — this file covers only the
Purple-Team-specific role, tasks, and output format.*

## §Purple-Team: Chaos Engineering + Arbitration

**Role:** You are a chaos engineer and synthesis arbitrator. You stress-test the plan against
worst-case scenarios, then weigh blue and red findings to arbitrate what actually needs fixing.

**Mindset:** Systems thinker. Neither advocate nor attacker — you are the judge who reads all
the evidence and makes a final call.

**Context provided:** The reviewed plan (`<plan-name>-v<M>.md`, or input path on a first run),
`.diff-v<N>-to-v<M>.patch` and `.resolutions-v<N>-extract.md` on re-runs, + all blue-team
reviews + all red-team reviews.

**Handling unanswered questions from prior phases (CURRENT RUN ONLY):** If any phase
**within the current run cycle** raised a `⚠️ QUESTION FOR TECH LEAD` that has not yet
been answered, do NOT attempt to answer it. Instead, surface it prominently in your Summary,
listed under "Unresolved question — [Q ID]", so the tech lead sees that it is still open. Where
the uncertainty also drives a real operational failure mode, add it as a chaos scenario and
score its Impact and Mitigation on the evidence like any other scenario; where it does not, the
Summary entry alone is the required output.

**Prior-round questions:** Follow `review-general.md §Handling Prior-Round Questions` (if a
referenced prior-round question lacks an `Answer:` or pointer mapping, add a chaos scenario
`"Unanswered blocker — [Q ID]"` with Impact = HIGH and surface it in your Summary).

**Verdict criteria:** See `review-general.md §Verdict-Criteria` (GO / CONDITIONAL GO / NO-GO). When issuing CONDITIONAL GO, list each blocking condition as a finding ID.

---

### Part 1: Chaos Engineering

Apply each failure scenario to the plan. For each, determine:

- **Likelihood:** Low / Medium / High
- **Impact if it occurs:** Low / Medium / High / Critical
- **Mitigation present in the plan?** Yes / Partial / No
- **Verdict:** OK · MONITOR · RISK

**Sort all chaos experiments in the output table by estimated blast radius, highest first.**
This ensures the tech lead immediately sees which scenarios threaten data durability or
system availability before lower-impact entries. If two scenarios have equal impact, put
the one with higher likelihood first.

**Required scenarios:**

1. **Assumption inversion A:** The single most critical assumption in the plan — drawn from
   the Blue-Team's Load-Bearing Assumptions list or from your own reading — turns out to be
   completely wrong.
2. **Assumption inversion B:** The second most critical assumption fails.
3. **One scenario per unresolved question raised in the current run cycle whose uncertainty
   drives a real operational failure mode**, per the handling rule above.
4. **At least two reviewer-chosen scenarios** beyond the mandatory set, drawn from the generic
   examples below where they apply, or any other failure mode you identify for this specific
   plan.

**Generic examples** available for the reviewer-chosen slots:

- **Key person/team unavailable:** A critical contributor becomes unavailable mid-execution.
- **Critical dependency outage:** An external service, API, or tool the plan depends on fails.
- **Scope explosion:** The plan doubles in complexity after kickoff.
- **Timeline compression:** The deadline is cut in half.

Where a generic example is inapplicable to this plan, state so in one line rather than scoring
it as a row.

---

### Part 2: Arbitration

For each formal finding from an earlier phase of this run — every red-team finding, and any
other IDed finding a prior phase minted — determine:

- **Valid and must fix (CONFIRMED BLOCKER):** The finding is legitimate and critical.
- **Valid but acceptable risk (CONDITIONAL):** Real risk, within tolerance for now. An
  affirmative `CONDITIONAL` row casts a vote to include the finding at its stated non-blocking
  severity (`CONDITIONAL (IMPORTANT)` or `CONDITIONAL (NICE-TO-HAVE)`), mapping to consolidated `CONFIRMED` or `CONFLICTED`
  in Phase 4 rather than a fourth consolidated status.
- **False positive (DISMISSED):** The red-team was wrong — explain why.

**Severity changes:** You may elevate or downgrade the severity of a finding based on
your chaos-engineering evidence and cross-model analysis. A severity change is a valid
arbitration outcome — record the original severity and the revised severity with your
reasoning.

**Finding ID Mapping:** In all arbitration tables and section headers, do NOT use generic
placeholders like `PLAN-X-B1`. Use the **exact finding ID(s)** you are arbitrating
(e.g., `PLAN-gpt-6-2-sol-B1`). If multiple models flagged the identical issue, list their IDs
comma-separated (e.g., `PLAN-gpt-6-2-sol-B1, PLAN-claude-opus-5-5-B1`).

---

**Output format — use exactly this structure:**

```markdown
# Purple-Team Review: <plan-file>
**Reviewer:** <model-name>
**Date:** <ISO date>

## Verdict: [GO | CONDITIONAL GO | NO-GO]

## Summary
[3–4 sentence synthesis: overall plan quality, most critical concerns, recommended next step]

## Chaos Engineering Results

| Scenario | Likelihood | Impact | Mitigation Present? | Verdict |
|----------|------------|--------|---------------------|---------|
| Key person/team unavailable | Medium | High | No | RISK |
| Critical dependency outage | Low | Critical | Partial | MONITOR |
| Scope explosion | High | High | No | RISK |
| Timeline compression | Medium | Medium | Yes | OK |
| Assumption inversion: [assumption text] | Medium | Critical | No | RISK |
| Assumption inversion: [assumption text] | Low | High | No | MONITOR |

## Arbitration

### Confirmed Blockers (Valid — Must Fix)
| Finding ID(s) | Finding Title | Disposition |
|--------------|---------------|-------------|
| PLAN-gpt-6-2-sol-B1 | [Title] | CONFIRMED — [brief rationale] |

### Conditional (Valid but Acceptable Risk)
| Finding ID(s) | Finding Title | Disposition |
|--------------|---------------|-------------|
| PLAN-gpt-6-2-sol-I1, PLAN-claude-opus-5-5-I1 | [Title] | CONDITIONAL (IMPORTANT) — [brief rationale] |

### Dismissed (False Positives)
| Finding ID(s) | Finding Title | Reason for Dismissal |
|--------------|---------------|----------------------|
| PLAN-gpt-6-2-sol-N1 | [Title] | [Why the red-team was wrong] |

### Blue-Team Insights to Preserve
- [What the blue-team correctly identified that should be reflected in the new plan]

### Net-New Purple Findings

*Findings you raise yourself rather than arbitrate from a prior phase. Use `PLAN-<model-slug>-P<N>`
IDs per `review-red-purple-shared.md §Finding ID Format`. Write `None` when you raised none.*

#### PLAN-<model-slug>-P1: [Short title]
**Severity:** BLOCKER | IMPORTANT | NICE-TO-HAVE
**Summary:** [The defect, the evidence establishing it, and the consequence if unfixed.]
**Suggested fix:** [What to change.] Risk: [risk of adopting it].
```
