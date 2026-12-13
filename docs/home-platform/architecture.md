# Home platform architecture

> The Pi uses an Authentik gateway on Tailscale HTTPS with Traefik isolated behind a ClusterIP service and a proxy-scoped network policy. On 2026-12-13, synthetic tests verified member login and MFA, nonmember denial, identity-header clearing, and selected LAN/Pod bypass denials; the temporary target was removed. The live release is Helm revision 15, reconciled to published Home Platform chart 0.10.1. Gugum and its real application/media flows remain undeployed and unverified. See the chart authorization guide for recovery and remaining controls.

This is the canonical architecture for the reusable home-server platform that hosts Gugum and may later host other
family services. Application repositories contain their workloads and the manifests that consume this platform;
shared host, database, object-storage, and cluster infrastructure belongs here.

The new service-owned infrastructure declaration is described in
[service-infrastructure-proposal.md](service-infrastructure-proposal.md). Fresh-install chart support
is present; migration of existing releases has not yet been validated.

The shared identity and authorization gateway uses Authentik and remains experimental. The earlier
[authorization implementation proposal](authorization-implementation-design.md) is historical and superseded; use the chart's authorization guide for current behavior.

The Helm chart implements the initial shared-service topology. An application is usable only after the platform
chart and that application's consumption manifests have both been applied.

## Repository map

| Path | Responsibility |
| --- | --- |
| `agent-team/docs/home-platform/architecture.md` | Platform decisions, boundaries, and operational requirements. |
| `agent-team/docs/home-platform/runbooks/` | Raspberry Pi bootstrap, recovery, and recurring operational procedures. |
| `images/` | Reproducible source builds for platform images that are no longer safely published upstream. |
| `.github/workflows/publish-application-images.yml` | Manually dispatched ARM64 application image build, scan and release workflow; applications own their component values. |
| `kind/` | Local multi-project cluster configuration. |
| `helm/home-platform/` | Shared platform services, storage and generic network policies. |
| `helm/application/` | Reusable application provisioning, workloads, ConfigMaps and routes, configured by application-owned values. |

## Goals and boundaries

- Run several low-traffic family services on one Raspberry Pi without deploying a database and object store per app.
- Provide one platform-managed PostgreSQL instance and one platform-managed Silo object store.
- Isolate applications through databases, database users, buckets, restricted object-store accounts, Kubernetes
  namespaces, and network policy rather than by sharing schemas or storage credentials.
- Keep persistent state on locally attached SSD storage and keep application containers replaceable.
- Prefer a simple, observable single-node design over simulated high availability on one physical machine.
- Treat the Pi, USB controller, power supply, and SSD as one failure domain. Kubernetes restarts are useful, but they
  do not make a single host or drive highly available.

The platform owns the host OS, Kubernetes runtime, ingress infrastructure, shared PostgreSQL, shared Silo, persistent
storage, ingress controller, platform administrator credentials, monitoring, backup jobs, and reusable provisioning. Each application owns its infrastructure declaration, routing, schema migrations, database contents, Silo object lifecycle, application behaviour, and workloads.

## Current Raspberry Pi baseline

The following configuration was observed on 2026-07-18 and is the starting point for the platform:

| Component | Current configuration |
| --- | --- |
| Computer | Raspberry Pi 5 with 16 GB RAM |
| Operating system | Raspberry Pi OS, booting directly from USB storage |
| Primary storage | Samsung Portable SSD T5 EVO, marketed as 2 TB and reported by Linux as approximately 1.8 TiB |
| Boot partition | `/dev/sda1`, 512 MiB FAT32, mounted at `/boot/firmware` |
| Root partition | `/dev/sda2`, ext4, mounted at `/`, occupying the remaining SSD capacity |
| Initial root usage | Approximately 6.8 GiB |
| Swap | 2 GiB zram plus an additional 2 GiB swap device; no new swap partition is required |

`/dev/sda` is an observed device name, not a durable platform identifier. Configuration must use stable filesystem
paths and filesystem UUIDs when a separate filesystem is introduced.

### Hardware requirements

- Use a stable Raspberry Pi 5 power supply capable of 5 V / 5 A; the official 27 W USB-C supply is the reference.
- Use active cooling suitable for sustained container, database, and FFmpeg workloads.
- Connect the server through wired Gigabit Ethernet for normal operation.
- Connect the T5 EVO to a blue USB 3 port and verify that Linux uses UASP with `lsusb -t`.
- Keep the SSD physically supported so movement cannot interrupt its USB connection.
- A UPS with clean shutdown support is strongly recommended because PostgreSQL and Silo are write-heavy stateful
  services.

### Host requirements

