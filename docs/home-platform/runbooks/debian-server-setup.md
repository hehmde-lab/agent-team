# Clean Debian server setup

The Home Platform checkout provides `scripts/init-server.sh` and `scripts/setup-home-platform.sh` for a fresh Debian 13 server on amd64 or arm64. Obtain the checkout on the server, then run the scripts in that order as root. The first installs the pinned K3s and Helm versions and creates the platform storage directories. The second creates the administrator Secrets, configures the tailnet, and installs the Home Platform chart and its isolated Tailscale Operator. It does not deploy Gugum.

## Maintain a server checkout

The setup script maintains a local checkout. From an initial trusted copy on the Pi, run as the Pi administrator with `sudo` and supply a reviewed full commit ID:

```bash
sudo bash scripts/setup-home-platform.sh --repository-commit <full-commit-sha>
```

For a clone or commit update, the script prompts without echo for a fine-grained GitHub personal access token restricted to the Home Platform repository with Contents read access. Observe organization approval and expiry requirements. Enter it at the terminal, never in chat or the command line. The token is held in memory for that invocation and not stored for later use.

The script verifies the commit is in the fetched `main` history, then continues from `~/home-platform`; it refuses a dirty or unrelated checkout. Later runs from the verified checkout can omit the commit ID and need no GitHub token; supply a new full commit ID to update. GitHub access is separate from the Tailscale API token and any private container registry access.

## Configure platform services

The setup script prompts without echo for a Tailscale API access token with permission to update the tailnet policy and DNS settings and create OAuth credentials. Create a short-lived token in the Tailscale admin console and revoke it after setup; never commit it or put it in a shell command. The script preserves existing policy and tests it through the API, but existing broad grants remain in effect and must be reviewed before exposing an application. Enabling HTTPS makes certificate names visible in public certificate-transparency logs.

Generated platform administrator credentials are stored in `/root/home-platform-credentials` and Kubernetes Secrets. Back them up securely outside the server; they are required for recovery. This workflow is for a clean installation, not migration of an existing release or stateful data. See the [Raspberry Pi runbook](raspberry-pi-bootstrap.md) for Pi hardware, storage and recovery guidance, and the [Tailscale runbook](tailscale-access.md) for the separate Gugum ingress and access checks.

Fresh K3s setup enables Kubernetes Secret encryption with `secretbox` before platform Secrets are created. Both scripts require the server to report an active provider before proceeding. A normal initialization rerun preserves data and reuses only the pinned K3s version with active `secretbox`; incompatible installations, ambiguous partial K3s state and K3s environment overrides are refused. This is not an in-place encryption migration.

For an explicitly authorized fresh start, `sudo bash scripts/init-server.sh --erase` uninstalls K3s and deletes the platform MySQL, Silo, retired MinIO and authentik PostgreSQL data directories and generated administrator credentials. This permanently destroys the existing cluster and platform data. It checks for mounted or symlinked data paths and refuses unsafe or ambiguous states. The normal backup requirement applies unless the owner explicitly authorizes proceeding without one. The script then initializes the server; run `setup-home-platform.sh` separately afterward, with the Tailscale token ready for its hidden prompt.

The K3s configuration, token and compatible datastore backup are recovery-critical and must be protected together as described in [backup and restore](backup-restore.md). The Pi reset and initial repeat run were validated on 2026-12-11; platform setup is a separate step.
