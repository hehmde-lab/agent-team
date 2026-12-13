# Project instructions

## Orientation

Before changing this platform, read:

1. [Platform architecture](architecture.md)
2. [Raspberry Pi bootstrap and PC deployment](runbooks/raspberry-pi-bootstrap.md)
3. The relevant application contract under `../`
4. The relevant operational runbook under `runbooks/`

## Ownership rules

- This workspace owns Raspberry Pi host configuration, K3s, shared PostgreSQL and Silo, persistent storage, ingress
  routing and TLS, platform administrator credentials, generic onboarding, monitoring, and backup procedures.
- Application repositories own their workloads, schema migrations, object lifecycle, restricted application
  credentials, and manifests that provision their own database/account and bucket/policy/quota.
  They consume platform services over Kubernetes networking and never mount platform data paths.
- Application-specific onboarding, including selecting initial application owners and managing their configuration, belongs to the application. Platform setup may provide generic infrastructure but must not create or configure application-specific resources.
- Keep shared platform charts, defaults, and identity bootstrap independent of any particular application. Application-specific Authentik applications, providers, groups, policies, routes, and their names belong in application-owned configuration; expose only generic integration mechanisms from the platform. Use neutral examples and test fixtures when validating shared infrastructure.
- Each application maintains one infrastructure values file containing its workload, provisioning, routing, and gateway configuration. Use the scoped gateway transformation for the platform chart and supply the complete file to the application chart; keep secrets out of it.
- Never commit real credentials, recovery keys, database dumps, object backups, or kubeconfig files.
- Keep one PostgreSQL workload and one Silo workload attached to their respective data directories.
- Do not manipulate Silo data files outside the Silo API.
- Use `Retain` for stateful volumes and require a verified backup before destructive storage or database changes.
- Pin host, cluster, controller, database, and object-store versions. Record why a pin changes.
- Keep application provisioning idempotent and least-privileged.

Update the shared `docs/home-platform/architecture.md` in agent-team whenever storage, security, tenancy, service endpoints, or platform ownership changes.

## Shared agent skills

Shared Hehmde Lab agents and skills are maintained in the `hehmde-lab/agent-team`
repository, alongside this document. Read the relevant skill from `.agents/skills/` there when
it is not automatically available. Shared skills supplement these platform instructions.
