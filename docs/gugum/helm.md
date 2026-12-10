# Gugum application values

The generic `home-platform/helm/application` chart installs Gugum workloads, infrastructure, runtime contract and routes using these values; see [platform integration](platform-integration.md).
Existing platform releases require a tested ownership migration before upgrading.

## Deploy a versioned release to the Raspberry Pi

Run the Home Platform **Publish application images** workflow manually and select `gugum`. It builds the frontend and backend for Linux ARM64 and records their exact
image digests in a release manifest. Wait for the workflow to succeed and review its scan reports before
deploying. Download the `release-manifest` Actions artifact (`release.json`) from the chosen Home Platform run, then run:

```powershell
.\scripts\deploy-pi.ps1 -ReleaseManifest C:\path\to\release.json -TailscaleFqdn gugum.<tailnet>.ts.net -ValuesFile .\platform-values-pi.yaml
```

The manifest is also stored durably in `ghcr.io/hehmde-lab/gugum/release:run-<run-id>-<attempt>`.
To recover its `release.json` after the Actions artifact expires, authenticate to GHCR if needed, pull
that image with `docker pull --platform linux/arm64 <release-image>`, create a container with `docker create
<release-image> /unused`, copy `/release.json` out with `docker cp`, and remove the temporary container with
`docker rm`. Retain the registry release artifact and its referenced component digests for rollback.

The script requires Helm, kubectl, a kubeconfig for the target cluster, and a Home Platform checkout
with the digest-aware application chart. Pass `-PlatformChart` or `-Kubeconfig` if the defaults differ.
It validates the manifest, upgrades the release using its exact backend and frontend digests, and waits
for both rollouts. The Pi must be able to pull the images from GHCR. If packages are private, create a
registry pull Secret in the `gugum` namespace and refer to it using `imagePullSecrets` in a non-secret
values override passed with `-ValuesFile`. The Pi override `platform-values-pi.yaml` also references a separate
`ghcr-pull` Secret in the `platform` namespace for the application chart's provisioning Jobs. Both Secrets
must be created and rotated separately. Do not put registry credentials in values. The existing Pi releases
still use their transition charts; do not use the shared chart deployment command against them until the Helm
ownership migration has been rehearsed. To roll back, deploy an earlier complete
release manifest and retain its referenced images.

## Install

After creating the Gugum namespace, create the
Gugum-owned application Secret yourself and install from the repository root:

```powershell
$jwtSecret = Read-Host 'JWT signing secret (at least 32 characters)' -AsSecureString
$ownerEmail = Read-Host 'First owner email'
$ownerPassword = Read-Host 'First owner password (at least 12 characters)' -AsSecureString

function ConvertTo-Plaintext([Security.SecureString] $value) {
  $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($value)
  try { [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr) }
  finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
}

$jwtSecretText = ConvertTo-Plaintext $jwtSecret
$ownerPasswordText = ConvertTo-Plaintext $ownerPassword
if ($jwtSecretText.Length -lt 32) { throw 'JWT signing secret must contain at least 32 characters.' }
if ($ownerPasswordText.Length -lt 12) { throw 'First owner password must contain at least 12 characters.' }

kubectl --kubeconfig $platformKubeconfig create secret generic gugum-backend-secret -n gugum --from-literal=GUGUM_JWT_SECRET=$jwtSecretText --from-literal=GUGUM_BOOTSTRAP_OWNER_EMAIL=$ownerEmail --from-literal=GUGUM_BOOTSTRAP_OWNER_PASSWORD=$ownerPasswordText --dry-run=client -o yaml | kubectl --kubeconfig $platformKubeconfig apply -f -
Remove-Variable jwtSecret,jwtSecretText,ownerEmail,ownerPassword,ownerPasswordText
```

The prompts do not echo values or add them to PowerShell history. They are briefly passed to `kubectl` in local
process memory. The owner is created only when that email does not already exist, so changing this Secret later does
not reset an existing owner's password.

```powershell
helm upgrade --install gugum C:\prog\home-platform\helm\application --namespace gugum --values .\platform-values.yaml --set-string tailscaleIngress.fqdn=gugum.<tailnet>.ts.net --wait --wait-for-jobs --timeout 10m
```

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

Use a non-secret override file for each environment and pass it with `--values`; use `--set` for a one-off scalar input. Do not put passwords, access keys, JWT secrets, or TLS material in values files. The service declaration creates the restricted credential Secret; the application chart creates the contract ConfigMap. Route resources in `platform` require permission to manage those resources in both namespaces.
