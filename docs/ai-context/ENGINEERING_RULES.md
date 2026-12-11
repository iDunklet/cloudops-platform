# Engineering rules

## Implementation and evidence

- Check source, default branch, affected PRs and actual CI before proposing changes. Clearly distinguish **defined**, **tested**, **merged**, **configured in AWS** and **deployed**.
- Keep changes narrow and modular, preserving existing conventions and dependencies. Prefer meaningful commits; use squash merge when a PR contains many intermediate commits.
- Put tests next to their domain under `tests/`; do not weaken checks to obtain a green CI result.
- For code changes, run `python -m scripts.check` where available; report real output and any unrun checks. For documentation, check references, links, clarity and information exposure.
- PR review should state changed behavior, validation evidence, security/cost impact, rollback and next approval step.

## Security and cost

- Enforce least privilege, fail-closed validations, environment separation and reviewed dependencies.
- **Simulation-only until separately authorized.** Before any live AWS change: verify account readiness, billing controls, independent approval enforcement, change-set identity/digest binding and IAM assumptions. Proposed policies are not deployed roles.
- Do not use shared secrets, long-lived AWS credentials or hard-coded account identities. Never store tokens, passwords, customer details or private chat transcripts in public Markdown.
- A simulated LLM Council verdict cannot override required human review or any enforced deployment gate.

## Documentation maintenance

- Update affected [AI context](README.md) documents at significant milestones; date snapshots and cite relevant PR/CI evidence. Never silently turn a proposal into a factual deployment claim.
- Use [ADRs](../adr/README.md) for consequential decisions, not ordinary edits. Refer to canonical documents rather than duplicating their contents.
- Keep ChatGPT preferences in ChatGPT project instructions, not shared repository agent rules.
