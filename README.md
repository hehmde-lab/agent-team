# Hehmde Lab engineering

Start in the repository that owns the task. Its `AGENTS.md` and implementation supply local context. Use [team instructions](AGENTS.md) for routing. The [agent profiles](.codex/agents/) and [skills](.agents/skills/) are shared across projects.

## Engineering

- [Workflow](docs/engineering/workflow.md) covers discovery, delegation and handoffs.
- [Documentation ownership](docs/engineering/documentation.md) explains where to keep changes.
- [Code quality](docs/engineering/code-quality.md) defines formatting, feature ownership and test expectations.
- [Verification](docs/engineering/verification.md) covers checks and reporting.

## Organization standards

| Task | Start here |
| --- | --- |
| Design or review a user interface | [UI standards and project design briefs](docs/organization/ui-design.md) |
| Understand system boundaries | [Architecture](docs/organization/architecture.md) |
| Work on the Android host or an application module | [Mobile responsibilities](docs/organization/mobile.md) and the required [hehmde-mobile skill](.agents/skills/hehmde-mobile/SKILL.md) |
| Change shared infrastructure, identity, storage, routing or deployment | [Platform and application contract](docs/organization/platform-contract.md) |
| Add an application | [Onboarding](docs/organization/application-onboarding.md) and [starter AGENTS.md](templates/AGENTS.md) |
| Review access, data protection or deployment risk | [Security](docs/organization/security.md) |
| Build or release | [CI/CD](docs/organization/ci-cd.md) |

Each participating application declares its requirements in a single root `platform-values.yaml`. Adding a conforming application requires no edit here. For charts, images, server setup and recovery use [Home Platform](https://github.com/hehmde-lab/home-platform/blob/main/README.md).

**Implemented** describes repository capabilities. Verify actual activation, effective access and backups in the target environment. **Planned** describes outstanding work.
