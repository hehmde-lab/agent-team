# Raspberry Pi bootstrap

For scripted initialization of a fresh Debian 13 server, see [clean Debian server setup](debian-server-setup.md). This Pi-specific runbook remains the hardware and recovery reference.

This runbook prepares the documented Raspberry Pi 5 and SSD for the shared platform. It assumes Raspberry Pi OS is
already booting from the T5 EVO and `/dev/sda2` is the existing ext4 root filesystem.

## Verify the host

```bash
uname -m
lsblk -o NAME,SIZE,FSTYPE,LABEL,MOUNTPOINTS,MODEL,TRAN
findmnt /
df -hT /
free -h
swapon --show
lsusb -t
```

The architecture baseline expects `aarch64`, the T5 EVO as the root disk, at least 200 GB free, active cooling, wired
Ethernet, and a stable 5 V / 5 A supply.

## Enable and verify SSD TRIM

Check whether the T5 EVO already exposes discard support through USB:

```bash
lsblk --discard
```

If `sda` has non-zero `DISC-GRAN` and `DISC-MAX` values, skip to the `fstrim` verification below. If both values
are `0B`, the T5 EVO USB interface is not exposing UNMAP (SCSI discard) to Linux by default. Do not enable the
timer yet. First check whether the kernel provides a provisioning-mode control and identify the SCSI address for
`sda`:

```bash
find /sys/class/scsi_disk -name provisioning_mode -print -exec cat {} \;
readlink -f /sys/block/sda/device
```

The final component of the second command's output is an address such as `0:0:0:0`. If a matching
`/sys/class/scsi_disk/<address>/provisioning_mode` file exists, temporarily select UNMAP and confirm that discard
is now exposed:

```bash
echo unmap | sudo tee /sys/class/scsi_disk/<address>/provisioning_mode
lsblk --discard
```

Replace `<address>` with the actual SCSI address. Continue only when `sda` now reports non-zero discard values.
This setting is temporary and is reset after a reboot. If no matching provisioning-mode file exists, or discard
values remain `0B`, do not force this workaround; leave scheduled TRIM disabled.

Before making the setting persistent, verify that the filesystem accepts a real discard request:

```bash
sudo fstrim -av
```

For the observed T5 EVO, `lsusb -nn` reports the USB ID `04e8:6200`. Create the following udev rule to apply the
working UNMAP setting whenever that drive is connected. Confirm the ID on the host before using it; the vendor and
product fields contain the two separate parts of the USB ID, not the complete `vendor:product` string.

```bash
lsusb -nn
sudo nano /etc/udev/rules.d/50-usb-ssd-trim.rules
```

Add this one line to the rule file:

```udev
ACTION=="add|change", SUBSYSTEM=="scsi_disk", ATTRS{idVendor}=="04e8", ATTRS{idProduct}=="6200", ATTR{provisioning_mode}="unmap"
```

Reload the rules and apply them, then confirm the setting also survives a reboot:

```bash
sudo udevadm control --reload-rules
sudo udevadm trigger --action=change --subsystem-match=scsi_disk
sudo udevadm settle
lsblk --discard
sudo reboot
```

After reconnecting, run `lsblk --discard` again. Only when `sda` continues to report non-zero discard values should
the periodic timer be enabled:

```bash
sudo systemctl enable --now fstrim.timer
systemctl status fstrim.timer
```

Create platform-owned storage directories before Kubernetes:

```bash
sudo install -d -m 0755 /var/lib/platform/postgres
sudo install -d -m 0755 /var/lib/platform/silo
```

## Enable the required Raspberry Pi cgroups

K3s requires memory cgroups on Raspberry Pi OS. Before installing K3s, inspect the kernel command line:

```bash
cat /boot/firmware/cmdline.txt
```

If `cgroup_memory=1` and `cgroup_enable=memory` are not already present, edit the file:

```bash
sudo nano /boot/firmware/cmdline.txt
```

Append the following two parameters to the end of its existing single line. Do not add a second line:

```text
cgroup_memory=1 cgroup_enable=memory
```

Reboot to apply the kernel configuration, then reconnect and continue with the K3s installation:

```bash
sudo reboot
```

## Install the pinned K3s baseline

The target is K3s `v1.36.1+k3s1`, including its bundled Traefik controller. The following command is for the first installation on a fresh server only; do not run it to modify an existing K3s server or migrate existing data. Review the K3s security and compatibility notes before deliberately changing this pin. The encryption settings below have not been verified on a live installation.

```bash
curl -sfL https://get.k3s.io | \
  INSTALL_K3S_VERSION='v1.36.1+k3s1' \
  sh -s - server --write-kubeconfig-mode 0600 --tls-san hehmde-pi.local \
    --secrets-encryption --secrets-encryption-provider secretbox
```

Before creating platform Secrets, confirm K3s reports encryption enabled and an active `secretbox` key with `sudo k3s secrets-encrypt status`; do not print the encryption configuration or keys. This status alone does not establish that historical records from an existing datastore were encrypted. Back up the matching K3s server token and encryption configuration securely with the datastore recovery point, then test restoration on an isolated system. See [backup and restore](backup-restore.md). Existing K3s installations need a separately reviewed migration and recovery plan; do not enable, rotate, restart or re-encrypt them using this fresh-install procedure.

Configure `kubectl` for the administrator, then label the single storage node:

```bash
sudo kubectl label node "$(hostname)" home-platform/storage=true
sudo kubectl get nodes -o wide
```

Do not expose `/etc/rancher/k3s/k3s.yaml`. It is a cluster-administrator credential.

## Make platform images available

