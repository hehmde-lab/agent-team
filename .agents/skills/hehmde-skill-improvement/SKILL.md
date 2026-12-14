---
name: hehmde-skill-improvement
description: Revise skills after a repeatable workflow failure, reusable user guidance or a verified improvement. Skip isolated workarounds and application-only rules.
---

# Improve team skills

When the user gives reusable guidance about an agent's work, or a task reveals a verified recurring issue or useful project-specific practice, identify the skill responsible and review its existing instructions and relevant project evidence. Separate explicit user preferences from observations and one-off circumstances. Do not turn an uncertain claim or an isolated workaround into a general rule; investigate first or report the open question.

Make the smallest useful update to the relevant project-owned skill during the same task when the finding applies beyond that task. Preserve the user's intent, project constraints, and existing invocation policy. If the useful guidance is a project-wide invariant rather than a repeatable workflow, update the owning repository’s instructions. Keep provider operations with the provider. Change [organization standards](../../../docs/organization/) only for shared requirements and shared skills only for reusable techniques. Avoid unrelated changes and conflicting instructions.

The shared team skills are maintained in the agent-team repository under `.agents/skills/`. For externally sourced skills, preserve the license, attribution, supporting files and upstream provenance. Prefer a project-owned skill for project-specific context; change a vendored skill only when the correction belongs there and record the modification alongside its source attribution.

Reproduce a reported failure before changing guidance. Add a representative prompt that should trigger the skill and a nearby control that should stay unaffected. For example, test a Compose override alongside a Dockerfile-only edit. Compare the selected skill, commands and actual outcome before and after the change.

In the team checkout run `python -m unittest discover -s tests` to check descriptors, local links and helpers. Run the skill-creator validator when available. A valid descriptor alone gives no evidence of behavior. Report which skill changed, why, and the evidence or user recommendation behind it. If a finding is unverified or a change cannot be made in the current environment, explain the limitation and provide a concrete follow-up instead of claiming it was saved.
