# Hehmde Lab agent team

This repository owns [agents](.codex/agents/), [skills](.agents/skills/), [engineering methods](docs/engineering/workflow.md) and [organization standards](README.md#organization-standards).

## Find the applicable rules

Start in the target repository identified by the task. Read its applicable instructions and the sections relevant to the requested behavior. Check secondary repositories explicitly when crossing a boundary. Use [task context](.agents/skills/hehmde-task-context/SKILL.md) even if the client does not discover the skill.

A root `platform-values.yaml` declares an application's participation in the shared platform. When a task touches platform deployment, provisioning, storage, identity, networking or another shared interface, read the relevant [contract](docs/organization/platform-contract.md) sections and check the affected values against the provider. Include new applications and changes that remove a declaration. For onboarding use the [shared procedure](docs/organization/application-onboarding.md). For implementation and operations follow [Home Platform instructions](https://github.com/hehmde-lab/home-platform/blob/main/AGENTS.md). Standalone tasks need only the applicable engineering and local rules.

Keep examples neutral. A standard application requires no shared repository edits. Follow [documentation ownership](docs/engineering/documentation.md) and distinguish implemented capabilities from planned work.

## Organization-wide task routing

For each nontrivial Hehmde Lab engineering task, delegate initial assessment and coordination to the `coordinator` agent when available and permitted. If it cannot be used, carry out the work directly and explain why.

For nontrivial infrastructure work, including Docker images, CI/CD, Kubernetes, Helm, deployment, and platform operations, the coordinator must delegate that work to the `devops` agent when available and permitted. If DevOps cannot be used, explain why and handle the work directly or assign another suitable agent.

For nontrivial Java backend work, the coordinator should delegate implementation to the `backend-java` agent when available and permitted. If it cannot be used, explain why and handle the work directly or assign another suitable agent.

The coordinator follows `hehmde-coordination` for delegation, ownership, integration, and verification.

Consider the security implications of every change. Use `hehmde-security` for security-relevant application, infrastructure, deployment, or access changes, preferring deny-by-default where feasible and verifying affected boundaries.

For now, after completing and verifying a task, the coordinator commits its task changes and pushes them to `main` in each affected repository. Include only changes made for the task; preserve unrelated existing work. Follow applicable permissions and any more specific user instruction. If required checks fail, the changes cannot be safely isolated, or the push cannot be completed without rewriting history, do not push; explain the blocker and report the state of the work.

Respect existing changes, repository ownership boundaries, and the user's instructions. Use `hehmde-skill-improvement` when reusable user feedback or verified findings warrant improving team skills.
