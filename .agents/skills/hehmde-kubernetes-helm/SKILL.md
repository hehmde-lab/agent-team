---
name: hehmde-kubernetes-helm
description: Change or diagnose Kubernetes and Helm configuration for applications and Home Platform, including their shared routing, credentials, and storage contracts.
---

# Kubernetes and Helm for Hehmde Lab

Use [task context](../hehmde-task-context/SKILL.md) in the team checkout to identify the target, applicable contract and provider runbooks. Inspect actual charts and values. Flag any disagreement with the documentation. For the shared platform, use the [application chart](https://github.com/hehmde-lab/home-platform/blob/main/docs/application-chart.md) and [example values](https://github.com/hehmde-lab/home-platform/blob/main/docs/examples/application-values.yaml) with the [organization contract](../../../docs/organization/platform-contract.md).

Keep service values concise: prefer suitable chart or Kubernetes defaults over redundant settings, retaining explicit values when needed for behavior, compatibility, or clarity. Compare rendered manifests, including environment overrides, when removing settings.

For applications on the shared platform, keep the application deployment configuration together in `platform-values.yaml`; prefer explicit scalar deployment inputs for environment-specific details over introducing another checked-in values file. Verify both the active deployment and alternate routing modes when changing defaults.

For chart changes check namespaces, Secret and ConfigMap references, service endpoints, resource requests, probes, network policies, image architecture compatibility and persistent volume ownership as applicable. Retain stateful volumes, avoid platform administrator credentials in workloads, and keep actual secrets out of Helm values and output. Keep private storage isolated and use its supported APIs.

Preserve the declared UI, API and media routes. For signed media, remove only the configured external prefix and preserve host, query, method and body. Coordinate and document changes to either side of the contract.

When local and Tailscale ingress coexist, preserve both routes and verify media is signed for each configured request origin; never trust an arbitrary forwarded host when choosing an origin.

When transferring resources between Helm releases, rehearse the complete old-to-new upgrade sequence, not only takeover. Helm v4 deleted transferred resources when the adopting chart removed the live `helm.sh/resource-policy: keep` annotation before the old release dropped them, even though the old stored manifest contained it. Keep the live annotation through the old release upgrade, verify resource existence and ownership, and remove it only afterward; retain a tested recovery path.

Use `helm lint` and `helm template` on each affected chart with relevant non-secret values when available; inspect rendered resources without exposing secrets. Validate any changed Kind override as well. Report actual commands and limitations; rendering alone does not establish cluster behavior. For live rollout use the existing deployment runbook and the task's authorization, with an appropriate recovery path.

References: https://helm.sh/docs/chart_template_guide/debugging/ and https://kubernetes.io/docs/concepts/configuration/overview/.
