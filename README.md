# Hehmde Lab

The lab runs private applications on a shared Debian server. This repository holds the system design, operating guides and agent instructions. Each application keeps its own setup, features and release procedure in its repository.

## Start here

| I want to… | Start with | Then read |
| --- | --- | --- |
| Understand the system | [Architecture](docs/architecture.md) | [Platform and application contract](docs/platform-contract.md) |
| Work on an existing service | [Application catalog](docs/applications.md) | The application's README and AGENTS.md |
| Prepare a server | [Debian bootstrap](docs/home-platform/runbooks/debian-bootstrap.md) | [Private access](docs/home-platform/runbooks/tailscale-access.md) |
| Add a new service | [Application onboarding](docs/home-platform/runbooks/application-onboarding.md) | [Application chart](docs/home-platform/application-chart.md) |
| Maintain shared infrastructure | [Platform architecture](docs/home-platform/architecture.md) | [Platform chart](docs/home-platform/platform-chart.md) and [images](docs/home-platform/images.md) |
| Release a change | [Build and deployment](docs/ci-cd.md) | [Security checks](docs/security.md) |
| Protect or recover data | [Backup and restore](docs/home-platform/runbooks/backup-restore.md) | Recovery checks in the owning application's README |

**Implemented** means that the repository contains the capability. An operator may still need to configure or enable it. **Planned** describes work that remains to be built. Check the target cluster before relying on a specific deployment or a backup.

## Keeping these guides current

Update the shared contract when a change affects both repositories. Keep application names and links in the catalog, and use neutral examples throughout the shared guides. The [Home Platform repository](https://github.com/hehmde-lab/home-platform) holds the charts, scripts and workflows.

For agent-assisted work, start with [team instructions](AGENTS.md) and [platform instructions](docs/home-platform/instructions.md) or the target application's own instructions.
