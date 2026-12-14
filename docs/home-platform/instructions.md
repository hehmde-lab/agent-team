# Home Platform project instructions

Before changing `home-platform`, read the [architecture](architecture.md), [Debian setup](runbooks/debian-bootstrap.md), [platform contract](../platform-contract.md), relevant [runbook](runbooks/) and the affected application's README through the [catalog](../applications.md).

## Change rules

- Keep host configuration, K3s, storage, shared PostgreSQL and Silo, ingress controllers, TLS administration, operator credentials, reusable charts, onboarding, monitoring and recovery procedures with the platform.
- Keep setup, chart defaults and identity bootstrap application-independent. Use neutral examples and test fixtures. Applications own initial owner selection, Authentik registrations, groups, providers, policies and routes.
- Each app maintains one non-secret infrastructure values file for its workloads, provisioning, routing and gateway configuration. It owns its schema migrations, object lifecycle and restricted credentials. Use network services and never mount platform data paths in application Pods.
- Keep one writer per data directory and `Retain` on stateful volumes. Use the Silo API for all object operations. Require a verified backup before destructive storage or database changes.
- Pin host, cluster, controller, database and object store versions. Record why a pin changes. See [image selection](images.md) for mutable chart defaults.
- Keep provisioning idempotent and least-privileged. Never commit credentials, recovery keys, database dumps, object backups or kubeconfigs. Reference Secrets by name and key.
- Check the [platform chart](platform-chart.md) and [application chart](application-chart.md) against affected values. Review the rendered resources and distinguish rendering from live verification of access controls.

Update platform architecture and affected guides whenever storage, security, tenancy, service endpoints or ownership change. Follow [team instructions](../../AGENTS.md). Read relevant [shared skills](../../.agents/skills/) directly if the environment does not discover them.
