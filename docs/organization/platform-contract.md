# Platform and application contract

A project declares its needs in one non-secret `platform-values.yaml`. A trusted operator reviews that file and installs the **application** chart. The **home-platform** chart supplies shared infrastructure. Never pass an application's entire values file to the platform chart. Some keys have different meanings in the two charts.

## Discover the contract

For a Hehmde Lab application, use the repository-root `platform-values.yaml` as the declaration. Inspect the actual components, requested infrastructure, gateway flags and chart defaults. A file alone proves neither live deployment nor access. Apply this contract to onboarding, provider changes and affected consumers even when the declaration is being created or removed.

This document defines shared responsibilities. Keep implementation and recovery procedures with the provider. The application owns its values, behavior and tests. Record exceptional constraints in its README only when needed. A standard application needs no separate integration document or registration in a list of projects.

## Who owns a change?

| Decision | Platform team and operator | Application team |
| --- | --- | --- |
| Host and storage | Prepare Debian, K3s, networking, storage, quotas and capacity | Request resources and monitor application growth |
| Releases | Maintain shared charts and publishing workflows. Approve privileged changes | Build components, define probes, services and resource limits, choose compatible image digests |
| PostgreSQL | Run the server, protect the administrator account and provision separate databases and roles | Choose database and role names, run schema migrations and own the records |
| Silo | Operate S3 storage and provision private buckets, policies, accounts and quotas | Declare bucket needs, authorize access, generate keys and manage object lifecycle |
| Identity | Operate Authentik, protect the administrator identity, manage membership and MFA | Define registration, group requirements, routes and application permissions |
| Networking | Manage TLS, Tailscale, Traefik, admission rules and shared policies | Declare ports, allowed clients, public origin and path handling |
| Secrets | Supply administrator and registry credentials outside Helm, operate restricted provisioning | Reference only needed keys, supply application-specific Secrets and coordinate rotation |
| Recovery | Back up shared state and restore to an isolated target | Check schema, ownership, permissions and consistency between records and objects |

## From values to running application

```mermaid
sequenceDiagram
  participant App as Application team
  participant Ops as Platform operator
  participant Helm as Application release
  participant Jobs as Provisioning Jobs
  participant Data as PostgreSQL and Silo
  App->>Ops: Values and release digests
  Ops->>Helm: Review and install in the app namespace
  par Requested infrastructure
    Helm->>Jobs: Start Jobs in platform
    Jobs->>Jobs: Create or validate restricted app Secret
    Jobs->>Data: Provision requested resources
  and Workloads
    Helm->>Helm: Create Services and start Pods
  end
  Helm-->>Ops: Check Jobs and workload readiness
  opt Shared gateway
    Ops->>Ops: Check registration, membership and recovery
    Ops->>Helm: Activate routes in a later revision
  end
```

1. **Reserve names.** Check release and namespace, shared resource names, database role, bucket, hostname, routes and capacity. Names in `platform` must be unique across releases.
2. **Choose services.** Database and media are independent. Each enabled service requires either `clientComponents` or `clientPodSelectors`. Allow only the clients that actually need the port.
3. **Supply configuration.** Keep runtime variables aligned with provisioned names. Use ConfigMaps for endpoints and Secret references for credentials. The application chart's `platform.namespace` is a string. The platform chart uses `platform.namespace.name`.
4. **Wait for both sides.** Provisioning Jobs are ordinary revision-specific resources. Pods may start before provisioning finishes. Use `--wait --wait-for-jobs` and inspect Jobs in `platform` as well as the application rollout. A missing Secret can block Pods while a Job fails.
5. **Activate private access separately.** When using the shared gateway, install registration with routes disabled. With automatic reconciliation, the Helm hook checks the imported policy and outpost assignment. A later upgrade checks protected evidence before activating routes. See [security](security.md).

## Runtime interface

| Resource | Default | What the application consumes |
| --- | --- | --- |
| PostgreSQL | `postgres.platform.svc.cluster.local:5432` | Its database and `POSTGRES_USERNAME`, `POSTGRES_PASSWORD` |
| Silo | `http://silo.platform.svc.cluster.local:9000` | Its private bucket and `SILO_ACCESS_KEY`, `SILO_SECRET_KEY` |
| Restricted Secret | `<app>-platform-secret` with naming conventions | Only keys for requested services in the app namespace |
| Runtime ConfigMap | `<app>-platform-contract` with `applicationConfig.enabled` | Application-defined environment keys |
| Optional bootstrap | Immutable `platform-bootstrap` ConfigMap | `administratorSubject` from the protected platform configuration |

Apps connect through Services and never mount platform data directories. The application maps Secret keys to its own variable names. An existing restricted Secret must match the declared username and include every required key. Provisioning stops on missing keys. Enabling another service later requires preparing its keys first.

## Changing or removing a release

- Reuse the same persistent identifiers. Changing a name targets a different resource. Migrate data explicitly and coordinate endpoint, identity and schema changes with every affected consumer.
- Removing a declaration or uninstalling Helm does not clean up the database, role, bucket, object account or Job-created Secret. Deleting the namespace **does** remove its Secrets. Preserve recovery material and separately review access revocation and data removal.
- Before moving resources between releases, verify backups and rehearse the exact transition on an isolated cluster. Inspect both stored manifests and live ownership. Preserve live `helm.sh/resource-policy: keep` protection until the old release drops the resources. Check existence and ownership after each step. `--take-ownership` alone cannot prevent deletion.
- Keep admission guards active throughout a gateway migration. A changed blueprint or evidence format can require route downtime and a new registration stage.

[Application chart options](https://github.com/hehmde-lab/home-platform/blob/main/docs/application-chart.md) · [Onboarding walkthrough](application-onboarding.md) · [Recovery plan](https://github.com/hehmde-lab/home-platform/blob/main/docs/runbooks/backup-restore.md)
