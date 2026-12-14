---
name: hehmde-result-verification
description: Verify a completed engineering change against its acceptance criteria, assess evidence before delivery or check what a push would trigger. Skip unrelated design planning.
---

# Verify and report results

Follow the [verification guide](../../../docs/engineering/verification.md) from the team checkout. In each affected repository inspect `lab verify --plan` and compare the plan with actual components. Use focused checks while editing, then run `lab verify` locally before delivery. `lab verify --changed` is partial. If the runner, a required tool or a dependency is missing, report the blocked check and run independent checks that remain possible. Never substitute a pass for missing coverage.

Check the requested behavior and important failure paths. A successful build cannot establish keyboard interaction, draft preservation or authorization. Check both sides of shared interfaces. For documentation verify links and commands against current sources. Keep credentials and personal data out of evidence.

Before publishing, compare the full change with the intended remote revision. Inspect branch and path filters, job conditions, reusable workflows and permissions. Even a chart README under a broad Helm path can trigger package publication. Report triggered effects separately and follow the applicable delivery authority.

Report per repository and component the revision, paths, working directory, exact commands, outcomes, skipped or blocked checks and remaining risk. Distinguish local checks, independent review, publication and live deployment.
