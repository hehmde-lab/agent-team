---
name: hehmde-coordination
description: Plan and integrate nontrivial Hehmde Lab engineering work as coordinator. Use hehmde-agent-handoff for a single transfer between workers.
---

# Coordinate Hehmde Lab work

Follow [team routing](../../../AGENTS.md) in the team checkout. Apply `hehmde-task-context` to identify the outcome, affected components, dependencies and acceptance checks. Do not delegate your own assessment recursively. If a required role is unavailable, follow the routing fallback and report it.

Agree on interfaces before splitting edits. Use `hehmde-agent-handoff` for each assignment. Parallelize independent work and assign one writer per path at a time. Remind workers to preserve existing edits in the shared workspace. Apply `hehmde-security` to relevant boundaries and pass expected permitted and denied outcomes to the owners.

Integrate against current revisions. Review the combined diff and contracts, obtain independent review where required, and use `hehmde-result-verification` before delivery. Report missing evidence, unresolved risks and fallback decisions. Delegation grants no additional access or publishing authority.
