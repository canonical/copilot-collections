---
name: scratchpad
description: 'Coordinates TDD Architect, Planner, and Builder handoffs through a repository-local scratchpad. Use when initializing, reading, updating, validating, or handing off TDD workflow state.'
---

# Scratchpad

Use this skill to preserve TDD workflow state across Architect, Planner, and Builder agents. The skill defines file and schema conventions; it is not a callable tool. Perform reads and writes with the normal file tools available to the active agent.

## Location and identity

Store one file per work item at:

```text
.github/sessions/SCRATCHPAD-[IDENTIFIER].md
```

Choose the identifier in this order:

1. An explicit identifier supplied by the user or upstream agent.
2. A reference found in the requirement or branch name.
3. A short user-approved descriptive identifier.
4. A timestamp in `YYYYMMDD-HHMMSS` form when no stable identifier exists.

For identifiers from any source, preserve the original reference and its native format in the scratchpad content, not necessarily in the filename. Before constructing the filename, percent-encode every identifier character except ASCII letters, digits, `.`, `_`, and `-` (including encoding `%`, `/`, and `\`), so the identifier is a single filename component. Do not infer a tracker-specific format. Pass the exact repository-relative path in every handoff and use that path instead of rediscovering the file from the branch.

## Required structure

Follow [SCRATCHPAD_SCHEMA.md](./SCRATCHPAD_SCHEMA.md). Every scratchpad contains these sections in order:

1. `## Architectural Context`
2. `## Test Design`
3. `## Implementation Progress`
4. `## Approval Log`
5. `## Roadblocks & Decisions`

Initialize empty sections without inventing data. The agent responsible for a section updates it; receiving agents validate it before proceeding.

## File operations

- Create the `.github/sessions/` directory when needed.
- Read the full scratchpad before changing a section.
- Preserve sections owned by other agents.
- Replace or append only the relevant section after validating its current content.
- Record ISO 8601 timestamps for approvals and checkpoint decisions.
- Do not claim a write succeeded unless the file exists and contains the expected section.
- Treat the scratchpad as workflow state in the repository; follow the target repository's policy for whether it is committed or ephemeral.

## Status values

- Section status: `not-started`, `in-progress`, or `complete`.
- Batch status: `pending`, `in-progress`, `pass`, or `fail`.
- Do not use mixed capitalization or introduce stage-specific alternatives.

## Handoff validation

Before handoff, validate the section completed by the current agent:

- Architect to Planner: `Architectural Context` is `complete`, paths and patterns are verified, and Architect approval is recorded.
- Planner to Builder: `Test Design` is `complete`, all criteria map to tests, batches have verification commands, and Planner approval is recorded.
- Builder to Planner: implementation status, commands, results, and unresolved risks are current; no batch remains `in-progress` at a checkpoint.

If validation fails, stop, report the missing fields, and do not advance the workflow.

## Roadblocks

Write roadblocks to `## Roadblocks & Decisions` with the affected behavior, verified evidence, attempted approaches, and the decision needed. Surface the roadblock to the user immediately and resume only after the plan or context is revised.
