---
name: hehmde-task-context
description: Orient any Hehmde Lab agent before nontrivial work in applications or Home Platform, including cross-repository changes.
---

# Establish task context

1. Locate each target from the task, repository identity and checkout. Check the requested revision and local changes. For latest-branch work resolve the remote first. Preserve edits and report any unavailable revision.
2. Read applicable local instructions and the [team rules](../../../AGENTS.md). Select only the sections, code and checks relevant to the outcome. Distinguish accepted behavior from proposals. Without local instructions, use the README, manifests, tests and CI.
3. Look for `platform-values.yaml` at the root of the target Hehmde Lab application. Use its components and enabled services to identify dependencies. For standalone work, follow local conventions. Never infer permission or live state from a file.
4. For changes to deployment, storage, provisioning, identity, gateway or networking, check the [organization contract](../../../docs/organization/platform-contract.md) when the application participates, is joining or leaving, or the provider is changing. Identify the owner of each change and compare values with the relevant chart and implementation. Use [architecture](../../../docs/organization/architecture.md) for cross-system decisions and [onboarding](../../../docs/organization/application-onboarding.md) for new integrations. No project list or per-app integration document is required.
5. Set acceptance criteria, checks and relevant failure cases. Include repository revisions, affected paths, ownership, constraints and unresolved assumptions in the handoff. Flag missing dependencies and complete independent checks.
