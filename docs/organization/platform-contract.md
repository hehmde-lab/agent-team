# Platform and application contract

A project declares its needs in one non-secret `platform-values.yaml`. A trusted operator reviews that file and installs the **application** chart. The **home-platform** chart supplies shared infrastructure. Never pass an application's entire values file to the platform chart. Some keys have different meanings in the two charts.

## Discover the contract

For a Hehmde Lab application, use the repository-root `platform-values.yaml` as the declaration. Inspect the actual components, requested infrastructure, gateway flags and chart defaults. A file alone proves neither live deployment nor access. Apply this contract to onboarding, provider changes and affected consumers even when the declaration is being created or removed.

This document defines shared responsibilities. Keep implementation and recovery procedures with the provider. The application owns its values, behavior and tests. Record exceptional constraints in its README only when needed. A standard application needs no separate integration document or registration in a list of projects.

## Setup entry points

Home Platform owns both setup scripts. Run the commands below on the server from the directory containing the complete, trusted `scripts/` tree.

- **Full platform setup** runs through `sudo bash scripts/setup-home-platform.sh`. The default invocation must install and configure every required platform component in one run, without opt-outs, feature flags, separate installers or follow-up setup commands. The script runs host initialization and the gateway stages itself. See [Debian setup](https://github.com/hehmde-lab/home-platform/blob/main/docs/runbooks/debian-bootstrap.md).
- **All application setup** goes through `scripts/setup-application.sh`, including provisioning, registration, activation and updates. Use its default `deploy` mode for routine deployments. Use its `register` and `activate` modes when a rollout needs separate approval. See [application onboarding](application-onboarding.md).

When a feature adds or changes setup work, update each affected script and its tests as part of the implementation. Scripts may call helpers and charts internally. Verify a fresh installation and a repeat run or upgrade through each entry point. A manual workaround in a runbook leaves the feature incomplete.

Required credentials, safety checks and recovery procedures still apply. Reserve staged platform commands for maintenance, controlled rollouts and recovery.

## Who owns a change?

| Decision | Platform team and operator | Application team |
| --- | --- | --- |
| Host and storage | Prepare Debian, K3s, networking, storage, quotas and capacity | Request resources and monitor application growth |
| Releases | Maintain shared charts and publishing workflows. Approve privileged changes | Build components, define probes, services and resource limits, choose compatible image digests |
| PostgreSQL | Run the server, protect the administrator account and provision separate databases and roles | Specify the role, confirm the database name, run schema migrations and own the records |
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
  Ops->>Helm: Run setup-application.sh with reviewed inputs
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
    Ops->>Helm: Activate through setup-application.sh
  end
```

1. **Reserve names.** Check release and namespace, shared resource names, database role, bucket, hostname, routes and capacity. Names in `platform` must be unique across releases.
2. **Choose services.** Enable each required service in `infrastructure`. List its consumers through each component's `config.uses`. These selections drive both the environment and the service's ingress policy. Check that no other policy admits unintended clients.
3. **Supply configuration.** Use the standard variables below. Keep extra non-secret settings with their component in `config.env` and reference application-specific credentials by Secret name and key. The application chart's `platform.namespace` is a string. The platform chart uses `platform.namespace.name`.
4. **Wait for both sides.** Provisioning Jobs are ordinary revision-specific resources. Pods may start before provisioning finishes. The application script passes `--wait --wait-for-jobs` to Helm. Inspect Jobs in `platform` as well as the application rollout. A missing Secret can block Pods while a Job fails.
5. **Verify private access.** For first deployment through the shared gateway, the script registers with routes closed. The Helm hook checks the imported policy and outpost assignment. Activation checks protected evidence in a later revision. Default `deploy` mode runs both stages in sequence. See [security](security.md).

## Application icons

Keep a square `platform-icon.png` beside `platform-values.yaml` in each application repository. Use a recognizable mark that works at 32 pixels. A 96 × 96 PNG is a good starting point. Use non-sensitive artwork, since users of the shared gateway can load the icon before opening the application.

The application chart defaults `gateway.icon` to `./platform-icon.png`. Commit the PNG and omit the setting. For local setup, copy the file beside the primary values file. With GitHub release values, setup reads both files from the same commit. Apps without a default file can still deploy.

To require an icon in another location, set `gateway.icon: ./assets/mark.png`. Explicit paths must exist, stay inside the values directory and avoid symbolic links. Use a PNG up to 256 × 256 pixels and 32 KiB. Setup packages the image for Helm. Direct Helm callers and older releases can still supply `gateway.iconPng` instead. See [chart inputs](https://github.com/hehmde-lab/home-platform/blob/main/helm/application/README.md#shared-application-icon).

The chart serves the icon at `/<base>/.well-known/app-icon.png` for Authentik and Atlas. Set `gateway.icon: ""` to clear a registered icon. Repeat registration with routes closed before activating a changed icon. Activation reuses the registered bytes.

## Gateway routes

Keep the application slug stable. It identifies the Authentik application, its groups and the signed media path. The public base path defaults to `/<slug>`. To choose another address, set `gateway.basePath` once for the whole application. Use one unique segment starting with `/`, with up to 48 lowercase letters or digits separated by single hyphens. Reserve platform paths for the platform.

List the exposed components under `gateway.routes`. For example, an API can serve `/api` internally while clients use `/reports`.

```yaml
gateway:
  registration: { enabled: true }
  basePath: /reports
  routes:
    - { component: api, type: api, targetPath: /api }
```

| Field | Meaning |
| --- | --- |
| `path` | Unique prefix relative to the base path. Defaults to `/` for a single route. Specify every path when declaring multiple routes. |
| `targetPath` | Prefix sent to the component. Defaults to `path`. The remaining path follows this prefix. |
| `component` | A key in `components`. The chart uses that component's Service and ports. |
| `type` | `ui` allows interactive sign-in. `api` returns HTTP 401 for unauthenticated calls. Both enforce membership in `<app>-users`. |

Use `/` or slash-separated segments of letters, digits, `-` or `_` for route and target paths. Omit trailing slashes except for `/`. The most specific matching prefix wins. In the example, `/reports/monthly` reaches the API as `/api/monthly`. A root route receives requests that match no more specific path. Check frontend asset URLs, links and redirects when changing a public base path.

Authentik opens the root route if present, otherwise the first UI, otherwise the first API. API launches start an outpost session before returning to the chosen path. All paths share the application's group. Enforce finer permissions inside the component.

Replace the previous `gateway.routes` map with the list. Leave `gateway.routesEnabled` to the setup script. Upgrade the platform reconciler before registering the new chart. Repeat registration with routes closed to refresh verification evidence even when the launch URL stays the same. See the [onboarding example](application-onboarding.md#1-prepare-the-application) and [upgrade order](https://github.com/hehmde-lab/home-platform/blob/main/helm/home-platform/AUTHORIZATION.md#upgrading-the-gateway-reconciler).

### Android access

Mobile access is opt-in per application. With `gateway.mobile.enabled: true`, the application chart selects the sole API route, public client `<slug>-mobile` and callback `lab.hehmde.mobile:/oauth2redirect/<slug>`. Specify `component` to select one API among multiple components and override `redirectUri` for the debug package. Keep production mobile routes closed until verified on an isolated host. Upgrade Home Platform and both charts first, then register with routes closed through the application script. Follow the [provider's Android access procedure](https://github.com/hehmde-lab/home-platform/blob/main/docs/application-chart.md#android-access) for testing, activation and revocation.

The host uses the system browser, authorization code, PKCE S256, state, nonce and `openid offline_access <slug>.mobile`. Access tokens last five minutes. Refresh tokens last 180 days and rotate on every renewal. The host renews on demand, including during background work. UserInfo confirms the account and supplies the catalog. The catalog alone grants no access.

Both clients use the registered API path and its existing rewrite. For example, configure `path: /api` and `targetPath: /api` to serve `/<base>/api/` at `/api/`. Keep the Android registry in sync with the public base. Reserve the retired mobile prefix even under catch-all routes.

| Incoming credentials | Gateway action |
| --- | --- |
| No Authorization header | Use the existing browser session and membership checks. Preserve SSO, browser cookies, Origin and CSRF checks. |
| One bearer on an opted-in API | Call the shared validator once without the body. Use the registered issuer and audience. Strip raw credentials and forward only verified identity and `X-Platform-Mobile: <slug>-mobile`. |
| Authorization with Cookie or Origin, empty, repeated or malformed credentials | Deny before either path can authenticate. Disabled or unavailable bearer support must never fall back to a browser session. |

The validator verifies RS256 access tokens and requires the same stable `platform_uid` as the browser, an active account, the registered application in the signed catalog and exact `<slug>-users` membership. Admin membership alone is insufficient. Warm verification makes no Authentik calls. Public keys expire from the cache after one hour. Refresh recomputes eligibility for the grant owner. Revoking a grant or removing a privilege can leave an issued token valid for up to five minutes. Close bearer access first for emergency revocation.

Only the protected gateway can supply identity. Match exactly one marker against `PLATFORM_MOBILE_CLIENT_ID` and allow only approved operations. The marker identifies the client grant and cannot prove which device sent a request. Enforce account, resource and upload permissions independently. Require the marker on every mobile-only operation, including reads. Keep browser security and signed media paths intact.

### Android module ownership

The [mobile repository](https://github.com/hehmde-lab/hehmde-lab-mobile) owns the host, SDK, credentials, bridge and APK distribution. Release maintainers supply the reviewed module registry as an external build input. Each app owns its frontend, module manifest, local build configuration, native libraries, web request policy, backend and private package publication. Keep a separate browser bundle without device actions. Use isolated web origins and a main-frame bridge. The host selects the app and account for every call. JavaScript must never receive credentials or choose arbitrary network destinations.

Approve first-party native libraries individually because all modules in the APK share a sandbox. Review source revision, checksums, dependencies, permissions, exported components, initialization and job identifiers. A module cannot grant its own capabilities. Keep test fixtures separate from production credentials. See the [release procedure](https://github.com/hehmde-lab/hehmde-lab-mobile/blob/main/docs/releases.md) for signing, delivery and recovery.

## Runtime interface

Components without a `cronJob` block run as a Deployment with a Service.
To schedule a component, declare `components.<name>.cronJob` with a five-field
schedule and explicit time zone. The block alone selects the workload type.
The [application chart](https://github.com/hehmde-lab/home-platform/blob/main/docs/application-chart.md)
renders a CronJob without a Service. Keep it out of gateway routes. Use the same
component image publication, resource settings and platform variable groups.
Keep jobs idempotent because scheduling can skip or duplicate a run.

Atlas lists scheduled components within its discovery scope. To let the
platform administrator start a one-off copy of the deployed Job template,
set `components.<name>.cronJob.allowManualRun: true`. The default is false.
Atlas submits the Job through its protected administrator route when
[manual runs](https://github.com/hehmde-lab/home-platform/blob/main/docs/platform-chart.md#manual-runs)
are enabled. The application grants access through protected registration.
When the approved set changes, register with routes closed and activate again.
Preserve application permissions and serialize work that cannot overlap.
The CronJob's concurrency policy covers scheduled starts only.

Every application component image must declare a numeric non-root user in its final stage, for example `USER 10001:10001`. The application chart defaults to `runAsNonRoot: true` and leaves the UID to the image. Omit `securityContext` when the shared defaults suffice. Before upgrading a release that ran as root, verify its new image can start, serve requests and write temporary files under its own UID.

Under each component, declare the services it uses and any extra non-secret settings. Omit `config` when neither is needed. The chart derives service addresses from the platform namespace, service names and ports. Use the same variable names in every app, without an application prefix.

Use `gateway.routes` to direct incoming requests to a component. Include `gateway` in `config.uses` only if that component reads the gateway settings at runtime. A static frontend can have a protected route without any injected variables.

```yaml
config:
  uses: [database, media, gateway]
  env:
    LOG_LEVEL: info
```

| `config.uses` | Variables supplied to this component | Source |
| --- | --- | --- |
| `database` | `POSTGRES_URL`, `POSTGRES_USERNAME`, `POSTGRES_PASSWORD` | `postgresql://postgres.platform.svc.cluster.local:5432/<database>` by default. Username and password come from the restricted Secret. JDBC clients prepend `jdbc:` to the URI. |
| `media` | `SILO_ENDPOINT`, `SILO_BUCKET`, `SILO_ACCESS_KEY`, `SILO_SECRET_KEY` | The S3 endpoint defaults to `http://silo.platform.svc.cluster.local:9000` and the bucket to `<app>-media`. The two keys come from the restricted Secret. |
| `gateway` | `PUBLIC_ORIGIN`, `LOGOUT_URL` | The portal HTTPS origin and that origin plus `/outpost.goauthentik.io/sign_out`. |
| `media` and `gateway` on the same component | `MEDIA_PUBLIC_ENDPOINTS`, `MEDIA_PUBLIC_PATH_PREFIX` | This combination enables signed reads through the separate `/signed-media/<app>` route. The gateway strips this prefix before forwarding to Silo. |
| `bootstrap` | `BOOTSTRAP_OWNER_SUBJECT` | The verified `administratorSubject` key of the immutable `platform-bootstrap` ConfigMap. Requires a connected administrator installation. |

With naming conventions enabled, the database defaults to the app name (`nameOverride` or the Helm release name) with hyphens replaced by underscores. For example, `example-app` uses `example_app`. Set `infrastructure.database.name` to override it. Provisioning and `POSTGRES_URL` use the same name. The database username remains required.

Only request the groups a component needs. For example, serving static files requires no Silo keys. Keep these names out of `config.env`. Each credential is a reference to the same-named key in `<app>-platform-secret`. Never import this entire Secret into a component.

Apps connect through Services and never mount platform data directories. An existing restricted Secret must match the declared username and include every required key. Provisioning stops on missing keys. Enabling another service later requires preparing its keys first.

When migrating, use a matching chart and application image. Remove the old environment mappings, ConfigMap imports and per-service client lists as you move their consumers to `config.uses`. Check the rendered Secret references, selected Pods and endpoints before rollout. Keep explicit resource names wherever they differ from the chart defaults.

## Changing or removing a release

- Reuse the same persistent identifiers. Changing a name targets a different resource. Migrate data explicitly and coordinate endpoint, identity and schema changes with every affected consumer.
- Removing a declaration or uninstalling Helm does not clean up the database, role, bucket, object account or Job-created Secret. Deleting the namespace **does** remove its Secrets. Preserve recovery material and separately review access revocation and data removal.
- Before moving resources between releases, verify backups and rehearse the exact transition on an isolated cluster. Inspect both stored manifests and live ownership. Preserve live `helm.sh/resource-policy: keep` protection until the old release drops the resources. Check existence and ownership after each step. `--take-ownership` alone cannot prevent deletion.
- Keep admission guards active throughout a gateway migration. A changed blueprint or evidence format can require route downtime and a new registration stage.

[Application chart options](https://github.com/hehmde-lab/home-platform/blob/main/docs/application-chart.md) · [Onboarding walkthrough](application-onboarding.md) · [Recovery plan](https://github.com/hehmde-lab/home-platform/blob/main/docs/runbooks/backup-restore.md)
