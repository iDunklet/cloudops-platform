# Near-term priorities — checkpoint 2026-12-13

The [root README roadmap](../../README.md#roadmap) is the canonical
**long-term** roadmap. Verify PRs, Linear status and actual CI again before
using this dated checkpoint.

## Merged code and documentation

- [PR #44](https://github.com/iDunklet/cloudops-platform/pull/44)
  **merged**: dev preparer/executor IAM roles defined offline; no AWS
  provisioning.
- [PR #45](https://github.com/iDunklet/cloudops-platform/pull/45)
  **merged**: versioned AI project context and simulated council.
- [PR #46](https://github.com/iDunklet/cloudops-platform/pull/46)
  **merged**: synthetic offline change-set review contract. It does not
  provide AWS provenance, a genuine approval or deployment.
- [PR #47](https://github.com/iDunklet/cloudops-platform/pull/47)
  **merged**: HUG-18 post-inspection approval design and offline workflow guards.
  The actual independent GitHub review configuration remains unverified.

## Next review gates

1. **HUG-18** — the [independent approval design](../change-set-approval-gate.md)
   is merged as documentation, but actual GitHub required reviewers,
   self-review prevention and trusted after-inspection approval binding
   remain **unverified blockers** to real deployment.
2. **HUG-19** — review the proposed [offline incident and cleanup runbooks](../runbooks/README.md).
   This is a preparatory tabletop/operational guide, not AWS-tested recovery.
3. **HUG-16** — AWS Support must clarify project reopening, ability to
   retain the Free Plan, naming and charges before any cloud changes.
4. **HUG-10** — only after AWS account readiness, billing safeguards,
   independent approval, IAM validation and **explicit authorization**,
   prepare a separate, dev-only activation PR.
5. After real deployment is verified, build CloudWatch observability,
   recovery exercises and portfolio evidence; defer read-only AI operations
   tooling until the operational foundation exists.

**No green CI result is proof of deployment or authorization.**
