# Gugum application values

The reusable `home-platform/helm/application` chart consumes Gugum's `platform-values.yaml` for workloads, provisioning and gateway configuration; see [platform integration](platform-integration.md). The app-owned gateway flow is an undeployed change. Its staged shared-platform setup, registration, automated structural verification and route activation are documented in Gugum's `GATEWAY.md`. Pi admission enforcement and ownership migration remain unverified.

## Publish and deploy images

Run Gugum's **Publish Gugum images** workflow on `main`. It builds ARM64 images and records exact digests in the `release-manifest` artifact. Review scan reports and the source commit before using the manifest's digests. The manifest is also retained as `ghcr.io/hehmde-lab/gugum/release:run-<run-id>-<attempt>`; retain it and its referenced images for rollback.

The earlier `scripts/deploy-pi.ps1` is absent from the current checkout and its standalone Tailscale route instructions are obsolete. Use the staged procedure in `GATEWAY.md` with a reviewed chart version, release digests and the actual HTTPS gateway origin. Private images require separately managed `ghcr-pull` Secrets in the application and platform namespaces; Helm's access to a private OCI chart is separate. Never put credentials in values files.

The platform profile requires an independently verified immutable platform administrator subject. The chart validates its format, not the selected person's identity or gateway membership. A platform-protected chart Job checks structural import and outpost assignment using a scoped token and cooperative writer lock; verify user membership and MFA separately, then test allowed and denied access, identity header handling and actual API and media flows afterward.

## Configuration

`platform-values.yaml` declares component images and behavior, runtime configuration, infrastructure and gateway inputs. Existing database and account identities stay explicit; changing a resource name is not a migration. The application installer requires platform-namespace permissions for provisioning and the protected registration slot. Consult the application chart README for defaults, overrides and namespace-local Secret references.
