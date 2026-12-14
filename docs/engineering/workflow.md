# Engineering workflow

1. Identify the requested repository and revision. Apply its instructions and inspect the existing work. For a review of the latest branch, compare the remote commit with local HEAD first. Preserve local edits. Use a separate checkout or pinned sources when they differ.
2. Start from the requested behavior. Read only the relevant sections, tests and implementation. Check the backlog for a requested story or planning work. Distinguish proposed work from accepted behavior.
3. For a task affecting a shared service, identify the declaration, provider and ownership boundary. Follow [team routing](../../AGENTS.md) and the applicable contract. If the provider is unavailable, complete independent checks and identify any unverified assumptions.
4. Agree on the interface before splitting dependent edits. Give each worker a repository and revision, owned paths, constraints, relevant references and acceptance checks. Assign one writer per path at a time. Parallel investigation can use the same source.
5. Integrate against the current worktree. Check the combined change, record evidence and follow [verification](verification.md). Delegation grants no additional access.

The shared skills are available under [skills](../../.agents/skills/). If a client does not discover them, read the applicable SKILL.md directly. A sibling checkout does not automatically supply instructions or roles.
