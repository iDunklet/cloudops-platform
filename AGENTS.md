# Agent instructions — CloudOps Platform

These instructions apply to coding agents working in this repository. Read [AI context](docs/ai-context/README.md) and [CONTRIBUTING.md](CONTRIBUTING.md) before significant changes.

1. **Verify first.** Inspect the relevant files, target branch, open pull requests and CI evidence. Prefer current source and observed checks over Markdown snapshots and chat history. Mark unverified claims as unverified.
2. **Respect boundaries.** Keep infrastructure in `infrastructure/`, shared Python settings in `scripts/shared/`, specialized IAM validation in `scripts/iam_checks/`, and tests in `tests/`. Follow [architecture](docs/architecture.md).
3. **Make scoped changes.** Prefer modular, readable implementations, regression tests and small reviewable PRs. Avoid unrelated refactors.
4. **Validate.** For code changes, run `python -m scripts.check` when possible and inspect relevant GitHub Actions results. Report what did and did not run. For documentation changes, review links, consistency and sensitive data exposure.
5. **Protect deployment.** CI is simulation-only. Never activate AWS federation, deploy resources, relax IAM, merge a PR or alter account settings without separate explicit authorization and verified approval/cost safeguards. Consult [engineering rules](docs/ai-context/ENGINEERING_RULES.md).
6. **Keep context fresh.** Update affected documents when a meaningful engineering milestone changes; do not rewrite transient chat notes into the repository. No secrets or private chat transcripts.
7. **Communicate evidence.** Summarize changed files, validation, remaining risks, rollback and decisions requiring maintainer approval.

The optional [LLM Council](docs/ai-context/LLM_COUNCIL.md) is a review framework, not independent validation or deployment authorization.
