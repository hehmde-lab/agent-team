# Reusable application chart

Install this chart with non-secret values owned by the application repository. `components` maps
component names to image, Service ports, replicas, Kubernetes `env`/`envFrom`, probes, resources,
and scheduling fields. Each component gets a Deployment and Service named `<release>-<component>`.
`configMaps` maps names to string-valued data. `routes` declares Traefik strip-prefix middleware and
Ingress routes, including the namespace of the target Service; set `stripPrefix: false` for paths that must remain unchanged. Refer to Gugum's `platform-values.yaml`
for a complete example. The `infrastructure` values select optional MySQL and MinIO provisioning.

```sh
helm template gugum ./helm/application -n gugum -f <gugum-checkout>/platform-values.yaml --set-string tailscaleIngress.fqdn=gugum.<tailnet>.ts.net
```

Use Secrets via `env.valueFrom.secretKeyRef`, never values containing passwords or tokens. The
operator must authorize any route namespace outside the application namespace, pre-create TLS
Secrets there, and review host/path collisions. Kubernetes Ingress must reside in the namespace
of its target Service. The media route must preserve the Host, query, method and body for S3
signatures. Arbitrary application values can select images and Secret references; this chart is
not a security boundary between mutually untrusted tenants.

Existing releases need a rehearsed Helm ownership migration, particularly when routes are
currently owned by another release. Do not assume `--take-ownership` keeps an old release from
deleting a resource in its stored manifest. The chart has not been validated against a live cluster.


The manually dispatched Home Platform application image workflow reads the selected application's `platform-values.yaml`. By default each
component builds from `./<component>` using `./<component>/Dockerfile`. Optional `build.context` and
`build.dockerfile` override these paths; `build.enabled: false` explicitly excludes a prebuilt image.
Buildable component repositories must be `ghcr.io/<owner>/<application-repository>/<component>`.
The workflow validates paths, builds ARM64 candidates, scans the exact digests, and publishes a release
manifest for the complete successful build. In Home Platform's Actions, run **Publish application images**
and select the project. The current allowlist maps `gugum` to `hehmde-lab/gugum` on `main`; adding a
project requires a reviewed workflow change. Configure the Home Platform Actions secret
`APPLICATION_SOURCE_TOKEN` with read-only contents access to the allowed application repositories. Set
the Actions variable `GHCR_USERNAME` and secret `GHCR_PUSH_TOKEN` to a registry identity with read and
write access to the selected application's GHCR packages. A classic personal access token requires
`read:packages` and `write:packages` scopes and an account authorized for those packages. Do not store
tokens in values. The workflow resolves the application commit once and builds every component at that
commit. Candidate tags are not release approval.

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
MySQL and MinIO state. Verify backups and rehearse Helm ownership transfers before moving an existing
release to this chart. Provisioning has not been validated on a live cluster.

When Tailscale ingress is enabled, `tailscaleIngress.endpointConfigMap` and `endpointKey` can name a
configured ConfigMap and its public-origin key. The chart fills that key with `https://` plus the
configured FQDN; an explicitly supplied nonempty value must match. With Tailscale ingress disabled,
the ConfigMap values are used unchanged, allowing a separate local origin.
