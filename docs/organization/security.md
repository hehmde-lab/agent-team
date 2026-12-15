# Security boundaries

The platform assumes a trusted operator. An application release can create Jobs that use platform administrator credentials and can import an Authentik blueprint. Review values, chart code, images and release permissions as privileged changes.

## Private access and identity

The shared gateway uses a Tailscale HTTPS endpoint, private Traefik routing and Authentik forward authentication. Keep Funnel disabled. Tailnet reachability, application group membership and access to a specific record are separate decisions.

| Boundary | Required check |
| --- | --- |
| Tailscale → Traefik | Permit only the intended proxy. Check that LAN clients, off-tailnet clients and unrelated Pods cannot bypass it. |
| Traefik → application | Clear incoming identity headers before authentication. Verify each exposed path reaches only its intended component and port. Check nested prefixes, forged headers, components with no route and direct access to workload Services. |
| Authentik → application | Verify the stable UID, allowed group, policy bindings and MFA. The application enforces roles and object-level permissions on the server. |
| Browser → API | For cookie-based sessions enforce origin and CSRF checks on writes. Check that a denied API call yields an error instead of a login page. |
| Browser → Silo | Treat each signed URL as a temporary credential. Keep the bucket private. Test valid, modified and expired URLs. |

The signed media route reaches Silo without the UI's forward-auth check. Authorize each URL before signing it, choose an allowlisted origin and keep the lifetime short. Remove only the external prefix and preserve the signed host, method, body and query. Avoid logging URLs, query strings, cookies, tokens or private object keys. Revoking application access may leave issued links usable until expiry.

## Before enabling the shared gateway

1. Follow [private access setup](https://github.com/hehmde-lab/home-platform/blob/main/docs/runbooks/tailscale-access.md). Keep database, object administration and Kubernetes management endpoints off the public network.
2. Install and check the protective admission policies before enabling the registration slot. Limit changes to trusted platform administrators. Each release must own a separate slot and path on the shared HTTPS origin. Check exact users-group membership for each UI and API. Test denial across apps. Use only mutually trusted frontends because browser scripts share an origin. Independently match the immutable bootstrap UID to the intended administrator.
3. Register with application routes disabled. The automatic reconciler reads policy bindings and updates the shared outpost using a scoped service account. All writers must honor the same lock. Resolve a retained lock only after ruling out an active writer.
4. Inspect the policy and outpost assignment, verify member and nonmember behavior, MFA and recovery access. Only then acknowledge the policy and activate routes. Verification records a point in time. A failed later check does not withdraw active routes.
5. Repeat connection and identity tests on the actual network. If identity can be forged or the gateway bypassed, withdraw access while retaining protective policies.

See the [authorization and recovery procedure](https://github.com/hehmde-lab/home-platform/blob/main/helm/home-platform/AUTHORIZATION.md) for admission, token rotation, lock handling and evidence recovery.

## Secrets and infrastructure

- Protect the admin kubeconfig like root access. Keep Secrets, registry tokens, recovery keys, database dumps and backups outside Git, command arguments, Helm values and logs. Verify K3s Secret encryption and restrict who can read Secrets, create Pods or change labels.
- Keep PostgreSQL and Silo administrator Secrets in `platform`. Provisioners read the named restricted Secret and can create Secrets in the application namespace. Restrict the service accounts and anyone able to schedule or modify their Jobs.
- Keep Authentik signing material and identity data recoverable together. The managed reconciler token is long-lived. Rotate the identity-provider token and matching Kubernetes Secret together with reconciliation paused.
- Check all applicable NetworkPolicies. Allow rules add together and enforcement depends on the cluster network implementation. Test that authorized clients can connect and other Pods cannot. Also verify the database role and bucket policy deny access to another application's data.
- Use a single writer per storage directory. Use database tools and the S3 API for recovery. Check a [recoverable backup](https://github.com/hehmde-lab/home-platform/blob/main/docs/runbooks/backup-restore.md) before a destructive change.

## Supply chain

Limit who can change and dispatch workflows. Review the exact source commit, registry destination, image architecture, digests and vulnerability reports before rollout. The current scanners can produce a successful build with high or critical findings. See [build and deployment](ci-cd.md).
