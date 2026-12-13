# Project instructions

## Required orientation for a new chat

Before making a non-trivial change, read these documents in order:

1. [Current architecture and product handoff](architecture.md) — implemented architecture, API, media lifecycle, local/Kubernetes topology, and known gaps.
2. [Home platform integration](platform-integration.md) — Gugum's contract with the separate shared-infrastructure workspace.
3. [User stories](user-stories.md) — accepted product and UI behaviour.
4. [Backlog](backlog.md) — intentionally deferred work.
5. [Kubernetes guide](helm.md) — when changing or diagnosing deployment.

`../architecture.md` and this file are the entry points for future agents. Keep both current when a change modifies product behaviour, API contracts, storage, security, or deployment.

## Project overview
This repository hosts Gugum, a modular family web service with:
- a React frontend for family-facing workflows
- a Java and Spring backend for APIs and business rules
- a PostgreSQL database for shared family data
- Silo object storage for family media, backed by node-local persistent storage

The first product focus is family memory storage. The initial version supports one family and requires role-based authorization from the beginning.

Memories are metadata records in PostgreSQL. Images and videos are private Silo objects; clients upload and download them through short-lived, signed URLs issued by the backend.

## Current scaffold
The repository currently contains:
- a Spring Boot 3.4 backend on Java 21 with Flyway-managed PostgreSQL schema migrations
- a React, TypeScript, and Vite frontend with login, collection browsing, access management, direct signed media uploads, and downloads
- persisted `OWNER` and `MEMBER` accounts, BCrypt password hashing, and signed bearer-token authentication
- collection-based memory APIs: the global **Family memories** collection is available to everyone; users own private collections and grant `VIEW` or `CONTRIBUTE` access by email or role
- albums that group independent memories within a collection; every memory belongs to an album, selected from existing albums or created while adding the memory/package
- paginated album summaries for the four-card album viewport, with active-memory counts and up to five ready-media previews per album
- a protected memory API for creating/listing memories, moving them to a seven-day deleted-memory bucket, restoring or permanently deleting them, and managing image/video upload completion within a collection
- a protected bulk-download API that streams selected ready memory media as one ZIP archive
- a Silo adapter that issues signed view/download URLs and validates completed uploads
- application values at `platform-values.yaml` consumed by the reusable `home-platform/helm/application` chart; shared PostgreSQL, Silo, storage, provisioning machinery, and local Kind setup live in `home-platform`; Gugum owns its infrastructure declaration and routes

## Deployment context
- The service is intended to run on a home server, initially a local PC and later likely a Raspberry Pi 5.
- All services are expected to run as Kubernetes containers.
- The Raspberry Pi host provides shared PostgreSQL and Silo services through the separate `home-platform` workspace and `platform` Kubernetes namespace. Gugum consumes only its restricted database and bucket credentials.
- Family images and videos are stored in the platform Silo service, not PostgreSQL. Gugum never mounts or directly manages the platform storage directories.
- Silo owns its data directory; no FTP, SMB, NFS, or other process may modify Silo object files directly.
- The reusable local Kind cluster, host storage mounts, ingress controller, TLS, and network configuration are managed by the `home-platform` workspace. Gugum ingress uses one shared host, routing Gugum at `/gugum`, its API at `/gugum/api`, and signed media at `/media` without exposing the bucket publicly.
- The checked-in Pi configuration uses `http://hehmde-pi.local`; the deployment script can additionally enable Tailscale at `https://gugum.<tailnet>.ts.net/gugum`, with signed media on the same host at `/media`. Kind may require explicit local routing and media-origin inputs. The bucket remains private.
- Keep deployment decisions compatible with containerized, self-hosted environments.

## Working conventions
- Keep backend and frontend concerns separated.
- Keep every user-facing frontend string in Ukrainian.
- Keep browsing views uncluttered: use focused floating dialogs for creation and collection-access forms rather than permanently expanded forms.
- Design every UI change with a visual language that fits its product context; make it contemporary, distinctive, and creative while preserving clarity and usability. Create and use custom-generated icons or raster images when they materially improve that experience.
- Prefer small, focused modules over large mixed components.
- Use clear naming and descriptive package structure.
- Add tests for new APIs and important business logic.
- After completing and verifying a new feature, commit it and push it to the GitHub `main` branch.
- After every backend change, automatically rebuild and restart the local backend before manual testing so the running service contains the current code.
- Keep environment specific values in configuration files or environment variables.
- Keep all application infrastructure and gateway settings together in the single `platform-values.yaml` file. Supply the complete file to the application chart and use the platform's scoped gateway transformation for the platform chart. Reference externally managed Secrets by name/key; never put secret material in Helm values.
- Use Flyway migrations for every persistent schema change; do not rely on Hibernate schema updates.
- Do not store media bytes in PostgreSQL. Persist object keys, media metadata, upload status, and ownership/audit metadata only.
- Generate object keys server-side. Do not expose permanent storage credentials or make the media bucket public.
- Keep signed URLs short-lived and authorize the API request before issuing them.
- Every memory addition must select an existing album or create a new one. Multi-file additions create separate memories in that album; the **All memories** grid must render assets individually, not as a package card.
- Design for a single-family first release, while keeping extension points for multi-family support later.
- Keep the backend on the dedicated `gugum-media` bucket-scoped credentials supplied through `gugum-platform-secret`; never replace them with platform root credentials.
- Update this file when the repository direction changes.

## Shared agent team

Shared Hehmde Lab agents and skills are maintained in the `hehmde-lab/agent-team`
repository, alongside this document. If they are not automatically
available, locate that checkout and read the relevant skill from `.agents/skills/`.
These project instructions and the shared architecture documentation apply to Gugum work.

## Suggested agent roles
- Product agent: define user stories, priorities, and acceptance criteria.
- Backend agent: implement APIs, persistence, authentication, and domain services.
- Frontend agent: implement UI flows, routing, and state management.
- Data agent: design schemas, reporting, and data quality rules.
- DevOps agent: deployments, Docker, CI/CD, Kubernetes, and observability.
