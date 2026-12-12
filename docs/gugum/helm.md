# Gugum application values

The generic `home-platform/helm/application` chart installs Gugum workloads, infrastructure, runtime contract and routes using these values; see [platform integration](platform-integration.md).
The Pi releases now use the canonical charts. Other existing releases require a tested ownership migration.

## Deploy a versioned release to the Raspberry Pi

Run the Home Platform **Publish application images** workflow manually and select `gugum`. It builds the frontend and backend for Linux ARM64 and records their exact
image digests in a release manifest. Wait for the workflow to succeed and review its scan reports before
deploying. Download the `release-manifest` Actions artifact (`release.json`) from the chosen Home Platform run, then run:

```powershell
.\scripts\deploy-pi.ps1 -ReleaseManifest C:\path\to\release.json
```

The manifest is also stored durably in `ghcr.io/hehmde-lab/gugum/release:run-<run-id>-<attempt>`.
To recover its `release.json` after the Actions artifact expires, authenticate to GHCR if needed, pull
that image with `docker pull --platform linux/arm64 <release-image>`, create a container with `docker create
<release-image> /unused`, copy `/release.json` out with `docker cp`, and remove the temporary container with
`docker rm`. Retain the registry release artifact and its referenced component digests for rollback.

The script requires Helm, kubectl and a kubeconfig for the target cluster. By default it resolves the latest published private application OCI chart; authenticate the operator machine's Helm client to GHCR with package-read access first. Pass `-PlatformChart` to use a local chart or `-Kubeconfig` if the default differs. Chart authentication is separate from Kubernetes image pull Secrets.
It validates the manifest, upgrades the release using its exact backend and frontend digests, and waits
for both rollouts. The Pi must be able to pull the images from GHCR. If packages are private, create a
registry pull Secret in the `gugum` namespace. `platform-values.yaml` references that Secret and a separate
`ghcr-pull` Secret in the `platform` namespace for provisioning Jobs. Both Secrets must be created and rotated
separately. Do not put registry credentials in values. The single values file defaults to local `hehmde-pi.local`
routing. For Tailscale, pass `-TailscaleFqdn gugum.<tailnet>.ts.net` to the deployment script; it enables the
Tailscale ingress alongside the local routes and adds its HTTPS origin to the media-signing allowlist.
To roll back, deploy an earlier complete
release manifest and retain its referenced images.

## Install

The experimental platform profile opts into the generic platform administrator identity. After authentik is initialized, an authorized operator supplies the independently verified immutable UID as the platform chart value `platformBootstrap.administratorSubject`; see [platform setup](../home-platform/runbooks/debian-server-setup.md). The chart validates format, not identity or membership. The administrator must be admitted by the gateway and belong to `gugum-users`; Gugum then derives OWNER on each request. An authorized platform administrator installs the application chart, which copies the platform identity into the application namespace.

The gateway and its trust boundaries must be verified before exposing Gugum. Sharing lookup includes users after their first successful login. Provisioning Jobs create restricted database and Silo credentials; GHCR pull Secrets remain separate. Deploy using the versioned release procedure above.

If an install leaves Pods in `ImagePullBackOff`, check the image digest, registry access, and namespace pull Secret. After correcting the cause, restart the workloads to retry immediately:

```powershell
kubectl --kubeconfig $platformKubeconfig rollout restart deployment/gugum-backend -n gugum
kubectl --kubeconfig $platformKubeconfig rollout restart deployment/gugum-frontend -n gugum
kubectl --kubeconfig $platformKubeconfig rollout status deployment/gugum-backend -n gugum --timeout=300s
kubectl --kubeconfig $platformKubeconfig rollout status deployment/gugum-frontend -n gugum --timeout=300s
```

No local Kind override is included. A Kind deployment needs separately supplied values for its
local routes and browser-visible media origin, plus images loaded into the Kind node.

Install the shared platform first, then the application release containing provisioning, workloads and routes.

## Configuration

`platform-values.yaml` is the complete supported configuration surface. Its most important groups are:

| Values path | Purpose |
| --- | --- |
| `components.backend.*` | Backend image, replica count, service, environment variables and Secret references, probes, resources, and scheduling. |
| `components.frontend.*` | Frontend image, replica count, service, probes, resources, and scheduling. |
| `imagePullSecrets` | Registry credentials for both application workloads. |
| `configMaps` | Application runtime settings; keep database and bucket identifiers in sync with `infrastructure`. |
| `infrastructure` | Required shared database and/or private bucket and restricted credentials. |
| `routes` | Service-owned routes and target namespaces. |

Keep application settings together in `platform-values.yaml`; use the deployment script's scalar options for environment-specific details. Do not put passwords, access keys, JWT secrets, or TLS material in values files. The service declaration creates the restricted credential Secret; the application chart creates the contract ConfigMap. Route resources in `platform` require permission to manage those resources in both namespaces.