The platform pulls the pinned ARM64 Silo image from Docker Hub and helper images from GHCR; see [platform image builds](../images.md)
for publication, private package access, update, and rollback. Wait for a successful image workflow
before the first deployment and ensure the Pi can reach the registry. For private packages, create
an image pull Secret in the platform namespace and configure it on both charts as described there.

## Deploy the platform

Use this procedure after the Pi has completed the preceding bootstrap. Run the commands from a checkout of the
`home-platform` repository on your PC. Replace `<pi-user>` and `<pi-host>` with the SSH user and stable Pi hostname
or LAN address. The copied K3s kubeconfig is a cluster-administrator credential: keep it in a protected local
directory and never commit or share it.

1. Copy the kubeconfig over SSH, point it at the Pi instead of loopback, and verify access. On Windows PowerShell:

   ```powershell
   $platformKubeconfig = Join-Path $env:USERPROFILE ".kube\home-platform.yaml"
   New-Item -ItemType Directory -Force (Split-Path $platformKubeconfig) | Out-Null
   ssh <pi-user>@<pi-host> "sudo cat /etc/rancher/k3s/k3s.yaml" | Set-Content -Encoding utf8 $platformKubeconfig
   (Get-Content -Raw $platformKubeconfig).Replace('https://127.0.0.1:6443', 'https://<pi-host>:6443') | Set-Content -Encoding utf8 $platformKubeconfig
   kubectl --kubeconfig $platformKubeconfig get nodes -o wide
   ```

   If the connection is refused, confirm that TCP port `6443` is reachable only from your trusted LAN and that the
   host used in the replacement is valid for the K3s server certificate. Do not expose the Kubernetes API publicly.

   For an existing K3s installation whose certificate has the short host name (for example `hehmde-pi`) but not the
   `.local` name, keep the reachable server address and add a TLS verification name to the kubeconfig instead:

   ```powershell
   (Get-Content -Raw $platformKubeconfig).Replace('server: https://<pi-host>:6443', "server: https://<pi-host>:6443`n    tls-server-name: <certificate-hostname>") | Set-Content -Encoding utf8 $platformKubeconfig
   kubectl --kubeconfig $platformKubeconfig get nodes -o wide
   ```

   For this Pi, use `<pi-host>` as `hehmde-pi.local` and `<certificate-hostname>` as `hehmde-pi`. For a permanent
   solution, add the desired LAN name under `tls-san:` in `/etc/rancher/k3s/config.yaml` and rotate the `api-server`
   certificate during a maintenance window before changing the kubeconfig back.

2. Confirm that the GHCR packages have been published for `linux/arm64` and the Pi can pull
   them. Follow [platform image builds](../images.md) for private registry authentication and
   image selection. No manual image archive transfer is required.

3. Create the platform administrator Secrets yourself through the approved secret-management process. The Helm chart
   expects `platform-postgres-admin` (`POSTGRES_PASSWORD`) and `platform-silo-admin` (`MINIO_ROOT_USER`,
   `MINIO_ROOT_PASSWORD`) in the `platform` namespace. Create that namespace first with
   `kubectl --kubeconfig $platformKubeconfig create namespace platform --dry-run=client -o yaml | kubectl --kubeconfig $platformKubeconfig apply -f -`.
   Do not pass secret values to Helm. If you are not using an external secret manager yet, create the two Secrets
   from values you supply through a protected prompt:

   ```powershell
   $postgresPassword = Read-Host 'PostgreSQL administrator password' -AsSecureString
   $siloRootUser = Read-Host 'Silo root user' -AsSecureString
   $siloRootPassword = Read-Host 'Silo root password' -AsSecureString
   function ConvertTo-Plaintext([Security.SecureString] $value) {
     $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($value)
     try { [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr) }
     finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
   }
   $postgresPasswordText = ConvertTo-Plaintext $postgresPassword
   $siloRootUserText = ConvertTo-Plaintext $siloRootUser
   $siloRootPasswordText = ConvertTo-Plaintext $siloRootPassword

   kubectl --kubeconfig $platformKubeconfig create secret generic platform-postgres-admin -n platform --from-literal=POSTGRES_PASSWORD=$postgresPasswordText --dry-run=client -o yaml | kubectl --kubeconfig $platformKubeconfig apply -f -
   kubectl --kubeconfig $platformKubeconfig create secret generic platform-silo-admin -n platform --from-literal=MINIO_ROOT_USER=$siloRootUserText --from-literal=MINIO_ROOT_PASSWORD=$siloRootPasswordText --dry-run=client -o yaml | kubectl --kubeconfig $platformKubeconfig apply -f -
   Remove-Variable postgresPassword,postgresPasswordText,siloRootUser,siloRootUserText,siloRootPassword,siloRootPasswordText
   ```

   The prompts do not echo values or add them to PowerShell history. The plaintext values exist briefly in local
   process memory and are passed to `kubectl`; run this only on your trusted PC. Re-running the commands updates the
   named Secrets with the values you enter.

4. For a fresh installation, install the shared chart and verify shared services:

   ```powershell
   helm upgrade --install home-platform .\helm\home-platform --kubeconfig $platformKubeconfig --namespace platform --wait --timeout 10m
   kubectl --kubeconfig $platformKubeconfig rollout status deployment/postgres -n platform --timeout=300s
   kubectl --kubeconfig $platformKubeconfig rollout status deployment/silo -n platform --timeout=300s
   ```

   Follow `agent-team/docs/gugum/platform-integration.md` to install its declaration, workloads and routes.
   The Pi's platform release has been migrated to the shared chart. For another existing release containing
   application resources, rehearse ownership migration first: deleting old manifest entries can delete resources.
