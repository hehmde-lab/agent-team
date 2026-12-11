# Platform image builds

The Home Platform GitHub Actions workflow builds `linux/arm64` images and
publishes them to `ghcr.io/hehmde-lab/home-platform/{mc,kubectl}`. A successful run is
required before the helper charts' default `latest` references can be pulled. Image publication and
package visibility are managed in GitHub; checking in the workflow does not publish images or
make packages public. The workflow rebuilds periodically and can be run manually, but deployment
and restart remain operator actions. Each image is first pushed under a run-specific tag, then
Trivy scans its `linux/arm64` image for OS and library vulnerabilities. The published images are
intended for the ARM64 Raspberry Pi and cannot be used directly on AMD64 hosts.
HIGH and CRITICAL findings, including issues without a known fix, are reported but do not block
promotion to `latest`. A scan or infrastructure error fails the job and prevents promotion.
Each completed scan uploads a `trivy-<image>`
Actions artifact with the ARM64 JSON report and the image digest, retained for 30 days;
the job log includes a concise findings summary. Build or scanner setup failures may prevent
report creation. Reports are not uploaded to GitHub code scanning. Review findings and assess
exposure before deploying; promotion does not mean an image is free of vulnerabilities. The candidate
run tag is already published and must not be treated as approved. Each image is handled independently, so a failed run can leave the two
`latest` tags at different revisions; check all jobs before rollout. Run-specific tags identify a
build but are still mutable registry tags.

For private packages, grant a GitHub credential package read access and create a Kubernetes
registry Secret in the platform namespace through the approved secret-management process. Set
`platform.imagePullSecrets` on both the `home-platform` chart and each `application` release:
for example, use a non-secret values file containing `platform: { imagePullSecrets: [{ name: ghcr-pull }] }`.
Application provisioning Jobs run in the platform namespace, so their pull Secret must exist
there; application workloads in other namespaces need their own pull Secrets when their images
are private. Do not commit credentials or pass them as Helm values.

After the fresh Pi reset, the platform release has no `ghcr-pull` Secret and Gugum is not yet installed. Before deploying Gugum with the default private images, create the appropriate namespace-local pull Secrets and retain the non-secret `imagePullSecrets` values. The application chart's provisioning Jobs also need access to the platform namespace's pull Secret.

The helper image defaults use `latest` and `Always`; the Silo deployment pins an upstream image digest and uses
`IfNotPresent`. Kubernetes pulls when a Pod starts; a new registry push does not restart a running object-store Pod.
Before changing the Silo image, review upstream release notes, verify backups and test compatibility before restarting the Silo Deployment in a maintenance window. Provisioning Jobs use the selected image on their next run.
Helm rollback alone does not restore the prior image when both revisions refer to mutable
`latest`: record the deployed manifest digest before changing it, then set the relevant chart
image's `tag` to that full `sha256:...` digest and restart or upgrade. The charts render these
custom image digests with `@`; retain the registry artifact and test recovery. A pinned digest
may use `IfNotPresent` if desired.

Rebuilds refresh only the components that actually change in the pinned base image tags or package
repositories; they do not update the pinned `mc`, Go, or kubectl versions automatically,
and do not guarantee vulnerability fixes. Review alerts and deliberately update source or base
pins when necessary. The scanner depends on its vulnerability database and cannot guarantee the
absence of undiscovered issues. Follow the independent Silo project's advisories as well as scanner results.

## Silo object-storage server

The Pi deployment pins the public upstream PGSTY Silo image at `RELEASE.2026-12-07T07-00-00Z` by digest. The private Silo repackaging build has been retired; its separate scheduled scan reports are no longer refreshed. Follow the independent project's security advisories and assess the upstream image before changing the pin.

The earlier repackaging scan reported HIGH CVE-2026-39414 against the inherited `github.com/minio/minio` module identity. Silo identifies commit `fd69c89` as completing its fix and that commit is an ancestor of the pinned release; this may reflect fork-version identification, not independent proof that the vulnerability is absent. Review [Silo's advisory](https://silo.pgsty.com/blog/security/cve-2026-39414/), [releases](https://github.com/pgsty/silo/releases) and [security policy](https://github.com/pgsty/silo/security/policy) when assessing updates.

## S3 provisioning client

`images/mc/Dockerfile` builds the short-lived provisioning client at `RELEASE.2025-08-13T08-35-41Z`. The client image
is used only by provisioning/administration Jobs and is not a long-running service.

## Kubernetes client helper

`images/kubectl/Dockerfile` combines the pinned Kubernetes `v1.36.8` `kubectl` binary with BusyBox `1.37.0`.
This pin matches the platform's K3s 1.36 minor version and updates the Go toolchain and libraries flagged by Trivy.\nKubernetes' upstream image is intentionally shell-less, while the platform's short-lived onboarding Jobs use POSIX
shell scripts to create application-scoped Secrets and provision database and bucket access. This helper is not
used by application workloads.

Before changing an image pin:

1. Review upstream release/security notes and repository maintenance status.
2. Build the `linux/arm64` image.
3. Run the Gugum provisioning Jobs against an isolated Silo instance.
4. Verify signed upload, stat, preview creation, download, deletion, quota, and backup/restore.
5. Record the new source tag and why it is safe to adopt.

## Helm chart publication

Separate workflows publish the `home-platform` and `application` charts as private GHCR OCI packages at `ghcr.io/hehmde-lab/home-platform/charts/home-platform` and `ghcr.io/hehmde-lab/home-platform/charts/application`. Each runs for changes in its own chart directory on `main` and may be dispatched manually. Each uses a monotonically ordered `0.<run-number>.<attempt>` chart version and records the source commit in `appVersion`; CI validates and renders the chart, then checks package visibility. Publication does not deploy or upgrade the Pi.

Private chart pulls require appropriate GHCR package-read authentication. Select a published version deliberately and verify the successful workflow and source SHA before an upgrade; publication can lag `main` if a workflow fails. The existing local-chart setup and deployment procedures remain available.
