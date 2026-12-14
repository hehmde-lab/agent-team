---
name: hehmde-skill-improvement
description: Improve Hehmde Lab agent skills in response to user feedback or verified findings from completed work.
---

# Improve team skills

When the user gives reusable guidance about an agent's work, or a task reveals a verified recurring issue or useful project-specific practice, identify the skill responsible and review its existing instructions and relevant project evidence. Separate explicit user preferences from observations and one-off circumstances. Do not turn an uncertain claim or an isolated workaround into a general rule; investigate first or report the open question.

Make the smallest useful update to the relevant project-owned skill during the same task when the finding applies beyond that task. Preserve the user's intent, project constraints, and existing invocation policy. If the useful guidance is a project-wide invariant rather than a repeatable workflow, update the owning repository’s instructions. Keep provider operations with the provider. Change [organization standards](../../../docs/organization/) only for shared requirements and shared skills only for reusable techniques. Avoid unrelated changes and conflicting instructions.

The shared team skills are maintained in the agent-team repository under `.agents/skills/`. For externally sourced skills, preserve the license, attribution, supporting files and upstream provenance. Prefer a project-owned skill for project-specific context; change a vendored skill only when the correction belongs there and record the modification alongside its source attribution.

Validate changed skills with the available skill-creator validator and check affected references or scripts. Report which skill changed, why, and the evidence or user recommendation behind it. If a finding is unverified or a change cannot be made in the current environment, explain the limitation and provide a concrete follow-up instead of claiming it was saved.
