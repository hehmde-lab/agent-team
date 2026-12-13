# Private Tailscale access

The Authentik design uses a shared HTTPS gateway, not a standalone Gugum ingress. The Home Platform chart manages the gateway, its Tailscale ProxyGroup and routes; Gugum uses paths on the shared origin. The Pi gateway is enabled using published Home Platform chart 0.10.1 as Helm revision 15; Gugum itself is not deployed. Follow the configuration and remaining security checks in `helm/home-platform/AUTHORIZATION.md` in the separate `home-platform` checkout before changing or relying on it.

## Operator and hostname

The platform chart can create a K3s `HelmChart` resource for the pinned Tailscale Operator in the `tailscale` namespace. K3s manages the operator as a separate Helm release. The server setup script enables it and creates or reuses its `operator-oauth` Secret; protect that Secret and do not put its credentials in Helm values. When configuring it separately, follow the [operator installation guide](https://tailscale.com/docs/kubernetes-operator/install-operator) and preserve other platform values.

The operator rollout and tailnet registration must be checked separately from the parent Helm release. Keep the operator enabled on subsequent upgrades: removing its `HelmChart` resource can cause K3s to uninstall it. Review existing proxy resources before any removal or rollback.

Choose one gateway name and the exact HTTPS origin under the tailnet DNS suffix, such as `https://hehmde.<tailnet>.ts.net`. The setup script derives the suffix using the operator; Authentik must use the same origin. Enable MagicDNS and HTTPS in Tailscale. Verify that the assigned hostname matches the configured origin; a name collision can change it. Tailscale provisions a certificate, and the first connection may take time. Never enable Funnel for this gateway.

## Access controls and verification

The current gateway ProxyGroup uses `tag:k8s`, not the historical standalone `tag:gugum` node. The owner chose to allow tailnet members to reach the gateway; Authentik independently restricts application access. Review the complete tailnet policy and give only intended users and devices access to the gateway on TCP 443. Tailscale grants and ACLs are additive: an existing wildcard rule can still permit access even when a narrower grant is added. Replacing a broad rule can affect other tailnet services, so inventory required connections, test the proposed policy, and preserve a recovery path before changing it. See [Tailscale grants](https://tailscale.com/docs/features/access-control/grants).

Tailnet access and Authentik application access are separate controls. The Pi has verified member MFA login, nonmember denial and authenticated header clearing against a temporary synthetic target, plus selected direct LAN and non-proxy Pod denials; the target was removed after testing. These checks do not establish every RBAC, host or network path. After Gugum deployment, verify the assigned hostname, TLS, login/logout and real signed media uploads and downloads, and test recovery. Keep the Silo bucket private. The signed `/media` route is a capability URL path to Silo and must preserve the signed request; it is not the Authentik-protected UI route.

## Historical standalone ingress

Earlier Gugum instructions used a separate `gugum-private` ingress and `tag:gugum`, optionally shared with individual tailnet users. That design and its `-TailscaleFqdn` deployment option do not describe the current shared Authentik gateway. Do not apply those instructions or remove existing routes based on this historical description; use the current chart and its reviewed migration and recovery plan.
