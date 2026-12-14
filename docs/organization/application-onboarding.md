# Onboard an application

The application team supplies images and one `platform-values.yaml`.
A trusted platform administrator reviews the [contract](platform-contract.md)
and installs the [application chart](https://github.com/hehmde-lab/home-platform/blob/main/docs/application-chart.md). The release can
create privileged provisioning Jobs and policies outside the app namespace.

## 1. Prepare the application

Adapt the [starter instructions](../../templates/AGENTS.md) for local rules, source locations and checks. The root `platform-values.yaml` declares platform participation. No enrollment entry, separate integration guide or change to shared agents is required. A declaration does not reserve resources or authorize installation. Review the actual target, namespace, names and capacity with the operator.

This example uses the repository, release and namespace `example-app`. Substitute the target release, namespace and values throughout. Pass environment-specific non-secret overrides on each Helm invocation and keep one checked-in declaration.
Its web UI and API listen on port 8080. Only the API needs PostgreSQL and
Silo. Reserve a unique database, role, bucket and policy. Check available
storage. If using the shared gateway, confirm registration capacity and reserve an unused application slug on the shared portal origin. See [managed application setup](https://github.com/hehmde-lab/home-platform/blob/main/docs/application-chart.md#deploy-a-protected-application) for the two-stage command.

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
    MEDIA_PREFIX: /signed-media/example-app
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
Configure the [application image workflow](ci-cd.md), dispatch it on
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

These are first-install steps. For a running release, follow [routine updates](#routine-updates). Review [ownership migration](platform-contract.md#changing-or-removing-a-release) before moving any existing resources. If the application uses bootstrap, independently match the protected administrator UID to the intended owner.

1. Verify [platform readiness](https://github.com/hehmde-lab/home-platform/blob/main/docs/runbooks/debian-bootstrap.md) and
   [stage gateway isolation](https://github.com/hehmde-lab/home-platform/blob/main/docs/runbooks/tailscale-access.md). Enable
   `identity.authentik.applicationRegistrationGuardEnabled` on the platform.
   Verify the admission policy and binding fail closed before enabling
   `identity.authentik.applicationRegistrationSlotEnabled` in a second
   upgrade. Confirm the updated worker mounts the protected slot.
2. Create the application namespace. Supply its own `ghcr-pull` and any
   application-specific Secrets through secure channels. Verify `platform/ghcr-pull`
   separately. Restrict direct workload access before startup. Verify the closed-stage ingress policy and check for additive allow rules.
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

1. Verify the imported registration, shared proxy provider, app-specific policy binding, group membership, nonmember denial, MFA and recovery access. Confirm the provisioned administrator UID. For an initial manual assignment use the [shared writer lock](https://github.com/hehmde-lab/home-platform/blob/main/helm/home-platform/AUTHORIZATION.md).
2. Install the [shared portal](https://github.com/hehmde-lab/home-platform/blob/main/docs/runbooks/tailscale-access.md#publish-the-shared-origin) with publication disabled and verify the configured HTTPS origin. For a fresh gateway, complete these manual checks before enabling the platform reconciler. A generated Secret alone does not enable it.
3. Choose the appropriate verification path.
   - **Automatic.** With the platform reconciler enabled, install or upgrade with `gateway.automaticReconciliation=true`, registration enabled and routes closed. Inspect the hook, policy, outpost and protected evidence. If the initial install already completed this closed automatic release, use its evidence.
   - **Manual.** Set `gateway.acknowledgedBlueprintSha256` to the SHA-256 of the exact verified `application.yaml` bytes in the release-owned `platform-application-registration` ConfigMap or its numbered equivalent in `platform`.
4. After operator approval, set `gateway.policyConfigured` and `gateway.routes.enabled` to true. Keep the chart version, origin, registration, image digests and other inputs unchanged. Automatic activation requires evidence from the immediately preceding revision.

```bash
helm upgrade example-app "$chart" --version "$CHART_VERSION" \
  -n example-app -f platform-values.yaml --wait --wait-for-jobs --timeout 15m
kubectl -n example-app get ingress,networkpolicies
```

Verify isolation and then [publish the shared origin](https://github.com/hehmde-lab/home-platform/blob/main/docs/runbooks/tailscale-access.md#publish-the-shared-origin).
Check login and logout, member access to `/example-app` and
`/example-app/api`, nonmember denial and blocked direct access. Check a real
database write and read, upload through the app, signed download through `/media`, and
denial of unsigned object reads. Record release revisions, image digests
and the [recovery procedure](https://github.com/hehmde-lab/home-platform/blob/main/docs/runbooks/backup-restore.md).

## Routine updates

With unchanged registration and valid evidence, keep routes in their intended state. Repeating first registration closes active routes. Apply a reviewed chart version and the matching component digests from one release, with the approved non-secret environment inputs. Verify the new revision, Jobs, workload images and application checks. A changed blueprint or evidence format can require a staged transition and downtime. A failed hook can leave prior routes active. If access checks fail, withdraw exposure, preserve guards and follow [gateway recovery](https://github.com/hehmde-lab/home-platform/blob/main/helm/home-platform/AUTHORIZATION.md).