- Run a 64-bit Raspberry Pi OS release and apply security updates before platform deployment.
- Configure a DHCP reservation or stable LAN address and a stable hostname.
- Use SSH keys for administration. Disable password SSH only after key-based recovery access is verified.
- Enable Raspberry Pi memory cgroups before installing K3s by adding `cgroup_memory=1 cgroup_enable=memory` to the
  existing single line in `/boot/firmware/cmdline.txt`, then rebooting.
- Enable and verify the periodic TRIM timer. Confirm discard support for the USB bridge before relying on it. The
  observed T5 EVO may require the documented udev UNMAP workaround before it reports discard support; use that
  workaround only after its temporary setting and a real `fstrim` request both succeed:

  ```bash
  lsblk --discard
  sudo systemctl enable --now fstrim.timer
  systemctl status fstrim.timer
  ```

- Monitor temperature, throttling, free disk space, SSD health where the USB bridge exposes it, and Kubernetes node
  conditions.
- Avoid unattended host reboots while backups, schema migrations, or Silo maintenance are active.

### Kubernetes distribution and ingress

- Use a pinned ARM64 K3s release in single-server mode. Protect the administrator kubeconfig as a root-equivalent
  credential.
- Fresh installs are configured to enable Kubernetes Secret encryption at first K3s startup using `secretbox`. This is a new bootstrap requirement, not a claim about the existing Pi. Existing installations require a separately planned migration and verified recovery; see [backup and restore](runbooks/backup-restore.md).
- Use the Traefik controller bundled with the pinned K3s release. The community `ingress-nginx` project was retired
  in 2026 and is not a suitable foundation for a new long-lived platform.
- Platform ingress resources select the `traefik` ingress class. Platform-owned path routing may use Traefik
  middleware when it is necessary to preserve an application's existing HTTP paths.
- The platform chart optionally manages a pinned Tailscale Operator through a K3s HelmChart resource. The operator
  runs in its own namespace with a separately managed OAuth Secret; applications own their Tailscale routes.
- Use static `local` PersistentVolumes with node affinity and `Retain` for platform state. Their paths may be
  directories on the root SSD initially and dedicated mounted filesystems later.
- Label the node with platform-owned storage labels rather than application-owned labels.
- Do not expose the Kubernetes API, kubelet, PostgreSQL, or the Silo administration console directly to the public
  internet.

## Storage model

The initial platform keeps the existing single ext4 root filesystem. PostgreSQL and Silo use separate directories rather
than separate partitions:

```text
/dev/sda2 (ext4, mounted at /)
├── /var/lib/platform/postgres
├── /var/lib/platform/minio  # retired directory; residual internal metadata may remain
└── /var/lib/platform/silo   # active Silo data
```

`/var/lib` is used because these directories contain persistent, mutable service state. They are ordinary
directories in the initial design, even though Kubernetes mounts them into containers. No additional `/etc/fstab`
entries are required.

This layout avoids a risky offline shrink of the working root filesystem and lets PostgreSQL and Silo share unused
capacity. Its trade-off is the absence of a hard filesystem boundary: Silo, PostgreSQL, container images, logs, or a
runaway process can consume space needed by the others.

### Capacity safeguards

- Keep at least 200 GB free on the host SSD for the OS, Kubernetes images, logs, PostgreSQL, temporary preview processing,
  updates, and operational recovery.
- The sum of configured Silo bucket quotas must initially remain at or below 1,600 GB. A bucket quota is a
  best-effort application safeguard, not a filesystem boundary.
- Warn when the root filesystem reaches 80% usage and treat 90% as critical.
- Monitor both bytes and inodes. Kubernetes PV capacity declarations do not impose filesystem quotas on directories
  that share one ext4 filesystem.
- Review capacity before adding an application, increasing an upload limit, or enabling Silo versioning.
- If capacity isolation becomes necessary, migrate Silo to a dedicated locally attached XFS filesystem instead of
  repartitioning a live service in place.

The platform creates the host directories before deploying workloads:

```bash
sudo install -d -m 0755 /var/lib/platform/postgres
sudo install -d -m 0755 /var/lib/platform/silo
```

Workload-specific ownership must be applied by the deployment or initialization process. Do not make either path
world-writable. Silo must have exclusive ownership of its data directory; users, backup scripts, SMB/NFS servers,
and other applications must not edit Silo's internal files. Backups and migrations use the PostgreSQL and S3 APIs.

## Kubernetes topology

The cluster uses a platform namespace plus one namespace per application:

```text
Raspberry Pi host
└── Kubernetes single-node cluster
    ├── platform namespace
    │   ├── postgres Service + one PostgreSQL workload
    │   ├── silo Service + one Silo workload
    │   ├── platform storage claims
    │   └── monitoring and backup jobs (planned)
    ├── gugum namespace
    │   ├── Gugum backend and frontend
    │   └── Gugum application Secrets
    └── <other-service> namespace
        └── that application's workloads and Secrets
```

