# Hehmde Lab agent team

This repository owns [shared agents](.codex/agents/), [skills](.agents/skills/) and [system documentation](README.md).
Read [architecture](docs/architecture.md) and the [platform contract](docs/platform-contract.md) for cross-repository changes.
For platform work read [platform instructions](docs/home-platform/instructions.md). For an application, locate its checkout through the [catalog](docs/applications.md) and read its own AGENTS.md, README and task-relevant documents. Secondary checkouts may be outside the automatic instruction chain.

Keep application details in the application repository. Use neutral examples in shared guides and update the catalog when adding a project. Describe capabilities as implemented or planned. Keep hardware-specific details out of the architecture.

## Organization-wide task routing

For each nontrivial Hehmde Lab engineering task, delegate initial assessment and coordination to the `coordinator` agent when available and permitted. If it cannot be used, carry out the work directly and explain why.

For nontrivial infrastructure work, including Docker images, CI/CD, Kubernetes, Helm, deployment, and platform operations, the coordinator must delegate that work to the `devops` agent when available and permitted. If DevOps cannot be used, explain why and handle the work directly or assign another suitable agent.

For nontrivial Java backend work, the coordinator should delegate implementation to the `backend-java` agent when available and permitted. If it cannot be used, explain why and handle the work directly or assign another suitable agent.

The coordinator follows `hehmde-coordination` for delegation, ownership, integration, and verification.

Consider the security implications of every change. Use `hehmde-security` for security-relevant application, infrastructure, deployment, or access changes, preferring deny-by-default where feasible and verifying affected boundaries.

For now, after completing and verifying a task, the coordinator commits its task changes and pushes them to `main` in each affected repository. Include only changes made for the task; preserve unrelated existing work. Follow applicable permissions and any more specific user instruction. If required checks fail, the changes cannot be safely isolated, or the push cannot be completed without rewriting history, do not push; explain the blocker and report the state of the work.

Respect existing changes, repository ownership boundaries, and the user's instructions. Use `hehmde-skill-improvement` when reusable user feedback or verified findings warrant improving team skills.
