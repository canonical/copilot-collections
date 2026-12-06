# Scratchpad Schema

This schema defines the repository-local state shared by the TDD Architect, Planner, and Builder. Use it with the [scratchpad skill](./SKILL.md).

## File shape

```markdown
# SCRATCHPAD: [IDENTIFIER] [short description]

## Architectural Context
Status: [not-started|in-progress|complete]

## Test Design
Status: [not-started|in-progress|complete]

## Implementation Progress

## Approval Log

## Roadblocks & Decisions
```

Store the file at `.github/sessions/SCRATCHPAD-[IDENTIFIER].md`. Keep the identifier project-neutral and pass the exact repository-relative path between agents.

## Architectural Context

Owner: TDD Architect.

Required fields:

- `Status`
- `Global Invariants`: verified repository or task constraints.
- `Primary Files`: verified files expected to change and why.
- `Secondary Files`: verified files potentially affected by dependencies.
- `Patterns & References`: existing files that establish the local conventions.

Optional fields:

- `Dependency Graph`
- `Assumptions`
- `Risks and Questions`

Reference repository paths rather than line numbers. Distinguish verified facts from assumptions. Set `Status: complete` only after all required fields are present and the user approves the context map.

## Test Design

Owner: TDD Planner.

Required fields:

- `Status`
- `Requirement Reference`: tracker reference or neutral description.
- `Acceptance Criteria & Test Mapping`: one row per criterion and planned test.
- `Batch Structure`: ordered batches that the Builder can execute independently.
- `Test Data Requirements`: fixtures, fakes, mocks, services, and environment setup.
- `Technical Context`: affected components, verified project commands, dependencies, and existing patterns.
- `Scope and Risks`: exclusions, assumptions, and unresolved concerns.

Optional fields:

- `Coverage Target`: include only a target supplied by project configuration or the user.
- `Compatibility and Migration`
- `Performance and Resilience`

Recommended acceptance mapping:

```markdown
| Criterion | Test | Level | Observable scenario |
| --- | --- | --- | --- |
| AC1 | test-name | unit | setup, action, expected result |
```

Recommended batch format:

```markdown
### Batch 1: [goal]
Status: pending
Targets: [verified paths]
Tests: [ordered scenarios]
Test data: [fixtures and setup]
Verify: [exact project command]
Prerequisites: [none or earlier batch]
```

Set `Status: complete` only after every criterion is mapped, batches are executable, and the user approves the plan.

## Implementation Progress

Owner: TDD Builder.

For each planned batch record:

```markdown
### Batch 1: [goal]
Status: [pending|in-progress|pass|fail]
Tests run: [commands]
Result: [result or failure reason]
Files changed: [paths]
Refactoring notes: [notes]
```

Use lowercase batch statuses consistently. Do not leave a batch as `in-progress` when pausing at a checkpoint. Coverage measurements may be recorded when applicable, but are not required for every change.

## Approval Log

Owners: all agents at their decision points.

Use ISO 8601 timestamps:

```markdown
- Architect Approval: 2026-01-01T10:00:00Z - approved with [notes]
- Planner Approval: 2026-01-01T11:00:00Z - approved with [notes]
- User Checkpoint 1: 2026-01-01T12:00:00Z - Batch 1 approved
```

Record revisions and the user decision that resolved them. Receiving agents verify the approval required for their stage before continuing.

## Roadblocks & Decisions

Owner: the agent that discovers the item; read by every receiving agent.

For an active roadblock record:

- affected test, criterion, file, or behavior;
- verified evidence and current conflict;
- approaches attempted;
- decision or clarification needed;
- owner of the next action.

For a resolved decision record the chosen option, rationale, and ISO 8601 resolution time. Active roadblocks stop the current workflow until resolved.

## Handoff checklist

Architect to Planner:

- [ ] `Architectural Context` status is `complete`.
- [ ] Required context fields are present.
- [ ] Paths and references are verified.
- [ ] Architect approval is recorded.

Planner to Builder:

- [ ] `Test Design` status is `complete`.
- [ ] Every acceptance criterion maps to a test.
- [ ] Batches, targets, test data, and project commands are recorded.
- [ ] Planner approval is recorded.

Builder checkpoints:

- [ ] The current batch has a lowercase terminal status or a new execution state with a documented reason.
- [ ] Commands and results are recorded.
- [ ] No batch is left `in-progress` at a user checkpoint.
- [ ] New roadblocks are recorded before handoff.
