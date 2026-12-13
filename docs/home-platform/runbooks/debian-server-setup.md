# Clean Debian server setup

The Home Platform checkout provides `scripts/init-server.sh` and `scripts/setup-home-platform.sh` for Debian 13 on amd64 or arm64. Run initialization first, then setup as root. Initialization prepares K3s, Helm, and storage. Setup prepares platform credentials and installs or upgrades the platform release, including Authentik initialization and its Tailscale operator. Setup does not deploy Gugum or enable the experimental gateway.

## Private chart access and upgrades

Obtain a trusted copy of the complete `scripts/` directory, including `setup-home-platform.sh`, `k3s-encryption-check.sh`, `tailscale-bootstrap.py` and `tailscale-domain.py`. Run `sudo bash scripts/setup-home-platform.sh` from their parent checkout or directory. The script installs the latest successfully published private Home Platform OCI chart or upgrades an eligible existing managed release. The published chart may lag `main` if publication is pending or fails. Existing release values and credentials are retained. The script refuses downgrades, unmanaged or failed releases, lingering MySQL volumes or workload, and missing Silo storage or administrator credentials. If PostgreSQL storage is absent, it creates a directory only when no PostgreSQL PV or PVC exists. It reuses an existing Tailscale operator OAuth Secret; otherwise it runs Tailscale bootstrap. Review the chart changes, backup and recovery requirements before upgrading stateful services: Helm may alter or remove other resources, and the script does not compare complete manifests. An upgrade is not a database migration.

If Helm cannot access the chart, setup prompts for a GitHub username and a classic personal access token with `read:packages` and access to the private package; organization approval or SSO authorization may also be needed. Enter the token at the hidden terminal prompt, never in chat. Helm stores it base64-encoded, not encrypted, in root-only registry configuration for later use. GitHub package access is separate from the Tailscale API token and any image pull credentials required by cluster workloads.

Setup also creates `platform/ghcr-pull` when absent, prompting for registry credentials without placing them in command arguments. It preserves an existing Secret and rejects one with the wrong type or missing key. Application namespace pull Secrets are managed separately by the application operator.

## Initialize authentik

Setup enables Authentik and its bootstrap Job through Helm, without enabling the experimental gateway. Choose an unused short gateway name at the prompt or supply `HOME_PLATFORM_GATEWAY_NAME`; setup discovers the tailnet DNS suffix using the Tailscale operator and constructs the HTTPS origin. Enable MagicDNS and HTTPS in the tailnet. On a fresh installation the operator must register before the origin can be discovered, so setup deploys it first and initializes Authentik in a subsequent Helm upgrade. If discovery fails, resolve the reported operator or API issue and rerun setup; the initial platform release may already exist. The actual address is assigned when the gateway ingress is created; confirm it matches the configured origin. Initializing Authentik does not create that ingress or make the address accessible.

On reruns, setup preserves an already initialized identity and its origin. Direct Helm users must set `identity.authentik.enabled=true`, `identity.authentik.bootstrap.automated=true`, and the exact `identity.authentik.baseUrl` on the Helm release; wait for the Jobs as well as workloads. See the chart's `AUTHORIZATION.md`. Do not enable the gateway until the documented security and integration checks have passed.

After Authentik rolls out, setup prompts for an already provisioned, scoped non-superuser API token if `platform/platform-authentik-reconciler` is absent, and creates its `token` key without putting the token in command arguments. Establish the account permissions and cooperative outpost-writer rule described in the chart authorization guide first; the script checks Secret type and key presence, not token permissions. On a fresh installation, configure the account after Authentik starts and resume setup. Existing Secrets are not rotated or overwritten.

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

When Tailscale OAuth credentials need initial setup, the setup script prompts without echo for a Tailscale API access token with permission to update the tailnet policy and DNS settings and create OAuth credentials. Create a short-lived token in the Tailscale admin console and revoke it after setup; never commit it or put it in a shell command. The script preserves existing policy and tests it through the API, but existing broad grants remain in effect and must be reviewed before exposing an application. Enabling HTTPS makes certificate names visible in public certificate-transparency logs.

Generated platform administrator credentials are stored in `/root/home-platform-credentials` and Kubernetes Secrets. Back them up securely outside the server; they are required for recovery. A rerun may upgrade a managed release but does not migrate stateful data. See the [Raspberry Pi runbook](raspberry-pi-bootstrap.md) for Pi hardware, storage and recovery guidance, and the [Tailscale runbook](tailscale-access.md) for the separate Gugum ingress and access checks.

Fresh K3s setup enables Kubernetes Secret encryption with `secretbox` before platform Secrets are created. Both scripts require the server to report an active provider before proceeding. A normal initialization rerun preserves data and reuses only the pinned K3s version with active `secretbox`; incompatible installations, ambiguous partial K3s state and K3s environment overrides are refused. This is not an in-place encryption migration.

For an explicitly authorized fresh start, `sudo bash scripts/init-server.sh --erase` uninstalls K3s and deletes the platform PostgreSQL, Silo and retired database and MinIO data directories and generated administrator credentials. This permanently destroys the existing cluster and platform data. It checks for mounted or symlinked data paths and refuses unsafe or ambiguous states. The normal backup requirement applies unless the owner explicitly authorizes proceeding without one. The script then initializes the server; run `setup-home-platform.sh` separately afterward, with the Tailscale token ready for its hidden prompt.

The K3s configuration, token and compatible datastore backup are recovery-critical and must be protected together as described in [backup and restore](backup-restore.md). The Pi reset and initial repeat run were validated on 2026-12-11 with the previous MySQL configuration; the PostgreSQL setup and reset have not yet been validated on the Pi. Platform setup is a separate step.
