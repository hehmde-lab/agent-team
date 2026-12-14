---
name: hehmde-server-operations
description: Plan or troubleshoot Debian server and K3s operations, stateful upgrades, backup and recovery for Hehmde Lab.
---

# Debian server operations

Identify the provider and target environment with [task context](../hehmde-task-context/SKILL.md) in the team checkout. For Hehmde Lab use [Home Platform instructions](https://github.com/hehmde-lab/home-platform/blob/main/AGENTS.md) to select the current runbook. For shared platform deployments check the [contract](../../../docs/organization/platform-contract.md) and actual declaration. Distinguish local clusters from the managed server before choosing commands.

Account for the single server's shared failure domain, image architecture compatibility, local persistent storage, capacity, pinned component versions and recovery path. Confirm the actual target context without printing credentials. Use non-mutating diagnostics first when investigating and distinguish observed state from assumptions.

Before stateful or destructive changes follow the platform's verified-backup requirement and applicable restore runbook. Back up PostgreSQL through database tools and Silo via its supported API; never manipulate Silo's data directory. Plan rollout checks and recovery or rollback for affected services. Run live changes only within the user's authorized task and report what was actually verified; do not treat a proposed backup as a verified backup.
