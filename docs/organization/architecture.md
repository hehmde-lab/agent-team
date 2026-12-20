# How the lab fits together

A single Debian server runs K3s, a Kubernetes distribution. Applications share the cost of running a database, object storage and identity services. Each application controls its own data model, access rules and release schedule.

## Implemented

```mermaid
flowchart LR
  Browser -->|Private HTTPS| TS[Tailscale proxy]
  Android -->|Private HTTPS| TS
  subgraph Cluster[Single K3s cluster]
    TS --> Router[Traefik]
    Router <-->|Check session and group| Auth[Authentik outpost]
    Router <-->|Verify bearer and group| Validator[Shared JWT validator]
    Validator -->|Refresh signing keys| Identity
    Router -->|UI| Web[Application frontend]
    Router -->|API and identity| API[Application backend]
    Router -->|Signed object read| Object[Silo]
    API -->|Application role| DB[(PostgreSQL)]
    API -->|Bucket credentials| Object
    Identity[Authentik server and worker] -->|Identity database| DB
    Auth --- Identity
    DB --> Disk[Local persistent storage]
    Object --> Disk
  end
```

The diagram shows the system after gateway activation. A fresh installation starts with the gateway closed. The application shown uses both optional data services. Internal services may need neither a browser route nor storage.

### How a request reaches an application

1. Tailscale makes the HTTPS gateway reachable to permitted devices. Traefik selects a component by host and the most specific [gateway path](platform-contract.md#gateway-routes). An app can expose multiple UIs and APIs on the same origin.
2. The gateway clears client-supplied identity headers. Without Authorization, Authentik checks the browser session and the gateway enforces users-group membership. On an opted-in API, the presence of Authorization selects the shared validator. It verifies the token and app membership in one internal call, using cached public keys. Both paths deliver the same account identity to the same backend route.
3. The application decides what the user may do with the requested record. PostgreSQL stores structured data. Silo exposes an S3-compatible API for private objects.
4. For a signed read, the backend authorizes the user and returns a short-lived URL. The browser requests the object through the gateway. The proxy preserves the signed request while removing the external path prefix. Silo checks the signature.

See [security](security.md) for the checks required before accepting traffic.

One Android APK hosts reviewed modules. Home Platform owns [client registration and gateway authorization](platform-contract.md#android-access). Authentik evaluates current groups and application eligibility at issuance and renewal. A previously issued token can retain removed privileges until expiry. Production activation requires verification on the installed identity provider and target devices.

### What changes together

- **One platform release** manages shared services, local storage and common policy. A shared service restart affects every application using it.
- **One release per application** uses a reusable Helm chart and an application-owned values file. It can include workloads, access policies, provisioning and gateway registration.
- **Protected application registrations** share the portal origin and one Authentik proxy provider. Each release owns a separate path, blueprint, group check and verification record. The shared Authentik worker mounts a configurable number of slots without an application list. All outpost writers share one lock.

Separate databases, roles and buckets limit accidental access. Installation remains a privileged operation. The design assumes trusted operators and a single host failure domain. Rescheduling a container cannot recover a failed disk.

## Planned

Automated off-host backups and recurring recovery checks remain to be built. Follow the [recovery plan](https://github.com/hehmde-lab/home-platform/blob/main/docs/runbooks/backup-restore.md) before changing stateful services.

## Next steps

Use the [ownership contract](platform-contract.md) to decide where a change belongs, the [platform design](https://github.com/hehmde-lab/home-platform/blob/main/docs/architecture.md) for service and storage details, and the target repository for application behavior.
