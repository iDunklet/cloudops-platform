# Engineering handoff

**Checkpoint 2026-12-31.** Start with [AGENTS.md](../../AGENTS.md),
[AI context](README.md) and [current state](CURRENT_STATE.md). Refresh
the branch, open PRs and CI before working.

## What changed

The owner created `CloudOps-IAM-Bootstrap-dev` manually. Review the
[AWS evidence](../aws-readiness.md) before interpreting inventory results.
The four IAM names are now expected to exist. Do not retry bootstrap.
No application deployment or live workflow authentication was verified.

## Next review

Review the broad bootstrap service role separately from the table-scoped
application role. Follow the [roadmap](ROADMAP.md) for authentication
and approval gates. Verify the [identity gate](../oidc-security-design.md#controlled-activation-and-rollback)
before merge. Obtain separate authorization before dispatch.

Reconcile this checkpoint with [PR #48](https://github.com/iDunklet/cloudops-platform/pull/48)
if the runbooks merge later. Keep account identifiers, credentials and
private evidence out of Git.
