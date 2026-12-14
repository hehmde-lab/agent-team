# Documentation ownership

| When a change affects | Update |
| --- | --- |
| Reusable methods for any project | The relevant shared skill or agent profile |
| Organization-wide architecture, responsibilities, onboarding, security or publishing | The corresponding [organization guide](../organization/) |
| A provider's implementation, defaults, examples or operations | The provider repository |
| A product, business rule, local test, exception or backlog item | The application repository |

Start a new project with the [optional template](../../templates/AGENTS.md). Keep local instructions brief. Include essential constraints, a task map and checks that work from a clean checkout. Link directly to relevant sections. Record implemented and planned behavior separately.

Keep one authoritative description per decision. Standard infrastructure requests belong in the application's values. Link to shared rules instead of copying them. A change to one app's requirements does not require editing agent definitions or shared standards. For a change to the shared interface, check both the provider and affected consumers and document compatibility or migration steps.
