# Build and deploy a release

GitHub Actions publishes images and Helm charts to GitHub Container Registry (GHCR). An operator chooses the release and applies it to the cluster. A successful publication leaves running workloads unchanged.

## Implemented workflows

| Artifact | Trigger | Output |
| --- | --- | --- |
| [Platform tools](https://github.com/hehmde-lab/home-platform/blob/main/.github/workflows/publish-platform-images.yml) | Changes under `images/` or to the workflow, Monday 03:17 UTC, or manual dispatch. Publication runs on the default branch. | Independently built `mc` and `kubectl` images under `ghcr.io/hehmde-lab/home-platform` |
| [Platform chart](https://github.com/hehmde-lab/home-platform/blob/main/.github/workflows/publish-platform-chart.yml) and [application chart](https://github.com/hehmde-lab/home-platform/blob/main/.github/workflows/publish-application-chart.yml) | Changes under each chart on `main` or manual dispatch on `main` | Separate private OCI packages under `oci://ghcr.io/hehmde-lab/home-platform/charts/` |
| [Application components](https://github.com/hehmde-lab/home-platform/blob/main/.github/workflows/publish-application-images.yml) | An operator or [application setup](application-onboarding.md#register-the-application) dispatches the application's `publish-images.yml` on `main` | Component images and one `release.json` containing their digests |

Both image workflows currently build **linux/arm64**. Check image compatibility before targeting another architecture. The platform takes PostgreSQL, Silo and Authentik from upstream registries. See the [image inventory](https://github.com/hehmde-lab/home-platform/blob/main/docs/images.md).

## Build an application release

1. In the application repository, pin the reusable workflow to a reviewed Home Platform commit. Allow the caller to use that workflow and grant its `GITHUB_TOKEN` source read and package write permissions. Check Actions access on existing packages, including the release package.
2. Define `components` in `platform-values.yaml`. The workflow builds each component from `./<component>/Dockerfile` with context `./<component>`. Override `build.context` and `build.dockerfile` independently relative to the repository root. Both must stay inside the checkout. Set `build.enabled: false` to skip a prebuilt component.
3. Use the repository name as the Helm release name. The workflow derives `ghcr.io/hehmde-lab/<caller-repository>/<component>` from the caller. Explicit image settings must resolve to that same destination. Before dropping `imageRepositoryRoot` and `nameOverride`, update older workflow pins that require them. The name `release` is reserved.
4. Dispatch the caller on `main` for a separate build, or let `setup-application.sh --latest-release OWNER/REPOSITORY` dispatch it if the current commit needs images. The workflow checks out one exact source SHA and builds components in parallel. Application caches are scoped by repository, component and UTC week. The platform tools rebuild without layer caching.
5. Review all build jobs, the source SHA and scan results. Download `release-manifest` from the successful run. It contains the schema version, source repository and SHA, release ID and component repositories and digests. Actions retains it for 90 days. The workflow also publishes `/release.json` in `ghcr.io/hehmde-lab/<caller-repository>/release:run-<run-id>-<attempt>`.

### What a successful scan means

The application workflow checks the Linux ARM64 candidate by digest before recording it in a release. The image must specify a positive numeric UID, optionally followed by a numeric GID (for example `101` or `10001:10001`). A missing user, `root`, UID zero or a username alone blocks promotion. Existing callers must pin a workflow revision that includes this check. For prebuilt components skipped by the workflow, verify the [runtime requirements](platform-contract.md#runtime-interface) before deployment.

Both workflows push candidates before Trivy scans their digests. **HIGH and CRITICAL findings are reported and do not automatically fail the job.** Review the JSON reports, retained for 30 days. A failed scanner or missing report blocks the affected promotion. Check upstream images separately.

Each platform tool can advance independently. Application promotion starts after all required builds and scans succeed, but updates tags sequentially. A failed run can leave a mix of versions under `latest`. Deploy the complete digest set from a successful release.

## Charts and credentials

Chart workflows lint and render representative values. The [publisher](https://github.com/hehmde-lab/home-platform/blob/main/.github/scripts/publish-chart.sh) checks package privacy before and after pushing, sets chart version `0.<run-number>.<attempt>` and records the source SHA in `appVersion`. Each chart has its own version sequence.

| Client | Access needed |
| --- | --- |
| GitHub Actions | Repository token permitted to publish its own packages |
| Helm on the server or workstation | Separate GHCR login on each client with chart package read access |
| Kubernetes | Namespace-local image pull Secrets in both the app and platform namespaces when private images are used |

Use a credential helper or `helm registry login --password-stdin` with a protected token source. Never store the token in values. Kubernetes pull Secrets do not authenticate Helm.

## Roll out or recover

1. Record the installed chart version, effective non-secret settings, image digests and Helm revision. Verify a [recovery point](https://github.com/hehmde-lab/home-platform/blob/main/docs/runbooks/backup-restore.md) before changing persistent data.
2. Review the chart source SHA and changes to routes, permissions, migrations and stateful services. For a managed platform upgrade, follow the [server procedure](https://github.com/hehmde-lab/home-platform/blob/main/docs/runbooks/debian-bootstrap.md). For apps, follow the [onboarding stages](application-onboarding.md) and check the target repository for release-specific inputs.
3. Check provisioning Jobs, workload readiness and actual image IDs. Exercise authorized access, denial, a data write and a private read. Retain the manifest and images for recovery.
4. On failure, inspect the failed revision and any completed Jobs before retrying. Reapply a compatible previous chart and digest set only after checking schema compatibility, gateway guards and evidence. Helm cannot undo external database changes, object writes or identity-provider changes. Follow [gateway recovery](https://github.com/hehmde-lab/home-platform/blob/main/helm/home-platform/AUTHORIZATION.md) when registration changes.
