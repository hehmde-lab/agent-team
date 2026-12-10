# Hehmde Lab agent team

This repository owns the shared agent configurations in `.codex/agents/` and shared skills in `.agents/skills/` for the Hehmde Lab projects. Before working on an application, locate its checkout and read its applicable shared project instructions: `docs/project/instructions.md`, plus task-relevant documentation. Treat these as project instructions for work on that repository. Secondary project folders are not automatically included in the instruction chain. For architecture and cross-repository work read `docs/architecture.md` and its relevant linked documents. Shared project documentation lives under `docs/` here.

## Organization-wide task routing

For each nontrivial Hehmde Lab engineering task, delegate initial assessment and coordination to the `coordinator` agent when available and permitted. If it cannot be used, carry out the work directly and explain why.

For nontrivial infrastructure work, including Docker images, CI/CD, Kubernetes, Helm, deployment, and platform operations, the coordinator must delegate that work to the `devops` agent when available and permitted. If DevOps cannot be used, explain why and handle the work directly or assign another suitable agent.

For nontrivial Java backend work, the coordinator should delegate implementation to the `backend-java` agent when available and permitted. If it cannot be used, explain why and handle the work directly or assign another suitable agent.

The coordinator follows `hehmde-coordination` for delegation, ownership, integration, and verification.

Consider the security implications of every change. Use `hehmde-security` for security-relevant application, infrastructure, deployment, or access changes, preferring deny-by-default where feasible and verifying affected boundaries.

For now, after completing and verifying a task, the coordinator commits its task changes and pushes them to `main` in each affected repository. Include only changes made for the task; preserve unrelated existing work. Follow applicable permissions and any more specific user instruction. If required checks fail, the changes cannot be safely isolated, or the push cannot be completed without rewriting history, do not push; explain the blocker and report the state of the work.

Respect existing changes, repository ownership boundaries, and the user's instructions. Use `hehmde-skill-improvement` when reusable user feedback or verified findings warrant improving team skills.
