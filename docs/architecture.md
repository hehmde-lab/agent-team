# Hehmde Lab architecture

The lab runs family services on a shared, self-hosted Kubernetes platform. `home-platform`
owns K3s, storage, shared PostgreSQL and S3-compatible object storage, the ingress controller, and reusable Helm charts.
Authentik and each application use separate logical databases and restricted roles on the same server.
Each application owns its workloads, resource declarations, routes, schema migrations, and
restricted credentials. The coordinator maintains this overview and the cross-project contract.

Gugum stores metadata in its own PostgreSQL database and media in a private object-storage bucket. Its backend
authorizes requests and issues short-lived signed media URLs. Applications do not receive platform
administrator credentials or access platform data directories. `/gugum` serves the UI, `/gugum/api`
serves its API, and `/media` forwards signed requests to the object store, preserving the host, method, body,
and query while stripping only `/media`. The object store is exposed internally by the `silo` service.
The checked-in Pi configuration uses local Traefik ingress; the deployment script can add a standalone Tailscale Ingress without removing local access. The Gugum frontend proxy routes both paths, and signed media URLs use the incoming host only when it matches a configured public origin.

Gugum supplies values to the reusable application chart, which renders workloads, routes, and
optional infrastructure provisioning. Configuration stays in the owning application repository;
shared infrastructure, chart implementation, and manually dispatched application-image publishing workflow stay in `home-platform`. Application-owned component values select the build inputs and image destinations; published release manifests record the component digests for deployment. Existing releases require
a rehearsed Helm ownership migration; rendering alone does not verify cluster behavior. The Pi now uses both
canonical charts after a staged ownership transfer and recovery of resources removed during that transfer.

## Authorization implementation in progress

The Home Platform setup Helm deployment initializes authentik for an HTTPS origin derived from the chosen gateway name and Tailscale DNS suffix while leaving the optional gateway disabled; direct chart consumers explicitly select the identity values. The fresh-install authorization work adds a gateway and a Gugum platform identity profile. The selected authentik path is being implemented with Traefik ForwardAuth and a separate database and role on the shared PostgreSQL server; the earlier Authelia design is superseded for this deployment. Tailscale HTTPS mode uses one `ts.net` hostname and terminates TLS before Traefik; all clients, including on the LAN, require tailnet access. Direct access to Traefik's HTTP entrypoint must be blocked. The gateway is experimental and has not been validated on a cluster; do not treat proxy identity as a security boundary until the required admission, RBAC, routing and network controls have been verified. The previous deployment description above reflects the existing installation, not a completed rollout. See `home-platform/helm/home-platform/AUTHORIZATION.md` for the implementation's current requirements and gaps.

## Details

- [Gugum project instructions](gugum/instructions.md)
- [Home Platform project instructions](home-platform/instructions.md)
- [Gugum architecture and product handoff](gugum/architecture.md)
- [Gugum and platform integration](gugum/platform-integration.md)
- [Home Platform architecture](home-platform/architecture.md)
- [Gugum product, backlog, and deployment](gugum/)
- [Platform deployment and operations](home-platform/)
