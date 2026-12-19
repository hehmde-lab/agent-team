# Onboard an application

The application team supplies images, one `platform-values.yaml` and an optional
[platform-icon.png](platform-contract.md#application-icons) beside the values file.
Keep the files together when copying local inputs to the server.
A trusted platform administrator follows the [setup requirements](platform-contract.md#setup-entry-points)
and uses `scripts/setup-application.sh` for every application install and update.
The [application chart](https://github.com/hehmde-lab/home-platform/blob/main/docs/application-chart.md) can
create privileged provisioning Jobs and policies outside the app namespace.

## 1. Prepare the application

Adapt the [starter instructions](../../templates/AGENTS.md) for local rules, source locations and checks. The root `platform-values.yaml` declares platform participation. No enrollment entry, separate integration guide or change to shared agents is required. A declaration does not reserve resources or authorize installation. Review the actual target, namespace, names and capacity with the operator.

This example uses the repository, release and namespace `example-app`. Substitute the target release, namespace and values throughout. Supply environment-specific non-secret overrides on each setup invocation and keep one checked-in declaration.
Its web UI and API listen on port 8080. A reports UI listens on port 8081. Only the API needs PostgreSQL and
Silo. Reserve a unique database, role, bucket and policy. Check available
storage. If using the shared gateway, confirm registration capacity and reserve a unique application slug and public base path on the shared portal origin. See [managed application setup](https://github.com/hehmde-lab/home-platform/blob/main/docs/application-chart.md#deploy-a-protected-application) for the two-stage command.

Start with the values below. Adjust probes, resource limits and service requests for your workloads. The chart defaults to one replica per component, Service port 80 and container port 8080. The release name supplies the app name. Keep registration enabled for protected applications so the chart checks platform guards and closes ingress before activation. Managed setup supplies the portal origin and controls reconciliation and route activation.

```yaml
registryPullSecret: { enabled: true }

components:
  web:
    probes: web
    resources:
      requests: { cpu: 25m, memory: 32Mi }
      limits: { cpu: 100m, memory: 128Mi }
  reports:
    service: { targetPort: 8081 }
    readinessProbe:
      httpGet: { path: /reports, port: http }
    resources:
      requests: { cpu: 25m, memory: 32Mi }
      limits: { cpu: 100m, memory: 128Mi }
  api:
    config:
      uses: [database, media, gateway]
      env:
        LOG_LEVEL: info
    readinessProbe:
      httpGet: { path: /health, port: http }
    resources:
      requests: { cpu: 100m, memory: 128Mi }
      limits: { cpu: 500m, memory: 512Mi }

infrastructure:
  database: { enabled: true, username: example_app_user }
  media: { enabled: true, quota: 10GB }

gateway:
  registration: { enabled: true }
  routes:
    - { path: /, component: web, type: ui }
    - { path: /reports, component: reports, type: ui }
    - { path: /api, component: api, type: api }
```

The [gateway routes](platform-contract.md#gateway-routes) share the default base path `/example-app`. For example, `/example-app/reports/monthly` reaches the reports UI as `/reports/monthly`. To change the public prefix for all routes, set `gateway.basePath` once. Omit components that should stay off the gateway.

Only the API receives the [standard variables](platform-contract.md#runtime-interface) and access to PostgreSQL and Silo. For `example-app`, the chart derives the database `example_app` and bucket `example-app-media`. Keep `infrastructure.database.name` explicit if an existing database has a different name. The app runs its own migrations. Add `bootstrap` only when the component needs the protected administrator identity.

## 2. Publish and review

Place each Dockerfile in its component directory (`web/`, `reports/` and `api/` here).
Set a numeric non-root `USER` in each runtime image. Check the built image with
`docker image inspect --format '{{.Config.User}}' IMAGE` and test startup and
required file writes with all capabilities dropped.
Configure the [application image workflow](ci-cd.md) as
`.github/workflows/publish-images.yml` with a `workflow_dispatch` trigger.
To review images before installation, publish on `main` first and verify the
source commit, target architecture and scan reports. Setup can also start
publication during registration or deployment. It applies the component
digests from one `release.json` as soon as publication succeeds and the
release checks pass. For local overrides, copy the exact `sha256:…` strings
from that manifest.

From the app checkout, review the published private chart using a Helm login
with package read access. Set `CHART_VERSION` to the reviewed chart version.

```bash
chart=oci://ghcr.io/hehmde-lab/home-platform/charts/application
helm show chart "$chart" --version "${CHART_VERSION:?select a chart version}"
helm template example-app "$chart" --version "$CHART_VERSION" \
  -n example-app -f platform-values.yaml \
  --set gateway.registration.enabled=false \
  --set-string gateway.origin=https://portal.example.ts.net
```

Check images, Secret references, namespace selectors, quotas and Job
permissions. The remaining steps require a live administrator connection.
Use these two overrides only for offline rendering. Registration and the `bootstrap` group require cluster lookups. For apps using bootstrap, `lab verify` checks the expected offline denial and excludes that group from the workload render.

## 3. Install with routes closed

The default [deploy mode](https://github.com/hehmde-lab/home-platform/blob/main/docs/application-chart.md#deploy-in-one-invocation) runs registration and activation in one invocation. The first-install example below uses the same script in two stages for an operator review before activation. For a running release, follow [routine updates](#routine-updates). Review [ownership migration](platform-contract.md#changing-or-removing-a-release) before moving any existing resources. If the application uses bootstrap, independently match the protected administrator UID to the intended owner.

### Copy setup files to the server

From a trusted, up-to-date Home Platform checkout on your workstation, copy
only the **complete `scripts/` directory** to the server. Both setup scripts
load helpers from that directory and fetch their private Helm charts from
GHCR. No chart files or Git checkout are needed on the server.

Replace `operator@server` with the administrator's SSH destination. Use a
fresh directory for each revision to avoid mixing old and new files.

```bash
ssh operator@server 'mkdir -m 700 home-platform-setup'
scp -r scripts operator@server:home-platform-setup/
ssh operator@server
```

Run setup **on the server**, from the copied directory.

```bash
cd ~/home-platform-setup/scripts
```

For a fresh server, follow the [Debian prerequisites](https://github.com/hehmde-lab/home-platform/blob/main/docs/runbooks/debian-bootstrap.md)
and run `sudo bash ./setup-home-platform.sh` once with no stage flags.
It runs host initialization, installs tools including the GitHub CLI (`gh`),
isolates Traefik and publishes the gateway to the tailnet. A ready platform
needs only application setup when adding another app.

Application setup reuses the server account's Helm login to GHCR. With
`sudo`, this is the login used by platform setup. If the chart cannot be
downloaded, interactive setup prompts for a GitHub username and a classic
token with `read:packages` and access to the private application chart.
Keep chart access separate from application image pull credentials.

### Register the application

1. Verify the [managed gateway](https://github.com/hehmde-lab/home-platform/blob/main/docs/runbooks/tailscale-access.md#managed-setup), portal origin, [platform reconciler](https://github.com/hehmde-lab/home-platform/blob/main/helm/home-platform/AUTHORIZATION.md) and kubeconfig context. Confirm the admission policy and binding fail closed and the worker mounts the protected registration slot.
2. Supply any application-specific Secrets through secure channels. With `registryPullSecret.enabled`, setup reuses the app's `ghcr-pull` or prompts for separate read credentials. Verify `platform/ghcr-pull` separately. Restrict direct workload access before startup. Verify the closed-stage ingress policy and check for additive allow rules.
3. From the server's `~/home-platform-setup/scripts` directory, run [application setup](https://github.com/hehmde-lab/home-platform/blob/main/docs/application-chart.md#deploy-a-protected-application) in `register` mode. This enables automatic reconciliation with routes closed.

Set `CHART_VERSION` **on the server** to the version you reviewed in step 2.
Omitting `--chart-version` selects the latest published application chart
for registration or deployment. The chart version and application images
are selected independently.

By default, `--latest-release` selects the current commit on `main`. Setup
reuses a successful publication for that commit or waits for one already
underway. If neither is available, it starts `publish-images.yml` on `main`
and waits for success. A failed publication stops setup before installation.
Replace `owner/example-app` with the application
repository. Setup uses the GitHub CLI (`gh`) to read the workflow artifact.
By default it reads `platform-values.yaml` at the same commit. The Helm login
covers only the chart.

Setup checks workflow access as the current account (root with `sudo`)
before pulling the chart. If the lookup fails,
check the repository name and connectivity. At the hidden prompt, enter a
fine-grained GitHub personal access token limited to the application repository
with **Contents** set to **Read-only**. Set **Actions** to **Read-only**
to reuse or watch a publication, or **Read and write** to let setup start
one. After the lookup succeeds, choose whether to [save the token for this
repository](https://github.com/hehmde-lab/home-platform/blob/main/docs/application-chart.md#choose-release-inputs)
on the setup host. Press Enter to use it for this run only.

For unattended runs, prepare access for the setup account or supply `GH_TOKEN`
through a secret manager. If `GH_TOKEN` or `GITHUB_TOKEN` is already set and
access fails, setup stops without prompting. If the account cannot start
a run, publish the images separately on `main` and retry.

```bash
sudo bash ./setup-application.sh register --app example-app \
  --chart-version "${CHART_VERSION:?set the reviewed chart version}" \
  --latest-release owner/example-app
```

For a **configuration-only update**, reuse the reviewed images. Check that the
new settings work with those images and that the component names still match.
Choose the values source when registering or deploying.

- To use a branch or tag in the same repository, add `--values-ref main` or `--values-ref v1.2.3` to `--latest-release owner/example-app`. Setup resolves the name once per run and reports the commit used for `platform-values.yaml`. To reuse that exact configuration later, pass the full commit ID to `--values-ref`.
- To use a reviewed file on the server, add `--values FILE` to `--latest-release owner/example-app`. Both options keep the image digests from the selected publication.
- To pin an exact release independently of the latest successful run, copy the reviewed values and digest overrides to the server. Use `--values FILE --overrides FILE` without `--latest-release`. This also works with older setup scripts and requires no repository token.

Expect successful credentials, PostgreSQL and Silo Jobs and all three Deployments
ready. Workloads can start alongside provisioning. On failure, check Job
status, events and Secret key names. Preserve existing credentials and data.

## 4. Activate and verify the shared gateway

1. Verify the imported registration, shared proxy provider, app-specific policy binding, group membership, nonmember denial, MFA and recovery access. Confirm the provisioned administrator UID. For an initial manual assignment use the [shared writer lock](https://github.com/hehmde-lab/home-platform/blob/main/helm/home-platform/AUTHORIZATION.md).
2. Inspect the hook, policy, outpost and protected evidence for the closed revision. The setup script requires automatic verification.
3. After operator approval, activate from the same server directory. Setup pulls the registered chart version from GHCR and checks its source commit against the installed release. Activation reuses the registered inputs and requires evidence from the immediately preceding revision.

```bash
sudo bash ./setup-application.sh activate --app example-app
```

If a closed registration used the former local chart, repeat registration
with a published chart and the reviewed inputs before activating. The local
chart lacks the published source commit needed to verify activation.

Inspect application ingress and network policies. Verify isolation and, if publication was deferred, [publish the shared origin](https://github.com/hehmde-lab/home-platform/blob/main/docs/runbooks/tailscale-access.md#publish-the-shared-origin).
Check login and logout, member access to `/example-app`, `/example-app/reports`
and `/example-app/api`, nonmember denial and blocked direct access. Check a real
database write and read, upload through the app, signed download through `/signed-media/example-app`, and
denial of unsigned object reads. Record release revisions, image digests
and the [recovery procedure](https://github.com/hehmde-lab/home-platform/blob/main/docs/runbooks/backup-restore.md).

## Routine updates

Use `setup-application.sh` in its default [deploy mode](https://github.com/hehmde-lab/home-platform/blob/main/docs/application-chart.md#deploy-in-one-invocation) with the reviewed release inputs. It preserves active routes when registration and evidence are unchanged.

For the first switch to the route list, follow the [gateway upgrade order](https://github.com/hehmde-lab/home-platform/blob/main/helm/home-platform/AUTHORIZATION.md#upgrading-the-gateway-reconciler). If the image publication predates the route list, [select the updated values separately](#register-the-application).

When changing the public address, keep the slug and release unchanged. Schedule downtime and register the updated inputs with `--allow-route-downtime`. Check the new launch URL, group binding and outpost before activation. Verify the old address no longer serves the application and update bookmarks and clients. Coordinate gateway changes one application at a time.

With unchanged registration and valid evidence, keep routes in their intended state. Repeating first registration closes active routes. Apply a reviewed chart version and the matching component digests from one release, with the approved non-secret environment inputs. Verify the new revision, Jobs, workload images and application checks. A changed blueprint or evidence format can require a staged transition and downtime. A failed hook can leave prior routes active. If access checks fail, withdraw exposure, preserve guards and follow [gateway recovery](https://github.com/hehmde-lab/home-platform/blob/main/helm/home-platform/AUTHORIZATION.md).
