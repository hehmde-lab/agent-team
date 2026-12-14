---
name: hehmde-server-operations
description: Plan or troubleshoot Debian server and K3s operations, stateful upgrades, backup and recovery for Hehmde Lab.
---

# Debian server operations

Read agent-team/docs/home-platform/instructions.md and the relevant architecture and runbooks under agent-team/docs/home-platform. For deployment read the target application's README and agent-team/docs/platform-contract.md. Distinguish local Kind from the managed server before choosing commands.

Account for the single server's shared failure domain, image architecture compatibility, local persistent storage, capacity, pinned component versions and recovery path. Confirm the actual target context without printing credentials. Use non-mutating diagnostics first when investigating and distinguish observed state from assumptions.

Before stateful or destructive changes follow the platform's verified-backup requirement and applicable restore runbook. Back up PostgreSQL through database tools and Silo via its supported API; never manipulate Silo's data directory. Plan rollout checks and recovery or rollback for affected services. Run live changes only within the user's authorized task and report what was actually verified; do not treat a proposed backup as a verified backup.
