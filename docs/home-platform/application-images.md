# Application image publishing

Home Platform owns the **Publish application images** GitHub Actions workflow. The published workflow
requires the administrator-managed `APPLICATION_IMAGE_ALLOWED_REPOSITORIES` JSON map to approve the
selected project and repository. A change to select `hehmde-lab/<project>` by name without the map is
prepared locally but not yet published. It would allow an authorized dispatcher to build Dockerfiles
from any organization repository readable by the source token in a package-writing workflow; scope token
and package access, protect application `main` branches, and restrict dispatch to trusted operators.
The workflow must be dispatched from the Home Platform default branch and does not deploy applications.

## Component contract

The workflow checks out the selected application's `main` once, records its commit, and builds every
component from that exact commit. The application's `platform-values.yaml` supplies `components`.
For a component named `backend`, the defaults are build context `./backend` and Dockerfile
`./backend/Dockerfile`. Override them independently with `build.context` and `build.dockerfile`,
relative to the repository root. Both paths must exist and resolve inside the checkout. Set
`build.enabled: false` to exclude a prebuilt component. Missing paths fail the run; they are not skipped.

Each enabled component's `image.repository` must be
`ghcr.io/<lowercase-owner>/<lowercase-application-repository>/<component>`, for example
`ghcr.io/hehmde-lab/gugum/backend`. Component names use lowercase letters and digits separated by
single hyphens; `release` is reserved. At least one component must be buildable. Do not put secrets
in values or build contexts.

## Credentials

Configure these in [Home Platform Actions secrets and variables](https://github.com/hehmde-lab/home-platform/settings/secrets/actions).
They belong to the repository running the workflow, not the application repository. Home Platform's
built-in `GITHUB_TOKEN` cannot automatically read another private repository. Never commit credentials
or put their values in chat.

1. Create a [fine-grained personal access token](https://github.com/settings/personal-access-tokens)
   with resource owner `hehmde-lab`, an appropriate expiration, access to the selected application
   repositories, and **Repository permissions → Contents → Read-only**. Save it as the Home Platform
   repository Actions secret `APPLICATION_SOURCE_TOKEN`. Add future application repositories to its
   selection when onboarding them. Organization policy may require an owner to approve the token.
The workflow authenticates to GHCR with its built-in `GITHUB_TOKEN` and requests `packages: write`;
no separately configured registry token or username is required. For existing packages, grant the
Home Platform repository write access under each package's **Manage Actions access** settings if it
does not already have access. New package creation also depends on organization policy; package
linkage or inherited permissions can affect subsequent writes. Verify the first publication for each
application, including its release package. See [GitHub's package access guidance](https://docs.github.com/en/packages/managing-github-packages-using-github-actions-workflows/publishing-and-installing-a-package-with-github-actions).

Rotate the source token before expiry and update its secret. GitHub App authentication for source
checkout would require a workflow change and is not implemented here.

## Run and deploy

1. Open [Home Platform Actions](https://github.com/hehmde-lab/home-platform/actions), select
   **Publish application images**, choose **Run workflow** on the default branch, select the project,
   and run it. Runs for the same project are serialized.
2. Each enabled component is built for `linux/arm64` and pushed under a run-specific candidate tag.
   Trivy scans the exact image digest. HIGH and CRITICAL findings are reported but do not fail the
   run; scanner or build failures prevent release. Review the `trivy-<component>` JSON reports and
   logs before deployment. Reports are retained for 30 days. Candidate tags are not approval.
   BuildKit caches intermediate layers separately for each project and component using GitHub Actions
   cache storage. The cache scope changes weekly in UTC so package-install layers are rebuilt at least
   on the first run in a new week; base images are pulled on every run. The first run of a week is
   cold, and cache eviction or backend availability can also prevent reuse. Application Dockerfiles
   may use the builder's native architecture for build stages only when their artifacts work on ARM64.
3. Once all builds and scans succeed, the workflow promotes each image to its run-specific release
   tag and `latest`, and publishes a complete manifest containing the application repository,
   source SHA, release ID, and all component digests. Download `release-manifest` / `release.json`
   from the run; the Actions artifact is retained for 90 days. The manifest is also stored as
   `ghcr.io/<owner>/<application-repository>/release:run-<run-id>-<attempt>`.
4. Deploy the manifest's digest set using the application's deployment procedure. For Gugum, see
   [the Pi deployment guide](../gugum/helm.md). Private images require a registry pull Secret in
   the application namespace. Keep the manifest and referenced images for rollback.

Promotion updates tags one at a time and is not atomic: a failed promotion can leave `latest` tags at
different revisions. Use a complete successfully published release manifest rather than `latest`
to deploy or roll back. Verify the resulting ARM64 image and its application-specific runtime tools
when changing build stages or native dependencies.