Applications consume shared services over Kubernetes networking. They never mount the platform's PostgreSQL or Silo
host paths. Expected internal service addresses are:

```text
postgres.platform.svc.cluster.local:5432
silo.platform.svc.cluster.local:9000
```

PostgreSQL is cluster-internal only. The Silo console is cluster-internal and exposed temporarily with a port-forward for
administration. The S3 API may have a browser-reachable ingress because Gugum uses signed direct uploads and
downloads; Gugum production uses a private Tailscale Ingress and its frontend proxy, and the bucket remains private. See [private access](runbooks/tailscale-access.md).

Network policies should allow application workloads to reach only the required platform service ports and should
restrict database and administrative endpoints from the LAN.

The application chart requires workload-label selectors for each enabled shared service. Platform policies allow labeled provisioning Jobs and configured Traefik ingress pods rather than all platform pods; explicit namespace-wide client exceptions remain possible and widen access. Policies are additive, and selectors do not stop an identity with permission to create or relabel pods from impersonating an allowed workload. Verify RBAC, the complete installed policy set, CNI enforcement, service routing and required provisioning, gateway and application flows before relying on isolation. Helm rendering alone does not verify these properties.

Provisioning Jobs use the `home-platform.hehmde.dev/postgres-client` or `home-platform.hehmde.dev/silo-client` label. Silo ingress allows the configured `networkPolicy.siloIngressPodSelector` in `siloIngressNamespaces`; check that selector against the installed controller. The application and shared-service policies must be deployed as a coordinated change: make sure every application supplies selectors and its narrow policies exist before removing an old broad allowance, and account for old policies that remain additive until removed. Rehearse the rollout and recovery on an isolated cluster before applying it to an existing installation. The Silo console has no general pod ingress allowance; verify the administrative port-forward procedure in the target environment.

Application, PostgreSQL and Silo pods disable automatic service-account token mounting; provisioning Jobs retain their required tokens. Silo drops all capabilities and uses RuntimeDefault seccomp, while its ownership-fixing init container retains the capability needed to change ownership. PostgreSQL and the Gugum Java and NGINX workloads remain non-root hardening exceptions pending image-specific startup and writable-path verification. These chart settings are not evidence of live runtime enforcement.

## Shared PostgreSQL requirements

- Run exactly one PostgreSQL workload against `/var/lib/platform/postgres`.
- Give every application a separate database and a separate non-superuser role. For example, Gugum owns the
  `family_service` database through a dedicated `gugum_app` account.
- An application's account receives privileges only for its own database. Applications never receive the PostgreSQL administrator
  password; access to another application's database must be denied, including PostgreSQL default PUBLIC connection privileges.
- Keep platform administrator credentials in a platform-owned Secret. Put each application's database credentials in
  that application's namespace.
- Each application runs Flyway or an equivalent migration tool only against its own database.
- Platform upgrades must preserve compatibility with every hosted application's database driver and migration path.
- Back up databases consistently through PostgreSQL tools; copying live files from the data directory is not a valid
  logical backup.

The initial resource envelope is a 512 MiB memory request, a 2 GiB memory limit, a 250 millicore CPU request, and a
one-core CPU limit. These are starting guardrails and must be adjusted from observed working-set, buffer-cache, and
query-latency metrics.

## Shared Silo object-storage requirements

- Run exactly one Silo workload against `/var/lib/platform/silo`.
- Give every application a private bucket, a dedicated application account, and a bucket-scoped least-privilege
  policy. Gugum uses `gugum-media`; another application must not store objects in that bucket.
- Keep Silo root credentials in a platform-owned Secret and never inject them into application workloads.
- Put each application's restricted S3 access key and secret in that application's namespace.
- Keep object keys server-generated where the application requires authorization or ownership guarantees.
- Do not allow any non-Silo process to read, rename, delete, back up, or otherwise manipulate files inside the Silo
  data directory.
- The Silo image default pins an upstream OCI digest; platform helper images use GHCR `latest` with pull-on-start.
  Review builds before rollout and record image digests for rollback. See [image operations](images.md).
- Configure CORS per approved browser origin and keep all buckets private. Issue short-lived signed URLs only after
  application authorization.
- Gugum's approved local browser origins include `http://hehmde-pi.local:8080`; `:18080` is also retained for an
  alternate Kind mapping when the standard port is already occupied.

The initial resource envelope is a 1 GiB memory request, a 2 GiB memory limit, a 250 millicore CPU request, and a
one-core CPU limit. Preview processing belongs to Gugum rather than Silo and must remain bounded independently.

