# Current state — dated GitHub checkpoint

**Verified:** 2026-12-13; `main` commit
`b956d0d38545d9168d889aad6eaf00ae995c4d66`.
**Not live status.** Recheck GitHub and AWS evidence for the next task.

| Area | Evidence and status |
| --- | --- |
| [PR #44](https://github.com/iDunklet/cloudops-platform/pull/44) | **Merged** — dev IAM preparer/executor definitions, offline only; latest PR CI completed successfully with 133 Python tests. |
| [PR #45](https://github.com/iDunklet/cloudops-platform/pull/45) | **Merged** — AI context and optional simulated LLM Council. |
| [PR #46](https://github.com/iDunklet/cloudops-platform/pull/46) | **Merged** — synthetic review metadata consistency only; not AWS provenance or approval. |
| [PR #47](https://github.com/iDunklet/cloudops-platform/pull/47) | **Merged** — HUG-18 security design and tests protecting the current simulation-only workflow; actual approval settings unverified. |
| Workflows | CloudFormation validation, IAM checks and simulation-only deploy preview; inactive change-set blueprint remains outside `.github/workflows/`. |
| GitHub | Repository **public**; actual `dev-change-set-approval` reviewer, self-review and bypass settings **unverified**. |
| AWS | No verified CloudFormation stack, IAM OIDC provisioning or live deployment. Support information about project closure does not confirm Free Plan reopening and rename eligibility. |

## Blockers to activation

- HUG-16: AWS Free Plan/reopening, costs, region and IAM availability.
- HUG-18: independently enforced GitHub reviewers and exact **real AWS**
  change-set provenance/approval binding; see [design](../change-set-approval-gate.md).
- HUG-10: actual account IAM validation, explicit authorized deployment
  change and rollback/cost controls.

**Near term:** review [HUG-19 offline incident/retention runbooks](../runbooks/README.md), then request evidence of actual GitHub reviewer enforcement and AWS Free Plan availability before any live design activation.
A merge or green CI is not evidence that AWS was modified.
