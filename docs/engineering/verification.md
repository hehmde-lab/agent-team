# Verification

Use the target repository's checks. Report the revision, what changed, commands run, results, skipped checks and remaining risks. Never publish credentials or sensitive output.

- For behavior changes, exercise the requested outcome and important failure paths. For access changes, test authorized and denied requests.
- For a shared interface, verify the requested inputs against the provider version, effective defaults and actual consumers. Distinguish a local render from a live rollout.
- For documentation changes, resolve links, check commands against the current files and preserve recovery instructions. Validate affected roles and skill references. Confirm a new project can join without adding its name to shared files.
- For publication, review the combined diff, existing edits, remote revision and triggered workflows. Follow the applicable delivery policy and authorization. Publishing source and deploying a release are separate actions.
