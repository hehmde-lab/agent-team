# Code quality

Keep a change focused. Separate bulk formatting, dependency upgrades and unrelated refactors from behavior changes. Edit sources, preserve generated output and upstream assets, and use the pinned project formatter. Use UTF-8, LF and a final newline for ordinary source files. Preserve meaningful whitespace.

## Evidence and review

- Reproduce a defect with a regression case that fails before the fix. Exercise the expected path and a relevant failure for new behavior. For access changes test both permitted and denied operations.
- Keep state, validation and side effects with their owners. Keep business decisions out of transport and presentation code. Extract concrete responsibilities. Explain objections by their effect on behavior, complexity or maintenance. Treat personal style preferences as suggestions.
- Use narrow lint suppressions with an inline reason. Adopt existing code through a separate mechanical change or a measured baseline. Reject new violations and avoid expanding the baseline to hide regressions.
- Change existing documentation only when a user, operator or consumer would otherwise follow incorrect instructions. Prefer a test for subtle behavior. No routine task summaries or decision records are needed.

## Technology defaults

| Scope | Defaults |
| --- | --- |
| Java 21 and Gradle | Use the pinned wrapper and Spotless with google-java-format in AOSP mode. Include `spotlessCheck` in `check`. Run JUnit and build the artifact. Exercise Flyway changes on PostgreSQL. |
| React and TypeScript | Use Prettier with two spaces, single quotes, semicolons and a 100-column target. Check strict types, ESLint, Hooks rules, behavior and the production build. |
| Python | Use Ruff format with four spaces, Ruff check and the project's tests. |
| Shell | Use shfmt with the script dialect and two spaces, ShellCheck and applicable script tests. |
| Helm and Actions | Preserve template whitespace. Lint and render representative values, check expected resources and rejected inputs. Use actionlint for workflows. |
| Agents and skills | Check TOML, frontmatter, local references and helpers. Exercise explicit and implicit requests plus nearby requests that should skip the skill. |

Keep formatter settings in tool configuration and editor defaults in the repository's `.editorconfig`. Use [verification](verification.md) to inspect applicable checks and identify coverage gaps.

## React boundaries

The shell owns providers, session setup, navigation and screen composition. Pages assemble features. Keep feature UI, behavior, API calls, tests and styles together. Reserve global styles for tokens, resets and shared layout. Keep state at its narrowest useful owner and extract hooks around specific behaviors.

- Allow the application to import features and features to import shared code. Access another feature through a small public entry point. Block cycles, shared imports of features, cross-feature internal imports, direct feature API calls in the shell and new feature components defined there.
- Warn above 300 nonblank, noncomment lines per production TSX file or 150 per component. Exclude generated code. Review ownership and testability before splitting. Moving a whole screen into a single catch-all hook changes neither.
- Exercise loading, empty, successful and failed states where relevant. Check drafts across refreshes and cache isolation across sessions. Use a browser for affected layout and keyboard flows.
