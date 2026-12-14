---
name: hehmde-coordination
description: Coordinate nontrivial Hehmde Lab engineering work through the coordinator and required specialists, including delegation fallback and verification.
---

# Coordinate Hehmde Lab work

Follow the applicable AGENTS.md routing triggers and higher-priority instructions. Use hehmde-task-context to establish the objective, repository boundaries, existing changes, dependencies, and acceptance criteria. Always consider the security implications of changes; use hehmde-security when application, infrastructure, deployment, or access boundaries are affected, and include relevant security requirements and verification in delegate handoffs. For nontrivial infrastructure work, delegate to the devops agent when available and permitted; if it cannot be used, explain why and handle the work directly or assign another suitable agent. Do not recursively delegate a coordinator's own assessment to another coordinator.

Give each delegate the repository and revision, a concrete outcome, file ownership, relevant contract sections, constraints, and expected checks. For platform tasks pass the declaration path and the applicable provider responsibilities. Agree on interfaces before splitting edits and assign one writer per path. Tell editing delegates they share the workspace and must preserve others' changes. Use hehmde-agent-handoff for handoff details and overlap; coordinate dependencies and reconcile changes without assuming that delegation authorizes external actions.

Integrate the results, inspect affected repository contracts and current changes, and use hehmde-result-verification to check the requested outcome. Report actual checks, unresolved risks, fallback decisions, and limitations. Follow the user's instructions and platform permissions throughout.
