# Reusable application chart

Install this chart with non-secret values owned by the application repository. `components` maps
component names to image, Service ports, replicas, Kubernetes `env`/`envFrom`, probes, resources,
and scheduling fields. Each component gets a Deployment and Service named `<release>-<component>`.
`configMaps` maps names to string-valued data. `routes` declares Traefik strip-prefix middleware and
Ingress routes, including the namespace of the target Service; set `stripPrefix: false` for paths that must remain unchanged. Refer to Gugum's `platform-values.yaml`
for a complete example. The `infrastructure` values select optional PostgreSQL and Silo provisioning.

```sh
helm template gugum ./helm/application -n gugum -f <gugum-checkout>/platform-values.yaml
```

Use Secrets via `env.valueFrom.secretKeyRef`, never values containing passwords or tokens. The
operator must authorize any route namespace outside the application namespace, pre-create TLS
Secrets there, and review host/path collisions. Kubernetes Ingress must reside in the namespace
of its target Service. The media route must preserve the Host, query, method and body for S3
signatures. Arbitrary application values can select images and Secret references; this chart is
not a security boundary between mutually untrusted tenants.

Existing releases need a rehearsed Helm ownership migration, particularly when routes are
currently owned by another release. Do not assume `--take-ownership` keeps an old release from
deleting a resource in its stored manifest. On the Pi, Gugum was migrated to this chart; each existing
installation still needs its own rehearsed migration.


The manually dispatched Home Platform application image workflow reads the selected application's
`platform-values.yaml` to discover buildable components. See [application image publishing](application-images.md)
for the component conventions, credential setup, operation, scan policy, and release artifacts.

Use `image.digest: sha256:...` to deploy an immutable image digest; it takes precedence over `image.tag`.
A release manifest records a matching set of application component digests. Retain both the manifest and
referenced registry images for rollback. Private application images require an `imagePullSecrets` entry
and a corresponding Secret in the application namespace. Image publication does not deploy workloads.

## Provisioning

Set `infrastructure.database.enabled` and/or `infrastructure.media.enabled` in application values.
The operator must create the platform administrator Secrets and install shared services first.
The namespace in the declaration must match the release namespace. Use `--wait --wait-for-jobs`
so both the workloads and revision-specific provisioning Jobs finish. Jobs run in the platform
namespace and access administrator Secrets; application workloads receive only the restricted Secret.
The installer needs permissions in both namespaces and must be trusted to select resource names and
admin Secret references. Existing restricted Secret keys must match the declared resources; missing
keys fail provisioning and are not replaced. Uninstall does not remove the generated Secret or external
PostgreSQL and Silo state. Verify backups and rehearse Helm ownership transfers before moving an existing
release to this chart. Provisioning jobs are enabled by default; `infrastructure.runProvisionJobs: false`
temporarily suppresses them for a reviewed migration without removing their supporting resources. This
option was used during the Pi ownership transfer, so that transfer did not validate live provisioning.

When Tailscale ingress is enabled, `tailscaleIngress.endpointConfigMap` and `endpointKey` can name a
configured ConfigMap and its public-origin key. The chart fills that key with `https://` plus the
configured FQDN; an explicitly supplied nonempty value must match. With Tailscale ingress disabled,
the ConfigMap values are used unchanged, allowing a separate local origin.
Alternatively, set `endpointListKey` instead of `endpointKey` to append the Tailscale HTTPS origin
to an existing comma-separated list in that ConfigMap. The first configured origin stays first; the
chart avoids appending the same origin twice. This supports local and Tailscale access together.
