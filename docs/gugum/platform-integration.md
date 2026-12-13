# Home platform integration

`home-platform` owns shared PostgreSQL, Silo, storage, cluster networking and the ingress controller.
Gugum declares workloads, routes, and required infrastructure in `platform-values.yaml`.
It also owns the gateway declaration in the same file. An undeployed chart change creates the registration and routes in the application release after staged setup of the shared platform's protected single-application slot. A platform-protected chart Job verifies structural import and outpost assignment before a later Helm operation activates routes; live enforcement and migration remain unverified. See Gugum's `GATEWAY.md` for the staged procedure. Never pass the full application file to the platform chart: its unrelated values can collide with platform settings.

The chart Job verifies the applied blueprint and structural Authentik policy, then reconciles the shared outpost with a scoped service-account token and a single-writer lock. All writers, including administrators, must honor that lock; it cannot prevent concurrent noncooperating changes. Human membership, MFA and real traffic still need verification. Shared platform setup and any legacy application migration are separate operations; the Job does not bootstrap a bare cluster. Actual Pi deployment has not been rehearsed end to end.

The reconciler is packaged as one chart-owned module. Its single-code-hash evidence deliberately rejects the earlier two-file evidence format; upgrading an existing installation requires staged re-verification and may interrupt routes. See the Home Platform authorization guide before changing the installed contract.

Gugum opts into shared infrastructure naming conventions and explicitly selects the client components allowed for each service. Its existing database and role names remain explicit; changing a derived persistent name requires a separately rehearsed migration. Component defaults, a shared container security context, and overridable image, ConfigMap, bucket and gateway path conventions reduce repetition. See the application chart README for the contract.
The reusable `home-platform/helm/application` chart provisions selected resources and renders the
workloads and routes as one release. An operator installs it: provisioning Jobs in the platform
namespace use administrator Secrets, while Gugum workloads receive only restricted credentials.
The declared infrastructure namespace must equal the application release namespace.

`infrastructure.database.enabled` and `infrastructure.media.enabled` are independent. Gugum
requests both: the chart creates its database/user, private bucket/policy/quota, restricted Secret,
and narrow per-service network policies. Install shared services and platform administrator Secrets
first. Provisioning Jobs run concurrently with workload startup. Use `--wait --wait-for-jobs` to
wait for both: Jobs are ordinary release resources with revision-specific names and do not depend
on post-install hooks. The application namespace must exist or be created by Helm. After authentik initialization, configure the bootstrap owner through the platform setup phase described in [Gugum Helm](helm.md); the experimental gateway must be verified before exposure.

Each enabled shared service now requires explicit nonempty `clientPodSelectors` in its application infrastructure declaration. Gugum permits its backend to reach PostgreSQL and permits its backend and frontend to reach Silo; the frontend remains necessary for the legacy media proxy. These selectors are combined with the application namespace. The platform separately permits labeled provisioning Jobs and the configured Traefik ingress pods. Kubernetes NetworkPolicies are additive, so any broad namespace exceptions or other policies can widen access; verify the complete installed policy set, pod labels and actual CNI enforcement before relying on this boundary. Pod-label selection also depends on RBAC preventing untrusted users from creating or relabeling pods.

Existing credentials are reused and never automatically regenerated. If enabling another resource
on an existing release, its required keys must already be added to the existing restricted Secret;
the provisioning Job fails explicitly when keys are missing.
No database, bucket, account, or generated Secret is deleted when the release is removed. Names,
quotas, routes, and credentials must be reviewed by the operator; changing an identifier is not a
data migration. Do not put passwords or access keys in values.

For a **new** installation, from this repository (adjust the platform checkout path as needed):

```powershell
$platformRepo = 'C:\prog\home-platform'
kubectl create namespace gugum --dry-run=client -o yaml | kubectl apply -f -
# Configure the bootstrap owner and platform administrator Secrets separately.
helm upgrade --install gugum "$platformRepo/helm/application" --namespace gugum --values platform-values.yaml --wait --wait-for-jobs --timeout 10m
```

Use a reviewed published image release manifest and supply its component digests to the application chart. Private GHCR images require pull Secrets in the application and platform namespaces; Helm client access to a private OCI chart is separate. Configure the actual MagicDNS hostname as described in the [private access runbook](../home-platform/runbooks/tailscale-access.md). The Tailscale operator supplies TLS. Keep the database name and media bucket consistent with the infrastructure declaration. The frontend serves the `/gugum` single-page app; it does not proxy API or media requests. The gateway routes `/gugum/api` to the backend and `/media` to Silo, stripping the respective prefix while preserving the signed media host, method, body and query. These gateway routes remain experimental and require live verification. No local Kind override is included; Kind requires separately supplied local routing and media origin values.

Media uploads use authenticated `PUT /gugum/api/collections/{id}/memories/{id}/assets/{uuid}/upload` requests to the backend, while signed media reads continue through `/media`. The experimental gateway routes the API directly to the backend; its selected identity provider must allow this method for authorized users while Gugum still enforces collection permissions. Before rollout, verify request streaming, body-size limits, idle and total timeouts, CSRF, denied access, and a large upload over the complete ingress path. The application's elapsed-time check runs between reads and cannot interrupt a stalled read; a verified proxy or container timeout is also required. The checked-in chart does not establish those runtime properties; avoid proxy buffering of multi-gigabyte uploads and do not assume chart rendering proves them. Earlier pending direct uploads must be sent again through the new API; their old S3 uploads cannot be completed.

The Pi currently runs the shared platform chart; Gugum is not deployed. Its platform profile expects
an independently verified Authentik gateway and does not enable direct application ingress.

**Other existing installations:** do not upgrade an old `home-platform` release using the new chart, or merge an existing separate provisioning or routes release into Gugum, without a rehearsed ownership transfer.
Its stored Helm manifest owns Gugum resources, potentially including the namespace; removing them
can delete them. A tested staged ownership-transfer procedure is still required. Preserve the
existing restricted Secret, database and bucket, verify backups, and rehearse the exact installed
release on an isolated cluster before any migration. On the Pi, resources adopted by Gugum lost the live
`helm.sh/resource-policy: keep` annotation and were removed by the old release upgrade even though its stored
manifest contained that annotation; a subsequent application upgrade restored them. `--take-ownership` and
the old manifest alone do not prevent deletion. Verify resource existence and ownership after every stage.
