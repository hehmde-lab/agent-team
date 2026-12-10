# Application image publishing

Home Platform owns the **Publish application images** GitHub Actions workflow. An operator runs it
manually for an allowlisted application; it does not deploy the application. The current selector
contains `gugum`, mapped to `hehmde-lab/gugum` on `main`. The workflow must be dispatched from the
Home Platform default branch. Adding an application requires a reviewed change to both the workflow's
project options and its repository mapping, as well as source and registry access described below.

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
built-in `GITHUB_TOKEN` cannot automatically read another private repository; the current workflow
also uses an explicit token for GHCR. Never commit these credentials or put their values in chat.

1. Create a [fine-grained personal access token](https://github.com/settings/personal-access-tokens)
   with resource owner `hehmde-lab`, an appropriate expiration, access to the selected application
   repositories, and **Repository permissions → Contents → Read-only**. Save it as the Home Platform
   repository Actions secret `APPLICATION_SOURCE_TOKEN`. Add future application repositories to its
   selection when onboarding them. Organization policy may require an owner to approve the token.
2. Create a **classic personal access token** for a GitHub account authorized to create and write
   the selected application's GHCR packages. Give it `read:packages` and `write:packages` scopes;
   authorize it for organization SSO if applicable. Save it as the repository Actions secret
   `GHCR_PUSH_TOKEN`. Existing packages must grant the account access; first publication also needs
   organization package-creation permission.
3. Under the Actions **Variables** tab, create the repository variable `GHCR_USERNAME` containing
   the GitHub username of the account that owns the publishing token.

The source token and registry token can have different owners. The fine-grained source token does
not replace the classic GHCR token in this workflow. Rotate each token before expiry and update its
secret. GitHub App authentication or use of `GITHUB_TOKEN` for package publishing would require a
workflow change; neither is implemented here.

## Run and deploy

1. Open [Home Platform Actions](https://github.com/hehmde-lab/home-platform/actions), select
   **Publish application images**, choose **Run workflow** on the default branch, select the project,
   and run it. Runs for the same project are serialized.
2. Each enabled component is built for `linux/arm64` and pushed under a run-specific candidate tag.
   Trivy scans the exact image digest. HIGH and CRITICAL findings are reported but do not fail the
   run; scanner or build failures prevent release. Review the `trivy-<component>` JSON reports and
   logs before deployment. Reports are retained for 30 days. Candidate tags are not approval.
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
to deploy or roll back. The workflow has not yet been verified end to end against live credentials.
