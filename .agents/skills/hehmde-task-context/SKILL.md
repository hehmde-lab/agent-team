---
name: hehmde-task-context
description: Start or resume Hehmde Lab repository work. Identify relevant instructions, components, revisions and verification scope, including standalone and cross-repository tasks.
---

# Establish task context

1. Locate each target from the task and repository identity. Check the requested revision and local changes. For latest-branch work resolve the remote first. Preserve edits and report any unavailable revision.
2. Read applicable local instructions and the [team rules](../../../AGENTS.md). If an installed skill lacks its parent documents, resolve team links from the matching `agent-team` checkout under `.agents/skills/<skill>/` or read those paths at the same revision from the team repository. Avoid guessing paths relative to the target app. Report unavailable rules and continue independent work.
3. Read only sections, implementation and checks relevant to the outcome. Without local instructions use the README, manifests, tests and CI. Distinguish accepted behavior from proposals. For changes inspect `lab verify --plan` from the target root. Identify affected components and dependents. If tooling is missing, report it and inspect native checks.
4. A root `platform-values.yaml` declares participation. For deployment, storage, provisioning, identity, gateway or networking changes affecting participants, new or departing apps or the provider, check the [contract](../../../docs/organization/platform-contract.md) and actual provider implementation. Use [architecture](../../../docs/organization/architecture.md) for cross-system decisions and [onboarding](../../../docs/organization/application-onboarding.md) for new integrations. A UI-only edit does not require platform checks during investigation. Follow local conventions for standalone work. A declaration proves neither permission nor live state.
5. When a feature changes setup, trace its [setup entry points](../../../docs/organization/platform-contract.md#setup-entry-points) in Home Platform. Include the applicable script changes and tests in the same task. Full platform setup must work through `scripts/setup-home-platform.sh` by default, without opt-outs or extra setup commands. All application setup and updates use `scripts/setup-application.sh`. Verify a fresh install and a rerun or upgrade through each affected script.
6. For user interface work, pair the [UI standards](../../../docs/organization/ui-design.md) with the application's `README.md#ui-design` section when present. Inspect the affected screen and its existing patterns. Carry the project's design intent into the handoff and visual checks.
7. Identify owners, acceptance checks and relevant failure cases. Pass revisions, paths, constraints and unresolved assumptions with any handoff.
