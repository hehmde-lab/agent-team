# Onboard an application

The application team supplies images and one `platform-values.yaml`.
A trusted platform administrator reviews the [contract](../../platform-contract.md)
and installs the [application chart](../application-chart.md). The release can
create privileged provisioning Jobs and policies outside the app namespace.

## 1. Prepare the application

This example uses the repository, release and namespace `example-app`.
Its web UI and API listen on port 8080. Only the API needs PostgreSQL and
Silo. Reserve a unique database, role, bucket and policy. Check available
storage and confirm the gateway's single registration slot is free.

Start with the values below. Adapt the environment names, health checks,
resource requests and origin. The example leaves registration and routes
off so it can be rendered offline. Keep the application closed to untrusted
traffic throughout setup.

```yaml
nameOverride: example-app
imageRepositoryRoot: ghcr.io/hehmde-lab
registryPullSecret: { enabled: true }
componentDefaults:
  replicas: 1
  service: { port: 80, targetPort: 8080 }
  readinessProbe:
    httpGet: { path: /health, port: http }
  resources:
    requests: { cpu: 100m, memory: 128Mi }
components:
  web:
    image: { tag: latest }
  api:
    image: { tag: latest }
    envFrom:
      - configMapRef: {}
      - secretRef: { name: example-app-platform-secret }

applicationConfig:
  enabled: true
  mediaBucketKey: S3_BUCKET
  data:
    POSTGRES_HOST: postgres.platform.svc.cluster.local
    POSTGRES_PORT: "5432"
    POSTGRES_DB: example_app
    S3_ENDPOINT: http://silo.platform.svc.cluster.local:9000
    MEDIA_PREFIX: /media
    PUBLIC_ORIGIN: https://platform-gateway.example.ts.net

infrastructure:
  useNameConventions: true
  database:
    enabled: true
    name: example_app
    username: example_app_user
    clientComponents: [api]
  media:
    enabled: true
    quota: 10GB
    clientComponents: [api]

gateway:
  originConfigKey: PUBLIC_ORIGIN
  media: { prefixKey: MEDIA_PREFIX, endpointKey: S3_ENDPOINT }
  registration: { enabled: false }
  routes:
    enabled: false
    ui: { component: web }
    api: { component: api }
```

The chart derives the bucket `example-app-media` and adds its name to the
runtime ConfigMap. The API receives `POSTGRES_USERNAME`, `POSTGRES_PASSWORD`,
`SILO_ACCESS_KEY` and `SILO_SECRET_KEY` from the restricted Secret. The app
runs its own migrations. For an internal app without media, omit the media
settings, bucket key and gateway section. Database and media provisioning
can be selected independently.

## 2. Publish and review

Place each Dockerfile in its component directory (`web/` and `api/` here).
Configure the [application image workflow](../../ci-cd.md), dispatch it on
`main`, and verify the source commit, target architecture and scan reports.
Before deployment, replace both example tags with `image.digest` values from
the same `release.json`. Use the exact `sha256:…` strings for web and API.

From the app checkout, review the published private chart using a Helm login
with package read access. Set `CHART_VERSION` to the reviewed chart version.

```bash
chart=oci://ghcr.io/hehmde-lab/home-platform/charts/application
helm show chart "$chart" --version "${CHART_VERSION:?select a chart version}"
helm template example-app "$chart" --version "$CHART_VERSION" \
  -n example-app -f platform-values.yaml
```

Check images, Secret references, namespace selectors, quotas and Job
permissions. The remaining steps require a live administrator connection.
Registration and `platformBootstrap.enabled` depend on cluster lookups.

## 3. Install with routes closed

1. Verify [platform readiness](debian-bootstrap.md) and
   [stage gateway isolation](tailscale-access.md). Enable
   `identity.authentik.applicationRegistrationGuardEnabled` on the platform.
   Verify the admission policy and binding fail closed before enabling
   `identity.authentik.applicationRegistrationSlotEnabled` in a second
   upgrade. Confirm the updated worker mounts the protected slot.
2. Create the application namespace. Supply its own `ghcr-pull` and any
   application-specific Secrets through secure channels. Verify `platform/ghcr-pull`
   separately. Restrict direct workload access before startup. The chart's
   gateway NetworkPolicies only appear when routes are enabled.
3. Set `gateway.registration.enabled` to true in the same file and keep
   `gateway.routes.enabled` false. Use `gateway.automaticReconciliation`
   only if the [platform reconciler](https://github.com/hehmde-lab/home-platform/blob/main/helm/home-platform/AUTHORIZATION.md)
   is enabled and verified. For a deliberately internal deployment, skip the
   gateway steps and enforce application access separately.

```bash
kubectl config current-context
helm install example-app "$chart" --version "$CHART_VERSION" \
  -n example-app -f platform-values.yaml --wait --wait-for-jobs --timeout 15m
kubectl -n platform get jobs
kubectl -n example-app get deployments,services
```

Expect successful credentials, PostgreSQL and Silo Jobs and both Deployments
ready. Workloads can start alongside provisioning. On failure, check Job
status, events and Secret key names. Preserve existing credentials and data.

## 4. Activate and verify the shared gateway

- Confirm Authentik imported the registration. Verify the provider, binding
  to `example-app-users`, outpost assignment, membership, MFA and recovery.
  Administrators manage user assignments. Install the [shared portal](tailscale-access.md#publish-the-shared-origin)
  with publication disabled and confirm its configured HTTPS origin.
- For manual verification, set `gateway.acknowledgedBlueprintSha256` to the
  SHA-256 of the exact verified `application.yaml` bytes in
  `platform/platform-application-registration`. Automatic mode instead
  requires matching evidence from the preceding release revision.
- Only after verification set `gateway.policyConfigured` and
  `gateway.routes.enabled` to true. Upgrade the same release using the same
  chart version and values file. Keep the registration enabled.

```bash
helm upgrade example-app "$chart" --version "$CHART_VERSION" \
  -n example-app -f platform-values.yaml --wait --wait-for-jobs --timeout 15m
kubectl -n example-app get ingress,networkpolicies
```

Verify isolation and then [publish the shared origin](tailscale-access.md#publish-the-shared-origin).
Check login and logout, member access to `/example-app` and
`/example-app/api`, nonmember denial and blocked direct access. Check a real
database write and read, upload through the app, signed download through `/media`, and
denial of unsigned object reads. Record release revisions, image digests
and the [recovery procedure](backup-restore.md).
