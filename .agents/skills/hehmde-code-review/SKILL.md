---
name: hehmde-code-review
description: Review a requested code change or independently examine the combined diff for permissions, migrations or release ownership. Skip routine implementation and style-only formatting requests.
---

# Review a change

Read the request, base and target revisions, applicable instructions and available evidence. Check the combined diff, including new files and affected callers. Flag missing inputs and changed revisions before relying on prior results. Keep the worktree unchanged.

- Trace at least one realistic success and failure path for the changed behavior. Check ownership of state, side effects, compatibility and the tests that should catch regressions. Apply the [quality rules](../../../docs/engineering/code-quality.md) from the team checkout.
- For permission changes compare allowed and denied access, including another account's data. For migrations check existing data and recovery. For release ownership inspect workflow triggers, privileges and effects of partial publication. Use `hehmde-security` where relevant.
- Order findings by impact. Give a precise path and line, scenario, observed or predicted failure, impact and a check that demonstrates it. Separate suggestions and assumptions from actionable issues. If none remain, say so and report untested paths.

Independent review requires a separate reviewer who did not implement the change. Describe a self-check honestly. Never publish, edit the submitted work or exercise live systems as part of this review.
