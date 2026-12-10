# Platform image builds

The Home Platform GitHub Actions workflow builds `linux/arm64` images and
publishes them to `ghcr.io/hehmde-lab/home-platform/{silo,mc,kubectl}`. A successful run is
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
run tag is already published and must not be treated as approved. Each image is handled independently, so a failed run can leave the three
`latest` tags at different revisions; check all jobs before rollout. Run-specific tags identify a
build but are still mutable registry tags.

For private packages, grant a GitHub credential package read access and create a Kubernetes
registry Secret in the platform namespace through the approved secret-management process. Set
`platform.imagePullSecrets` on both the `home-platform` chart and each `application` release:
for example, use a non-secret values file containing `platform: { imagePullSecrets: [{ name: ghcr-pull }] }`.
Application provisioning Jobs run in the platform namespace, so their pull Secret must exist
there; application workloads in other namespaces need their own pull Secrets when their images
are private. Do not commit credentials or pass them as Helm values.

On the Pi, the existing `home-platform` and `gugum` releases reference the `ghcr-pull` Secret in
their respective namespaces. Those Secrets are separate and must both be updated when the registry
token rotates. Keep `platform.imagePullSecrets` in the platform release's non-secret values during
subsequent upgrades. For the application chart, Gugum's `platform-values-pi.yaml` references both
namespace-local Secrets, including the one used by platform-namespace provisioning Jobs. The Pi's
existing releases still require their transition charts until the ownership migration is rehearsed.

The helper image defaults use `latest` and `Always`; the Silo deployment pins an upstream image digest and uses
`IfNotPresent`. Kubernetes pulls when a Pod starts; a new registry push does not restart a running object-store Pod.
After checking the image workflow, review the
new build and release notes, verify backups and test compatibility before restarting the Silo
Deployment in a maintenance window. Provisioning Jobs use the selected image on their next run.
Helm rollback alone does not restore the prior image when both revisions refer to mutable
`latest`: record the deployed manifest digest before changing it, then set the relevant chart
image's `tag` to that full `sha256:...` digest and restart or upgrade. The charts render these
custom image digests with `@`; retain the registry artifact and test recovery. A pinned digest
may use `IfNotPresent` if desired.

Rebuilds refresh only the components that actually change in the pinned base image tags or package
repositories; they do not update the pinned Silo, `mc`, Go, or kubectl versions automatically,
and do not guarantee vulnerability fixes. Review alerts and deliberately update source or base
pins when necessary. The scanner depends on its vulnerability database and cannot guarantee the
absence of undiscovered issues. Follow the independent Silo project's advisories as well as scanner results.

## Silo object-storage server

`images/silo/Dockerfile` repackages the upstream PGSTY Silo image at
`RELEASE.2026-12-07T07-00-00Z`, pinned to its upstream OCI digest, an independently maintained MinIO fork with
continuing security releases. The Pi deployment uses this Silo release.
The Silo image uses a separate `silo` package, and the Kubernetes service is named `silo`.
The Pi deployment uses the identical pinned upstream image content directly because the GHCR package is private and
the platform namespace has no registry pull Secret. The GHCR scan reports refer to the repackaged manifest, not the
upstream manifest digest.
The first Silo scan reported HIGH CVE-2026-39414 against the inherited `github.com/minio/minio` module identity.
Silo identifies commit `fd69c89` as completing its fix, and that commit is an ancestor of the pinned release; this
likely reflects fork-version identification, not independent proof that the vulnerability is absent. Review the
actual report and [Silo's advisory](https://silo.pgsty.com/blog/security/cve-2026-39414/) for each deployment.
Review [Silo releases](https://github.com/pgsty/silo/releases) and its [security policy](https://github.com/pgsty/silo/security/policy)
before updating the pin. A new Silo release must be deliberately selected, tested and published; the scheduled build
does not update this pin automatically.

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
