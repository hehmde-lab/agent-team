# Verification

Run `lab verify` locally when the work is ready for delivery, before pushing. Use focused checks during development. Keep verification out of Git hooks and GitHub Actions.

From a trusted `agent-team` checkout, run `python -m pip install ./tools` in a Python 3.11+ virtual environment. For infrastructure checks on Linux x86-64, `bash tools/install-infra.sh` installs the [pinned clients](../../tools/install-infra.sh) in `~/.local/bin`. Include that directory on `PATH`. Set `LAB_PLATFORM_ROOT` to the matching provider checkout if it is outside the default sibling path.

Install component dependencies using the target's instructions. Review scripts before running checks on untrusted code. Run these commands from the root of each target repository.

| Command | Purpose |
| --- | --- |
| `lab verify --plan` | Compare detected components, profiles and checks with the build files and declared services. Inspect prerequisites before running checks. |
| `lab verify --changed --base REF` | Get partial feedback during development. Choose an available base from before the change. An already advanced remote branch can hide changes. Use full verification for ambiguous scope. |
| `lab verify` | Run the applicable delivery checks without reformatting source. Add `--json` for structured results. |
| `lab lint`, `lab test`, `lab build` | Run an individual stage while developing. |
| `lab format` | Explicitly apply formatting. Inspect the diff and rerun verification. |

For each Go module, install the toolchain specified in `go.mod`. Verification checks formatting with `gofmt -l` and runs `go vet`, `go test` and `go build` with `-mod=readonly`. For embedded JavaScript outside npm projects, install Node.js with ES module support and provide at least one `test.mjs` or `*.test.mjs` in the module. Verification runs `node --check` on each `.js` and `.mjs` file and executes the suite with `node --test`.

For Compose, compare the selected files with the documented launch command. Set `COMPOSE_FILE` for a custom root file set. Validating the base with example inputs does not cover an absent local override or prove the services start.

Use the [quality rules](code-quality.md) and target's own checks to cover behavior the runner cannot infer. Missing required tooling, tests or components block a complete pass. A failed check needs investigation. Distinguish inapplicable checks from omissions. Resolve blocking findings before publication.

- **Behavior** — Test the requested outcome and important failure paths. Include access denials where relevant. Verify both sides of a shared interface against actual consumers and the provider version. A local render cannot establish live enforcement.
- **Documentation** — Check links and commands against current sources, preserve recovery instructions and validate affected roles and skills. Confirm a new application can join without editing shared definitions.
- **Delivery** — Review the combined diff, existing edits and remote revision. Inspect changed paths against workflow triggers and job conditions, including package writes. Follow [routing and independent review requirements](../../AGENTS.md). Verification does not grant permission to publish, deploy or run live checks.

Report the revision, changes, working directory, exact commands, results by component, skipped or blocked checks and residual risks. Keep credentials and sensitive output private.

## Replaying skill prompts

Give a fresh session the [instructions](../../evals/skills/instructions.txt), [prompts](../../evals/skills/prompts.json) and the selected revision's guidance only. Save the returned JSON outside the repository. Run `python evals/skills/score.py /path/to/answers.json` and inspect the plans for incorrect advice. Repeat with the same prompts on the previous revision. This measures planning and skill selection. Test command behavior separately.
