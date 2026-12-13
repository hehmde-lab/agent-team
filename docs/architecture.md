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
The shared gateway routes the API to the backend and signed media to Silo; the Gugum frontend serves only the single-page app. Signed media URLs use the incoming host only when it matches a configured public origin. The Pi gateway has been tested with temporary synthetic targets, but Gugum itself is not yet deployed or verified end to end.

Gugum supplies values to the reusable application chart, which renders workloads, routes, and
optional infrastructure provisioning. Configuration stays in the owning application repository;
shared infrastructure, chart implementation, and manually dispatched application-image publishing workflow stay in `home-platform`. Application-owned component values select the build inputs and image destinations; published release manifests record the component digests for deployment. Existing releases require
a rehearsed Helm ownership migration; rendering alone does not verify cluster behavior. The Pi currently runs the shared platform chart; Gugum has not yet been deployed on this fresh installation.

Gugum's single `platform-values.yaml` also holds its gateway declaration. An undeployed chart change moves application registration and routes into the application release, using a single protected platform registration slot; the live platform still uses the earlier platform-owned configuration. A chart-managed Job uses a scoped Authentik account to verify registration and add its provider under a cooperative single-writer lock; a later Helm operation activates routes using protected evidence. An isolated AMD64 rehearsal exercised the Job and chart stages with test gateway resources; real ingress, ownership migration and Pi ARM64 remain unverified. Image publication is dispatched from the application repository through a pinned Home Platform reusable workflow, using the caller's source and package permissions.

## Authorization gateway

The Pi runs Authentik with a separate role and database on shared PostgreSQL and a Tailscale HTTPS gateway at `hehmde.tailb26227.ts.net`. Traefik uses a ClusterIP service and accepts ingress only from the labeled Tailscale proxy under the managed network policy. The owner chose to permit tailnet members to reach the gateway; Authentik enforces the application group policy separately. There is no Funnel.

On 2026-12-13, a temporary synthetic target confirmed allowed-user login with MFA and identity headers, denial of a signed-in nonmember, rejection of anonymous forged headers, and removal of authenticated forged headers. Tests also verified that an unrelated Pod and the Pi LAN ports could not reach Traefik, while the labeled proxy could. The synthetic target was removed afterward. This does not verify real Gugum uploads, downloads, API behavior, all RBAC principals, or recovery. The Pi was reconciled to published Home Platform chart 0.10.1 as Helm revision 15; the published OCI digest is sha256:1895fcc8e5f39e2bd0facffd39ea1fe01c9116d20f8858a809a41898ac3c512c. See `home-platform/helm/home-platform/AUTHORIZATION.md` for limits and recovery.

## Details

- [Gugum project instructions](gugum/instructions.md)
- [Home Platform project instructions](home-platform/instructions.md)
- [Gugum architecture and product handoff](gugum/architecture.md)
- [Gugum and platform integration](gugum/platform-integration.md)
- [Home Platform architecture](home-platform/architecture.md)
- [Gugum product, backlog, and deployment](gugum/)
- [Platform deployment and operations](home-platform/)
