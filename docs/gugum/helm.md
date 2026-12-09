# Gugum application values

The generic `home-platform/helm/application` chart installs Gugum workloads, infrastructure, runtime contract and routes using these values; see [platform integration](platform-integration.md).
Existing platform releases require a tested ownership migration before upgrading.

## Deploy a versioned release to the Raspberry Pi

`VERSION` is the shared image-release version for the frontend and backend. `scripts/deploy-pi.ps1` builds both Linux
ARM64 OCI archives with that tag, copies them to the Pi, imports them into K3s containerd, upgrades Helm, then restarts
both workloads. This also makes a same-version redeployment use the newly imported images instead of retaining old Pods.

From the repository root, run:

```powershell
.\scripts\deploy-pi.ps1 -PiTarget <pi-user>@hehmde-pi.local -TailscaleFqdn gugum.<tailnet>.ts.net
```

If the platform kubeconfig has a different path, pass it explicitly:

```powershell
.\scripts\deploy-pi.ps1 -PiTarget <pi-user>@hehmde-pi.local -TailscaleFqdn gugum.<tailnet>.ts.net -Kubeconfig C:\path\to\home-platform.yaml
```

The script requires Docker Desktop with Buildx, OpenSSH `scp`/`ssh`, Helm, kubectl, and a home-platform checkout. Pass `-PlatformChart` if its shared application chart is not at the default workspace path. On its first run it creates a
dedicated unencrypted deployment key at `~/.ssh/gugum-deploy` and uses your existing SSH authentication once to add
its public key to the Pi account. That can be a password or an existing SSH key, depending on the Pi configuration.
Later `ssh` and `scp` commands use the deployment key non-interactively; no password is stored or passed on a command
line. Pass `-SshKeyPath` to use a different already-authorized key. It waits for both rollouts and prints the image
tags actually configured on the deployments. OCI archives are kept only locally in the ignored
`.deploy-artifacts/` directory; successfully imported Pi copies are removed.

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

If an earlier install left Pods in `ImagePullBackOff`, importing the matching images above is sufficient; restart the
workloads to retry immediately:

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
