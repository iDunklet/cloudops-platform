# Near-term priorities

The [root README roadmap](../../README.md#roadmap) is the canonical **long-term** roadmap. This document records **next review gates**, not an independent feature checklist.

1. Review and merge only after verifying actual checks and risks for [PR #44](https://github.com/iDunklet/cloudops-platform/pull/44), which remains separate from the AI-context work.
2. Review [PR #45](https://github.com/iDunklet/cloudops-platform/pull/45) and configure minimal ChatGPT project instructions from [setup](CHATGPT_PROJECT_SETUP.md). Do not assume project attachments synchronize with GitHub.
3. Review the [offline change-set contract](../change-set-review-contract.md) proposed in PR #46; its tests cannot authenticate AWS data or grant approval.
4. Resolve AWS readiness, approval enforcement and billing safeguards; independently verify the deployment design against actual platform capabilities.
5. Only then propose a separately authorized dev activation PR with exact change-set binding, preflight checks and rollback plan.
6. After real deployment is authorized, add deployment verification, operational telemetry and incident/rollback exercises. Consider read-only AI operations tooling later.

**Important:** this is a dated planning snapshot, not evidence of completed PRs or permission to deploy.
