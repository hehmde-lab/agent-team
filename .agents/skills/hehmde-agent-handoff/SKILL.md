---
name: hehmde-agent-handoff
description: Transfer work between agents or sessions, assign overlapping responsibilities or resume a delegated change. Skip uninterrupted single-owner tasks.
---

# Hand off work

- **Assignment** — Give the outcome, request, each repository and base revision, owned paths, existing edits to preserve, interface dependencies, constraints, risks and acceptance checks. For a shared platform change include the declaration and affected provider contract. Assign one writer per path and coordinate any transfer before editing.
- **Return** — Identify the revision inspected, changed paths, concrete results, working directories, commands, failures, skipped checks and open questions. Distinguish verified behavior from proposals.
- **Resume** — Compare the reported revision and paths with current HEAD, local changes and new files. If they differ, inspect the intervening changes, reconcile ownership and repeat affected checks before integrating. Never overwrite another worker's changes or reuse a stale pass.

A handoff grants no permission to launch agents, publish or deploy.
