# ADR 0003: A dev-only manual approval option for a solo maintainer

**Date:** 2026-12-16  
**Status:** Proposed — review the risk exception before accepting it.

## Context

[ADR 0002](0002-post-inspection-approval-gate.md) requires independent
human approval after inspection of a real CloudFormation change set. The
repository currently has one maintainer, so enabling self-review prevention
with only that maintainer as a reviewer prevents them from approving a run
they started. GitHub environment protection and AWS IAM are separate controls:
an environment restriction governs the job; IAM limits AWS actions after
authentication. Neither alone proves approval of a particular change set.

The maintainer reports that `dev` and `dev-change-set-approval` allow only
`main`, administrator bypass is disabled, and only the approval environment
requires the maintainer's manual review. Self-review prevention is disabled
on that environment. These are owner-reported settings, not an independent
configuration inspection or an execution test.

The active `protect-main` ruleset was inspected on 2026-12-16: it requires
pull requests and the `validate` and `validate-iam` checks, but requires
zero approving PR reviews. It is not a two-person control. At proposal time the AWS bootstrap
and deployment were unprovisioned. See the [later bootstrap evidence](../aws-readiness.md).

## Options and trade-offs

| Option | Evaluation |
| --- | --- |
| Independent reviewer | Preferred when another authorized person is available. Retain the ADR 0002 design for team and production use. |
| Sole maintainer manually approves after inspection | Proposed for this learning project's dev environment only. Retains a deliberate human pause, but not independent review. |
| Unprotected or automated approval | Rejected. Self-review permission is not permission to auto-approve, bypass the gate or execute immediately after preparation. |

## Proposed decision

Consider a **dev-only, explicitly accepted risk exception** to the independent
human reviewer requirement. No role, policy, workflow or environment setting
is changed by this documentation PR. The current independent-review
requirement continues to block live activation until the exception is
explicitly accepted in a separately reviewed activation plan.

| Control | Solo dev requirement |
| --- | --- |
| Source | Reviewed `main` commit, passing required CI; verify actual branch rules and bypass settings. |
| Preparer | Separate `dev` job and restricted IAM preparer role; no execute permission. |
| Executor | Separate `dev-change-set-approval` job and restricted IAM executor role; no create or pass-role permission. |
| Manual review | Named maintainer, required reviewer, no administrator bypass, no automatic approval. Self-review is allowed only under the accepted dev exception. |
| Production | Out of scope. The solo exception does not apply; independent review remains required. |

### Exact review binding (live design, not implemented)

Retain all of the [real-review manifest invariants](../change-set-approval-gate.md).
Add the repository and environment identifiers and the workflow run attempt to
the canonical manifest. The preparer must finish inspection and publish the
complete reviewed change-set evidence before the protected execution job is
released. A public Actions run must not expose private AWS inventory,
account identifiers, secrets or sensitive change-set content; the trusted
handoff and private inspection channel must be designed and verified first.

The maintainer would inspect the exact changes and explicitly acknowledge
the digest of that request in the GitHub environment approval comment. The
executor would retrieve the actual review history using a read-only GitHub
API request, verify the expected repository/run/environment, approved state,
maintainer identity and exact digest, and then independently re-fetch the
AWS change set before execution. The workflow must never have authority to
submit its own approval. An arbitrary issue comment or artifact flag is not
proof of a GitHub environment approval.

GitHub documents the review history's state, comment, environments and user;
verify its correlation to one fresh run and post-inspection job in a
non-deploying test before relying on it. Do not assume it exposes a unique
approval-event timestamp or run-attempt identifier. Reject missing,
ambiguous, mismatched or stale review evidence. For an initial implementation,
reject reruns; require a fresh run and fresh approval. Revalidate exact AWS
account, region, stack, change-set ID, status, complete resource changes,
source and role before any execution.

### Offline comparison prototype

The [synthetic approval evidence comparison](../approval-evidence.md) tests
the proposed record matching rules with invented GitHub-shaped fixtures.
It is not registered in any workflow, does not contact GitHub or AWS, and
does not establish the provenance or timing of a real approval. The existing
independent-review requirement and activation blockers remain unchanged.

A separately reviewed [GitHub-only diagnostic](../approval-evidence.md#github-only-gate-experiment-manual-no-aws)
can test actual environment waiting and review history for a fictional
request without AWS or OIDC. Its presence does not accept the dev exception
or demonstrate the live gate; record actual positive and negative outcomes
before considering activation.

## Consequences and activation conditions

- The human pause reduces accidental execution but cannot protect against
  compromise of the sole maintainer or deliberate owner changes to settings.
  Separate job identities do not create a second human.
- This proposal does not satisfy a four-eyes or independent-review compliance
  requirement. Restore independent review when another maintainer joins.
- Before any live activation, verify account eligibility and billing controls,
  remaining IAM and provenance checks, main-only environments, actual
  non-deploying gate behavior, artifact privacy, exact approval binding,
  recovery and rollback. Record explicit acceptance of the dev-only residual
  risk separately; do not extend it to prod.
- Keep the blueprint inactive and the running workflows simulation-only.
  If reliable evidence cannot be obtained, remain blocked. Documentation
  review or green CI is not authorization to provision or deploy.

## References

- [GitHub: deployment protection rules](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments)
- [GitHub: workflow run review history](https://docs.github.com/en/rest/actions/workflow-runs#get-the-review-history-for-a-workflow-run)
- [AWS: DescribeChangeSet](https://docs.aws.amazon.com/AWSCloudFormation/latest/APIReference/API_DescribeChangeSet.html)
