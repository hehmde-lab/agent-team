# Home platform integration

`home-platform` owns shared MySQL, MinIO, storage, cluster networking and the ingress controller.
Gugum declares workloads, routes, and required infrastructure in `helm/gugum/values.yaml`.
The reusable `home-platform/helm/application` chart provisions selected resources and renders the
workloads and routes as one release. An operator installs it: provisioning Jobs in the platform
namespace use administrator Secrets, while Gugum workloads receive only restricted credentials.
The declared infrastructure namespace must equal the application release namespace.

`infrastructure.database.enabled` and `infrastructure.media.enabled` are independent. Gugum
requests both: the chart creates its database/user, private bucket/policy/quota, restricted Secret,
and narrow per-service network policies. Install shared services and platform administrator Secrets
first. Provisioning Jobs run concurrently with workload startup. Use `--wait --wait-for-jobs` to
wait for both: Jobs are ordinary release resources with revision-specific names and do not depend
on post-install hooks. The application namespace must exist or be created by Helm. Create the
application-specific `gugum-backend-secret` beforehand.

Existing credentials are reused and never automatically regenerated. If enabling another resource
on an existing release, its required keys must already be added to the existing restricted Secret;
the provisioning Job fails explicitly when keys are missing. MySQL passwords must be alphanumeric.
No database, bucket, account, or generated Secret is deleted when the release is removed. Names,
quotas, routes, and credentials must be reviewed by the operator; changing an identifier is not a
data migration. Do not put passwords or access keys in values.

For a **new** installation, from this repository (adjust the platform checkout path as needed):

```powershell
$platformRepo = 'C:\prog\home-platform'
kubectl create namespace gugum --dry-run=client -o yaml | kubectl apply -f -
# Supply gugum-backend-secret and platform administrator Secrets separately.
helm upgrade --install gugum "$platformRepo/helm/application" --namespace gugum --values helm/gugum/values.yaml --wait --wait-for-jobs --timeout 10m
```

For Kind, append `--values helm/gugum/values-kind.yaml` to the workload command. The Pi deployment
script upgrades infrastructure, workloads and routes in the same release. Its default shared chart path matches this workspace; pass `-PlatformChart` if it differs. Provide TLS Secrets in
both `gugum` and `platform` before enabling public routes. Configure LAN/public endpoints and route
settings in service-owned values. Keep the database name and media bucket in the application contract consistent with the `infrastructure` declaration in the same values file. The `/gugum` route strips that prefix and forwards to the frontend;
`/gugum/api` reaches the backend through the frontend proxy. The `/media` route runs in `platform`
to reach MinIO and strips only `/media`, preserving host, method, body and query for S3 signatures.

**Existing installations:** do not upgrade the old `home-platform` release using the new chart, or merge an existing separate provisioning or routes release into Gugum, without a rehearsed ownership transfer.
Its stored Helm manifest owns Gugum resources, potentially including the namespace; removing them
can delete them. A tested staged ownership-transfer procedure is still required. Preserve the
existing restricted Secret, database and bucket, verify backups, and rehearse the exact installed
release on an isolated cluster before any migration. `--take-ownership` alone does not prevent the
old release from deleting resources in its stored manifest.
