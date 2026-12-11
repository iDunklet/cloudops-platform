# Engineering rules

- Inspect relevant files and PRs before proposing changes; distinguish implemented, proposed, tested and deployed.
- Keep changes modular, scoped and consistent with existing conventions. Prefer meaningful commits and reviewable PRs.
- Apply least privilege, fail-closed validation, pinned dependencies and environment separation.
- Keep AWS simulation-only until account readiness, billing safeguards, exact change-set approval binding and independent approval enforcement are verified and activation is explicitly authorized.
- Run python -m scripts.check for code changes; report actual results or inability to run. Review documentation links for docs-only changes and inspect CI before merge.
- Never store credentials, tokens, private account details or private chat transcripts. This repository is public.
- Definition of done: scoped diff, relevant validation, documented risks and rollback, updated context where affected, human review before merge.
