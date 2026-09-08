### 💡 Why this protocol?

Even when using structured authoring tools such as https://github.github.com/spec-kit/, relying on a single model — or even a single-pass secondary review — routinely leaves design blind spots, unstated assumptions, and cross-section contradictions in a specification.

Running multiple distinct model families across escalating constructive, adversarial, and arbitration passes consistently surfaces edge cases and architectural trade-offs that no single model catches alone. This protocol is designed to catch and resolve those gaps early, before implementation begins. See [this presentation on the Consensus Review Protocol](https://docs.google.com/presentation/d/1hm-TmbDlXiyOKYeEbIw32b2dvCoA7LASwfthi1S65Pg/edit?slide=id.g3df0bc42be9_2_131#slide=id.g3df0bc42be9_2_131) for background and examples.

### 🛠️ How it works

Given a technical specification, skill, or design document, the protocol runs (by default) three AI models — the newest GPT Sol, Gemini Carbon, and Claude Opus versions offered by your harness, resolved at the start of each round — through three sequential phases, with all models running in parallel within each phase:

* :blue_circle: Blue Team acts as a structural advocate. It verifies that the spec can be executed as written, checks internal coherence across sections and companion files, and lists load-bearing assumptions and clarifying questions.
* :red_circle: Red Team attacks the spec. It uses the Blue Team's assumptions as a target list to hunt for flaws, missing edge cases, contradictions, and compound risks, while also looking for defects Blue missed.
* :purple_circle: Purple Team acts as the chaos-engineering and arbitration panel. It stress-tests the spec against failure scenarios and arbitrates the Red Team's findings to determine what genuinely needs fixing.

Severity changes between phases require a majority, full dismissal requires unanimous agreement across surviving models, and Red and Purple follow **Anti-Echo-Chamber** discipline so they independently verify prior claims rather than restate them.

To prevent review churn and spec bloat, every phase also enforces **Proportionality**:

* Any finding that proposes adding a rule, field, artifact, section, or check must state whether the failure it prevents is demonstrated by concrete evidence or merely anticipated, whether an existing mechanism already covers it, and whether the added complexity costs more than the failure itself.
* Returning zero findings is treated as a legitimate outcome rather than a failed review, preventing manufactured nitpicks as a specification matures.
* Remedies favor the smallest effective change (deleting contradicted or dead text rather than layering annotations), reviews and spec edits follow **Prose-First** discipline rather than code dumps, and decision rationale stays in the resolutions and review history files rather than inflating the specification.

### 🛡️ Why it is safe to rely on

* Under **NEVER GUESS**, whenever a requirement, trade-off, or edit target is ambiguous, the models and the orchestrator surface an explicit question for the Tech Lead or pause in session rather than making a silent assumption.
* Models advise, while only the Tech Lead approves changes and decides when the specification is sound. Each round produces a single human-readable resolutions file opening with a round synthesis and dismissal table, followed by pre-filled recommendations and execution notes gated by approval lines — nothing is applied until the Tech Lead reviews and approves every entry.
* Approved changes are applied atomically before the next review begins, honoring dependencies across the specification and any companion files. If an edit is declined live in session, only that item's changes are reverted, and round outputs are staged safely so interrupted runs can resume without losing or overwriting work.
* Rather than scripting how a model writes code, the protocol focuses strictly on cross-family specification review before coding, enforces mechanical invariants through deterministic Python checkers rather than prose rules alone, and requires explicit human sign-off before any change lands.

### 🤑 A fair warning on token cost

Keep an eye on token usage when running multi-round reviews.

By default, each round runs your specification through three frontier models across three phases (nine sub-agent runs), and later phases read the document under review alongside the reviews produced earlier in the same round.

Several mechanisms keep context bounded and prevent diff tunnel vision:

* Before launching a new review round, the orchestrator applies the previously approved resolutions to produce the updated specification and feeds reviewers a compact diff and decision extract rather than full historical files — while still requiring every reviewer to evaluate the specification in full as a standalone document.
* Reference templates and fallback rules are loaded just in time only by the phase that needs them, and reviewer outputs follow **Economy of Expression** while keeping the resolutions file easy for a human to read.
* The context budget checker warns when a specification exceeds 10,000 words and pauses for confirmation in session before any phase whose single-recipient input would exceed 80,000 words.

Even though the Orchestrator accounts for a substantial share of each round's input and output tokens — carrying the skill instructions, the specification, and all nine reviews while generating the resolutions file and completion report — keep a strong, large-context model as the Orchestrator rather than downgrading it to cut costs. Because the Orchestrator applies approved prose edits and synthesizes all nine reviews into Tech-Lead decisions, a single imprecise edit or synthesis error can trigger an extra review round that costs far more than a cheaper orchestrator model saves.

### 🗜️ Session compaction between rounds

On token-metered or AI-credit subscriptions, keeping a single Orchestrator session until the specification is finalized while manually compacting context between rounds offers a strong balance between continuity and cost. Reviewer sub-agents always launch in fresh context windows, whereas a single review round can add hundreds of thousands of tokens to the Orchestrator's window — and on large-context models, automatic compaction typically triggers only near the top of the window (around 80% capacity), so stacking uncompacted rounds or resuming after provider prompt-cache timeouts repeatedly re-sends that large history.

* Finish discussing or editing the resolutions file and mark every entry `Approved: yes` before compacting (where your harness supports manual compaction, such as `/compact`): editing resolutions first reuses the completed round's warm context, whereas compacting earlier forces the Orchestrator to re-read files whose tokens then ride along through every phase of the next round.
* Pass focus instructions when compacting so the summary drops closed-round bulk without losing active state — for example:
  `/compact drop raw review outputs and superseded round details; keep the active specification path and version, pending resolutions status, Tech Lead preferences, and latest in-session decisions`
* Keep provider prompt caches warm: once a round starts, let its phases run straight through without long idle pauses so each Orchestrator turn hits cached prefixes, and when stepping away between rounds, run compaction before leaving while the cache is still warm — compaction sends the full conversation once to generate its summary, so compacting while cached reads at discounted rates and leaves only a small summary to prefill uncached upon return.
* Starting a brand-new session remains a reasonable choice on harnesses without manual compaction, whenever you prefer a clean slate, or when switching to review implementation code against a finalized specification so spec-authoring history does not mask gaps.

### How to use

Start a review with a prompt such as `please run a consensus review of <spec-file>`. You can also specify the number of models and their names in the prompt on any round.

When a round completes, the orchestrator displays a Completion Report (saved in the review directory), updates the review history changelog, and writes a resolutions file for that version:

1. Open the resolutions file to review the round synthesis, findings, and open questions. You can edit minor fields directly, or discuss changes with the Orchestrator in the same session and ask it to update the resolutions file for medium or larger revisions — since applied entries need precise, self-contained execution notes (target sections, companion paths, and anchors) and the Orchestrator already holds the full round context. Once satisfied, mark every entry `Approved: yes`.
2. To add your own items, follow the instructions at the top of the resolutions file: either ask the Orchestrator in session to draft a direct Tech-Lead finding entry (so it supplies the detailed execution notes needed for immediate application at the start of the next round), or write free-form notes yourself in the Additional Tech Lead Input section at the bottom if you want the Blue, Red, and Purple teams to evaluate them first.
3. Once all entries are marked `Approved: yes`, optionally compact the session with focus instructions (see above), then prompt `please go for another round`. The orchestrator validates your resolutions, applies the approved changes to mint the next version of the document under review, and runs the next review cycle.

### When to stop (and re-opening later)

How many rounds are worthwhile depends on the size, novelty, and risk of the specification — stopping is always the Tech Lead's call. Use the **Proportionality** signals in the resolutions file to reject speculative suggestions early rather than chasing diminishing returns; standard completion reports also indicate whether review prerequisites are met (no surviving blockers and all conditional verdicts resolved).

* When you consider the spec ready once the remaining approved resolutions land, approve the resolutions file and ask for a final round (for example, `go for a final round`). This only runs the setup and applies your resolutions (skipping the review phases) to mint a new version of the document under review. This will also update the review history and write a final-round completion report with factual finalization details and session statistics. The orchestrator will ask for confirmation before applying changes if any unreviewed blockers, modified resolutions, unrejected conflicted findings, Tech-Lead items, or unacted standalone Open Questions or Additional Tech Lead Input are present in the resolutions file.
* Re-running the skill later on a finalized specification starts a clean re-open, minting a new version so reviewers evaluate the full specification with fresh eyes (with optional prior decision context if requested).

### 🧰 Helper scripts

The skill's `scripts/` directory holds deterministic Python 3 (stdlib-only) checkers for model resolution, workflow state and re-run guards, context budgets, resolutions completeness, dependency chains, completion report conformance, and final-round statistics. The orchestrator runs them automatically when Python is available and falls back to documented manual rules otherwise. Run the test suite from the repository root with `python3 -m pytest -q tests/consensus-review-protocol` (tests live outside the skill directory so they are not distributed to consumer repositories).

### Getting started

Natural trigger phrases such as `consensus review`, `blue-red-purple review`, `go for another round`, `next review iteration`, and `wrap it up` work automatically — point the skill at any specification, design document, or skill file to begin.