The platform uses the independently maintained PGSTY Silo object store. The Pi uses the `silo` Kubernetes service and a separate retained Silo PVC. The pinned upstream release and image publication process are documented in
[image operations](images.md). Review the fork's security advisories and deliberately update the pin; rebuilding
an unchanged release alone does not deliver server security fixes.

The Pi uses the canonical `helm/home-platform` chart for shared services and the canonical
`helm/application` chart for Gugum. The retired object-store bucket and its objects were deleted
through the S3 API and its PV/PVC removed; the retained host directory may still contain internal metadata and is
not mounted by Silo. Existing database records may refer to deleted media.

The ownership migration uses `home-platform` revision 18 and `gugum` revision 12. Earlier Helm revisions
can reference retired names or previous ownership; rolling back requires a reviewed recovery plan and may
require restoring compatibility names and credential keys. Helm upgrade of the old release removed transferred
resources after the adopting chart dropped their live `helm.sh/resource-policy: keep` annotations; the application
release was reapplied to restore them. Rehearse the complete sequence and verify live resources when transferring
ownership; `--take-ownership` and a keep annotation in the old manifest alone are insufficient.

## Credentials and provisioning

Shared infrastructure does not mean shared application credentials:

| Credential | Owner | Consumers |
| --- | --- | --- |
| PostgreSQL administrator | Platform | Platform provisioning and recovery only |
| Application database account | Application namespace | That application's workloads only |
| Silo root/admin | Platform | Platform provisioning and recovery only |
| Bucket-scoped Silo account | Application namespace | That application's workloads only |
| TLS private keys | Platform or ingress controller | The terminating ingress component only |

Application onboarding uses `helm/application` and the application-owned values file. It creates
release-owned provisioning Jobs in the platform namespace; Jobs use platform administrator Secrets,
so only a trusted operator may install or alter the release. Database and object storage are
independently optional. Jobs create restricted application credentials only if absent and do not
delete persistent data or generated Secrets. `--wait --wait-for-jobs` waits for the Jobs as well
as workloads; provisioning is not a post-install hook. Provisioning jobs were intentionally disabled during
the Pi ownership transfer to avoid changing existing accounts; normal deployments enable them by default.

## Backups and recovery

Partitions, Kubernetes `Retain`, and multiple directories on one SSD are not backups. The initial Silo topology is a
single-node, single-drive deployment with no drive redundancy.

- Store at least one encrypted backup on a physically separate device or remote system.
- Back up each PostgreSQL database with a consistent logical or tested physical procedure.
- Back up Silo through S3-aware tooling such as `mc mirror`; never copy its internal data files while it is running.
- Keep database backups and object backups associated with the same documented recovery point when application
  consistency matters.
- Back up encryption and recovery keys separately from encrypted backup media.
- Test restoration into an isolated namespace at least quarterly and after changing the backup format or tooling.
- Document recovery time, restored object/database counts, and integrity checks. Include Ukrainian text in database
  restore verification.

## Operations and observability

At minimum, the platform must expose or check:

- host temperature, throttling, RAM, swap, filesystem bytes/inodes, and SSD errors;
- Kubernetes node readiness and `DiskPressure`/`MemoryPressure` conditions;
- PostgreSQL availability, connections, slow queries, storage growth, and backup age;
- Silo health, bucket usage/quota, failed requests, storage growth, and backup age;
- application dependency health without exposing administrator credentials;
- certificate expiry if TLS is enabled.

Platform service upgrades require a maintenance window because every hosted application shares them. Before an
upgrade, verify a recent backup, read the database/object-store release notes, test the new version with application
health checks, and retain a documented rollback or restore path.

## Application integration

Applications own their provisioning values, workload settings, runtime contracts, and ingress routes. The reusable `helm/application` chart renders these into one release, including routes in target namespaces; its installer requires permissions in those namespaces. Gugum's declaration
and deployment order are documented in `agent-team/docs/gugum/platform-integration.md`. Its `/media` route preserves
the original host, method, body and query and strips only `/media` for signed Silo requests. Existing
platform releases need a separately tested Helm resource-ownership migration before upgrading to the new
chart; deleting old manifest entries can delete live resources even after ownership transfer.

The platform base can be upgraded independently from an application only while those contracts remain compatible.
Breaking endpoint, credential, database-version, or S3-policy changes require coordinated application updates and a
tested rollback path.

## Upstream references

- [Pinned K3s release](https://github.com/k3s-io/k3s/releases/tag/v1.36.1%2Bk3s1)
- [Retired community ingress-nginx repository](https://github.com/kubernetes/ingress-nginx)
- [PGSTY Silo releases](https://github.com/pgsty/silo/releases)
- [Official PostgreSQL container image](https://hub.docker.com/_/postgres)
