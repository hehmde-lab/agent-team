# Clean Debian server setup

The Home Platform checkout provides `scripts/init-server.sh` and `scripts/setup-home-platform.sh` for a fresh Debian 13 server on amd64 or arm64. Obtain the checkout on the server, then run the scripts in that order as root. The first installs the pinned K3s and Helm versions and creates the platform storage directories. The second prepares the administrator Secrets, configures the tailnet, and installs the Home Platform chart and its isolated Tailscale Operator. Authentik is configured separately using Helm. It does not deploy Gugum.

## Private chart access and upgrades

Obtain trusted copies of `scripts/setup-home-platform.sh`, `scripts/k3s-encryption-check.sh`, and `scripts/tailscale-bootstrap.py` together. Run `sudo bash scripts/setup-home-platform.sh` from their parent checkout or directory. The setup script installs the latest successfully published private Home Platform OCI chart on a fresh server. If Helm cannot access it, setup prompts for a GitHub username and a classic personal access token with `read:packages` and access to the private package; organization approval or SSO authorization may also be needed. Enter the token at the hidden terminal prompt, never in chat. Helm stores it base64-encoded, not encrypted, in root-only registry configuration for later use.

To upgrade an existing release explicitly, without rerunning setup:

```bash
sudo env KUBECONFIG=/etc/rancher/k3s/k3s.yaml HELM_REGISTRY_CONFIG=/root/.config/helm/registry/config.json \
  helm upgrade home-platform oci://ghcr.io/hehmde-lab/home-platform/charts/home-platform \
  --namespace platform --reuse-values --wait --timeout 10m
```

The latest successfully published chart may lag `main` if publication is pending or fails. The command reuses existing values and makes a live upgrade; setup itself only verifies an already installed release. GitHub package access is separate from the Tailscale API token and any image pull credentials required by cluster workloads.

## Initialize authentik

Authentik is optional and is configured separately from initial platform setup. Before proceeding, inspect the current Helm values and confirm `authorization.enabled` is false. Replace the example origin with the exact HTTPS gateway origin. The following explicitly upgrades the existing release, preserving its other values and leaving the gateway disabled:

```bash
sudo env KUBECONFIG=/etc/rancher/k3s/k3s.yaml HELM_REGISTRY_CONFIG=/root/.config/helm/registry/config.json \
  helm upgrade home-platform oci://ghcr.io/hehmde-lab/home-platform/charts/home-platform \
  --namespace platform --reuse-values \
  --set identity.authentik.enabled=true --set identity.authentik.bootstrap.automated=true \
  --set-string identity.authentik.baseUrl=https://platform.example.ts.net \
  --wait --wait-for-jobs --timeout 25m
```

Display the generated initial `akadmin` password only in a private terminal:

```bash
sudo env KUBECONFIG=/etc/rancher/k3s/k3s.yaml kubectl -n platform get secret platform-authentik \
  -o jsonpath='{.data.bootstrap-admin-password}' | base64 --decode
echo
```

The password is stored in a Kubernetes Secret; restrict access and preserve the Secret, installation identity and PostgreSQL data together for recovery. The Job initializes an administrator UID and is tested in a disposable namespace. Gateway authentication, MFA, backup recovery and Tailscale exposure are not yet validated; configuring an HTTPS origin does not expose or verify them. See the Home Platform chart's `AUTHORIZATION.md` before enabling any gateway.

## Configure the platform administrator

Install or upgrade the platform chart first with the default empty administrator subject, so its admission guard exists. After authentik is initialized, an authorized platform administrator sets `platformBootstrap.administratorSubject` in a values file to the independently verified 64-character lowercase authentik UID and performs an explicit Helm upgrade, preserving the release’s other values. The chart checks UID format, not identity or group membership. It refuses to change or remove an existing identity and refuses to adopt an existing standalone ConfigMap; do not use chart-wide `--take-ownership` as a shortcut. A separately rehearsed migration is required for such a ConfigMap. Applications opt in through the generic chart and must meet their own gateway and group requirements. Protect admission policy, bindings, RBAC, workload and exec access, and verify enforcement before use. The experimental gateway still requires its documented security and integration checks before exposure.

## Configure platform services

The setup script prompts without echo for a Tailscale API access token with permission to update the tailnet policy and DNS settings and create OAuth credentials. Create a short-lived token in the Tailscale admin console and revoke it after setup; never commit it or put it in a shell command. The script preserves existing policy and tests it through the API, but existing broad grants remain in effect and must be reviewed before exposing an application. Enabling HTTPS makes certificate names visible in public certificate-transparency logs.

Generated platform administrator credentials are stored in `/root/home-platform-credentials` and Kubernetes Secrets. Back them up securely outside the server; they are required for recovery. This workflow is for a clean installation, not migration of an existing release or stateful data. See the [Raspberry Pi runbook](raspberry-pi-bootstrap.md) for Pi hardware, storage and recovery guidance, and the [Tailscale runbook](tailscale-access.md) for the separate Gugum ingress and access checks.

Fresh K3s setup enables Kubernetes Secret encryption with `secretbox` before platform Secrets are created. Both scripts require the server to report an active provider before proceeding. A normal initialization rerun preserves data and reuses only the pinned K3s version with active `secretbox`; incompatible installations, ambiguous partial K3s state and K3s environment overrides are refused. This is not an in-place encryption migration.

For an explicitly authorized fresh start, `sudo bash scripts/init-server.sh --erase` uninstalls K3s and deletes the platform PostgreSQL, Silo and retired database and MinIO data directories and generated administrator credentials. This permanently destroys the existing cluster and platform data. It checks for mounted or symlinked data paths and refuses unsafe or ambiguous states. The normal backup requirement applies unless the owner explicitly authorizes proceeding without one. The script then initializes the server; run `setup-home-platform.sh` separately afterward, with the Tailscale token ready for its hidden prompt.

The K3s configuration, token and compatible datastore backup are recovery-critical and must be protected together as described in [backup and restore](backup-restore.md). The Pi reset and initial repeat run were validated on 2026-12-11 with the previous MySQL configuration; the PostgreSQL setup and reset have not yet been validated on the Pi. Platform setup is a separate step.
