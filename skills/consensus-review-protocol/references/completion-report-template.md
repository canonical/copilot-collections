# Completion Report Template

*Fill and display per `SKILL.md §Present to the tech lead`; section order below is normative.*

---

✅ Consensus Review <workdir-name> Round <round> Complete
Date: <ISO date>

## Plan Reviewed

- Input: <full repo-root-relative path to input plan> (<line count> lines, ~<KB> KB)
- Output: <full repo-root-relative path to `<plan-name>-v<M>.md`, or "none (first run — input reviewed directly)">

## Phase Outcomes

**🔵 Blue-team:** [Prose summary — what all models agreed on, any divergence, overall feasibility signal]
**🔴 Red-team:** [Prose summary — key attacks found, BLOCKER count, IMPORTANT count, most critical finding titles]
**🟣 Purple-team:** [Prose summary — arbitration results, confirmed BLOCKERs and their merged IDs, convergence assessment]

## Findings This Round

- 🔴 BLOCKERs: <count> (<IDs>)
- 🟠 IMPORTANT: <count> (<IDs>)
- 🔀 CONFLICTED: <count> (<IDs or "None">)
- ✨ NICE-TO-HAVE: <count> (<IDs>)
- ⚠️ Questions for Tech Lead: <count>

## Tech Lead Direct Edits Since Last Round

[From the prior round's TL-owned "Direct Companion File Edits Since Last Round" Answer field in resolutions-vN.md, or "None recorded"]

## Model Verdicts

| Model | Blue | Red | Purple |
|-------|------|-----|--------|
| <Model 1> | <verdict> | <verdict> | <verdict> |
| <Model 2> | <verdict> | <verdict> | <verdict> |
| <Model 3> | <verdict> | <verdict> | <verdict> |

## Convergence Status

[Converging / Not yet converging] — [Brief rationale: BLOCKER delta from prior round, new BLOCKERs introduced]
Unresolved CONFLICTED BLOCKERs: <count>
Skip count: <this round's PHASE-0-SKIP total> (prior round: <count>; increased/decreased/unchanged/n/a for round 1)
Plan size: <lines> lines / <words> words (prior version: <lines>/<words>; net <+/-N> lines this round)

## Soundness Status

[If prerequisites met (0 BLOCKERs, all models GO/CONDITIONAL GO with conditions resolved)]:
ℹ️ All review prerequisites are met. Ask for a final round when you want the pending resolutions applied and the plan declared sound.

[If prerequisites not met]:
Prerequisites not yet met — [X] BLOCKERs remain / [Y] CONDITIONAL GO conditions unresolved.

[If Unresolved CONFLICTED BLOCKERs > 0, append to whichever message fired above]:
Note: N CONFLICTED BLOCKER(s) at minority severity await TL resolution — review before declaring sound.

## Resolutions Applied This Round (Phase 0)

[From `resolutions-v<N>.md` — list each applied resolution: <finding-ID> <ACCEPT|MODIFY> → <one-line status>, or "None — first run"]

## Context-Window Report

- Reviewed plan size: <reviewed-plan-name> = ~<X> words [advisory if >10K words ⚠️]
- Phase 0 auxiliary feed: <`.diff` + `.extract` word counts, or "none (first run)">
- Review history read for Phase 4a/4c: <N> most recent entries (note if expanded beyond 5)
- Heaviest phase: Phase <N> ≈ ~<X> words

## Token Cost

- Approximate total: ~<N>K tokens across <M> sub-agents (~<avg>K avg per sub-agent) (approximate at ~1.3 tokens/word, or use provider-reported usage when available)

## Companion Files Changed

[List companion files edited during Phase 0, or "None"]

## Skipped Findings (PHASE-0-SKIP)

[List any skipped findings with IDs and reasons, or "None"]

## Sub-Agent Failures

[List any failures with model and phase, or "None"]

## Orchestrator Notes

[Required content of this section whenever it applies this round:
- **Live clarifications:** one line per field/item asked about in Setup, Phase 0, or Phase 4 — "Live clarification: [field/ID] asked about — TL answer: [answer]." — required whenever the orchestrator asked the tech lead about any item this round.]

The remainder of the section is optional and discretionary — free-form observations the
orchestrator chooses to surface: verification work performed and what it found, divergences
between a model's stated rationale and underlying source material, judgment calls made under an
operational directive and why, cross-artifact observations no single reviewer could make, or
confidence caveats about its own synthesis. Where no required line applies and there is nothing
discretionary to add, omit this section or write "None". This section MUST NOT carry a decision
of record: any item requiring a tech-lead decision must also appear as a finding or an Open
Question elsewhere — this section may summarize or cross-reference such items but never
substitutes for them, and NEVER GUESS is unaffected. It is additive only and never displaces or
abbreviates any other section.

[Only in a final round — measured on `<workdir>` before writing this report]

## Session Statistics

- **Rounds:** <rounds>
- **Artifacts generated:** <total> files (<review_files> review files)
- **Total workdir size:** <words> words
- **Model slugs used:** <distinct_count> distinct (<caveat>)
- **Plan version span:** <vFirst to vFinal, or none>
- **Final plan size:** <words> words, <lines> lines
- **Tech-lead decisions:** ACCEPT <count>, MODIFY <count>, REJECT <count>

[Only if this round ran under a pre-authorised or ad hoc 2-model setup]

## Consensus Protocol Degraded Mode

This round ran with a degraded 2-model setup. The next round reverts to the default model list; state explicitly if it should run degraded again.

## File Listing

All <count> output files from this round, in `<workdir path>`:

- **Phase 0:** <`<plan-name>-v<M>.md` — state its directory when outside the workdir, or "none (first run)">
- **Phase 1:** <blue filenames, comma-separated>
- **Phase 2:** <red filenames, comma-separated>
- **Phase 3:** <purple filenames, comma-separated>
- **Phase 4a:** consolidated-v<M>.md
- **Phase 4c:** resolutions-v<M>.md, completion-report-v<M>.md

⚠️ Waiting on tech lead approval: Review the pre-filled recommendations in `resolutions-v<M>.md` (editing any `Resolution:`, `Notes:`, or `Answer:` field as needed) and add `yes` to every `Approved:` entry. Pending changes are applied in the next run's Phase 0.

## Next Step

Review the pre-filled recommendations and set `Approved: yes` on every entry in `resolutions-v<M>.md`, then re-run this skill on `<reviewed-plan-path>` (or ask for a final round).
