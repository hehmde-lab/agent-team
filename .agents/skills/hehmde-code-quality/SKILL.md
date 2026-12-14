---
name: hehmde-code-quality
description: Apply team quality checks when writing or refactoring code, choosing formatters, resolving lint failures or adding tests. For read-only review use hehmde-code-review. Skip prose-only edits.
---

# Change code

1. Follow `hehmde-task-context`. Read the relevant [quality rules](../../../docs/engineering/code-quality.md) from the team checkout and the target's build files. Use `lab verify --plan` in the target root to match checks to changed components.
2. Select the smallest change that places state, validation and side effects with their owner. For a defect first demonstrate the failure. For a new behavior test the expected outcome and a relevant failure. Use `hehmde-security` when access or data handling changes.
3. Use the project's pinned tools. Avoid unrelated formatting or baseline expansion. Run `lab format` only for intended formatting and review its diff. A formatting check must leave source untouched.
4. Check affected behavior while working. For a viewer refactor, for example, exercise an unsaved draft across a refresh, switching items and closing the viewer. A compile check cannot demonstrate draft preservation. Use `hehmde-result-verification` for delivery.
