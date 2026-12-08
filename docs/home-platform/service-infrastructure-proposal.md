# Service-owned infrastructure declarations

Status: design and initial Helm implementation. The example DSL below is illustrative; the implemented interface is Helm values in the service repository. Existing release migration and live-cluster verification remain outstanding.

## Ownership

`home-platform` owns shared MySQL, MinIO, storage, the ingress controller, cluster policy,
administrator credentials, and reusable provisioning machinery. It contains no inventory of
applications, their databases, buckets, routes, or environment-specific settings. Each service
repository owns a versioned declaration of its required resources, workload settings, and its
environment overrides. The platform operator remains responsible for approving which declarations
are applied and for shared capacity and hostname allocation.

## Proposed declaration

Use YAML as a small, versioned declarative DSL rather than inventing a programming language.
For example, Gugum would keep the following in its own repository. This is an illustrative API,
not a file accepted by the current charts:

```yaml
apiVersion: platform.hehmde.io/v1alpha1
kind: ServiceInfrastructure
metadata:
  name: gugum
spec:
  namespace: gugum
  database:
    name: family_service
    user: gugum_app
    collation: utf8mb4_0900_ai_ci
  objectStorage:
    bucket: gugum-media
    policy: read-write-objects
    quota: 1500GB
  credentialsSecret: gugum-platform-secret
  routes:
    - path: /gugum
      target: { service: gugum-frontend, port: 80 }
      stripPrefix: /gugum
    - path: /media
      target: { sharedService: minio, port: 9000 }
      stripPrefix: /media
```

The declaration contains no passwords, access keys, or TLS private keys. Environment overlays
select the allowed hosts, entry points, TLS Secret references, public media origin, and local
images. The service owns its runtime ConfigMap mapping the provisioned endpoint and credential
names to its application's environment variables. The shared API supplies stable endpoint and
credential-key conventions; it must not hard-code Gugum's `GUGUM_*` variable names.

Implement the DSL first as a schema-validated values file consumed by a reusable, versioned
generic application chart that provisions resources and renders application-owned routes. A service supplies a
values file and the operator runs Helm with that file; no controller or custom resource is
required. Render and validate before applying. The schema must reject unknown fields, invalid
MySQL identifiers and bucket names, unsupported policies, malformed paths, and conflicting
routes. Database and object storage should be independently optional. Document resource names,
defaulting, upgrade compatibility, and what happens when a field is removed or renamed.

Provisioning runs in the platform namespace with platform administrator Secrets, never in
application Pods. Restrict who may install or change provisioning releases: a declaration that
can cause an admin-credentialed Job to run is a privileged request, not a tenant security
boundary. Do not allow arbitrary images, scripts, SQL, or Secret references from the declaration.
Create or reuse a restricted application Secret in its own namespace and scope grants to its
database and bucket. Reconciliation must be repeatable, preserve existing credentials, fail
clearly on incompatible existing resources, and avoid silently changing credentials or exposing
secret values. Removal of a declaration must not delete data, accounts, or credentials by
default; cleanup is an explicit operator procedure with backup and recovery checks.

Application namespaces need explicit network-policy access to the shared service ports; design
this as an operator-controlled admission/label contract, not a hard-coded list of application
names. Prevent an untrusted service from granting itself access merely by changing a namespace
label. Provisioning Jobs must retain their own access. For `/media`, use an application-owned
route in the platform namespace or a supported cross-namespace routing mechanism: Kubernetes
Ingress cannot directly target a Service in another namespace. Preserve the incoming host,
method, body, and query string and strip exactly `/media` so S3 signatures remain valid. TLS
Secrets remain namespace-scoped. Enforce host/path uniqueness across service declarations.

## Migration and acceptance

1. Implement and validate the reusable provisioner with a second, synthetic service as well as
   Gugum, proving that no Gugum-specific settings remain in shared chart defaults or templates.
2. Move Gugum's declaration, runtime contract, and routing settings into its repository. Keep
   the current database, user, bucket, policy, Secret, Service endpoints, and route names.
3. Prepare a staged Helm ownership migration for every existing non-hook resource, including the
   namespace, RBAC, ConfigMaps, middleware, and ingress in both namespaces. A Helm release can
   delete resources removed from its stored manifest; changing live ownership annotations alone
   is not sufficient. Test the exact transition from the currently installed chart version on an
   isolated cluster, including the case where the namespace was already present at installation.
   Preserve the restricted Secret and persistent volumes, verify backups, and document rollback.
4. Install shared services first, supply the app and TLS Secrets, and install the application release with provisioning, workloads and routes. Update Pi and Kind deployment instructions and
   scripts together, including existing `--reuse-values` deployments.
5. Run Helm lint and rendering for both charts and Kind overrides; check upgrades and repeated
   provisioning against a cluster. Verify database and bucket isolation, credential preservation,
   network policies, local/public routes, and signed uploads and downloads with query strings.
   Confirm an application release never receives administrator credentials. Rendering does not
   prove actual cluster behavior.

Do not upgrade an existing platform release to the new chart before completing and testing the staged migration: the old stored manifest contains Gugum resources.
