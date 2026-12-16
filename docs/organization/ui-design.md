# UI design standards

Use a **minimalist** starting point across Hehmde Lab projects. Make the main content easy to find, the next action easy to predict and the result easy to see. A dense table can be the simplest way to compare many records. A gallery may need little besides the images.

## Design around the task

- Start with the user's goal and realistic content. Choose the structure that serves it. Align values for comparison, group related fields and put actions close to what they affect.
- Establish hierarchy with type, spacing and alignment first. Reuse the project's components and spacing, type and color scales. Give emphasis to the important decision in each group. Let a browsing screen focus on the content.
- Avoid a generic template. A large welcome banner, rows of equal cards, nested panels, status pills, gradients and decorative icons each need a reason to be there. For example, use a badge for a status that changes a decision. Omit it when every item says the same thing.
- Give the product a recognizable detail that belongs to its subject, such as how a map labels places or a reader sets a page of text. If swapping the logo would make the screen fit any product, revisit the content and composition before adding decoration.

These decisions draw on [Nielsen Norman Group's usability heuristics](https://www.nngroup.com/articles/ten-usability-heuristics/) and [Anthropic's account of recurring patterns in generated interfaces](https://claude.com/resources/articles/improving-frontend-design-through-skills).

## Make every word and icon useful

**Remove text that adds no information.** Keep words that help someone choose, act, understand a consequence or recover. Drop slogans, repeated headings, captions that restate a button and instructions that describe obvious gestures. If a control needs a paragraph to explain it, first try a better label, placement or interaction.

For example, replace “Click the button below to create a new list” and “Continue” with **Create list**. Keep a field label visible while typing. Explain who will see a shared item, what deletion does or how to fix an invalid value at the point of decision. See [GOV.UK guidance on interface writing](https://www.gov.uk/service-manual/design/writing-for-user-interfaces).

Use custom icons when they make a product concept easier to recognize or give a familiar symbol a distinctive treatment. Keep common actions recognizable. Match stroke weight, proportions and detail at actual display size. Pair unfamiliar or consequential actions with visible words. An icon alone works for an unmistakable action in context, such as closing a dialog. Give the control an accessible name and hide purely decorative artwork from assistive technology. See [Apple's icon guidance](https://developer.apple.com/design/human-interface-guidelines/icons) and [GOV.UK's guidance on icons and labels](https://design-system.service.gov.uk/styles/images/).

## Project design brief

Keep product-specific decisions in the `## UI design` section of the application's root `README.md`. Link to `README.md#ui-design` from the application's `AGENTS.md`. Use this outline for new briefs. A few concrete examples are enough.

| Include | Question to answer |
| --- | --- |
| Audience and purpose | Who uses this, in what setting, and what should they notice first? |
| Character | What should it feel like? Which specific choices create that feeling? |
| Visual language | How do type, color, density, imagery, icons and motion serve the content? |
| Voice | Which language and terms fit? Give an example of useful copy and something to omit. |
| Example and boundaries | How should a representative screen work on a phone and a larger display? What must stay clear even when simplifying? |

Keep accepted behavior in the project's requirements. Mark proposed visual directions as proposals. If a brief is absent, follow these standards and the existing product patterns. No shared repository edit is needed to customize an application.

## Review the result

1. Walk through the main task without coaching. Can someone identify the content, action and result? Remove a redundant element and check whether a decision became harder.
2. Inspect the affected screen at narrow and wide widths with realistic long labels and relevant empty, loading, error and populated states. Check that controls remain reachable and progress, selection and errors stay apparent.
3. Check keyboard use, visible focus, accessible names, contrast, zoom and touch targets against [WCAG 2.2](https://www.w3.org/WAI/WCAG22/quickref/). Keep meaning available without color or hover alone. Respect reduced motion preferences.
