---
name: hehmde-pi-operations
description: Plan or troubleshoot Raspberry Pi and K3s operations, stateful upgrades, backup and recovery for Hehmde Lab.
---

# Raspberry Pi operations

Read agent-team/docs/home-platform/instructions.md and the relevant architecture and runbooks under agent-team/docs/home-platform. For Gugum deployment read agent-team/docs/gugum/helm.md and platform-integration.md. Determine whether the task concerns local Kind or the Pi before choosing commands.

Account for the single-node Pi's shared failure domain, ARM64 images, local persistent storage, capacity, pinned component versions and recovery path. Confirm the actual target context without printing credentials. Use non-mutating diagnostics first when investigating and distinguish observed state from assumptions.

Before stateful or destructive changes follow the platform's verified-backup requirement and applicable restore runbook. Back up MySQL through database tools and MinIO via its supported API; never manipulate MinIO's data directory. Plan rollout checks and recovery or rollback for affected services. Run live changes only within the user's authorized task and report what was actually verified; do not treat a proposed backup as a verified backup.
