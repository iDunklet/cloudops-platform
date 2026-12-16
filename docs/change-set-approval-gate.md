# HUG-18 — Post-inspection approval gate

**Status: proposed design only.** No GitHub environment settings, IAM roles,
AWS calls, deployment workflows or cloud resources are changed by this PR.
**Target:** `CloudOps-dev` in `eu-north-1`. Production is excluded.

## Solo-maintainer design update (2026-12-16)

The original independent-review design below remains the governing safety
requirement. [ADR 0003](adr/0003-solo-maintainer-dev-approval.md) proposes
a narrowly scoped, dev-only manual approval option for a single maintainer,
with an explicit residual-risk acceptance and exact reviewed-manifest
binding. It is not an implemented approval mechanism or an activation
decision. The maintainer reports the intended settings are configured, but
independence is absent and actual gate behavior is untested. Follow the
[AWS readiness checklist](aws-readiness.md) for updated preflight evidence.

## Evidence at the design checkpoint (2026-12-13)

| Component | Verified | Missing |
| --- | --- | --- |
| Merged [PR #44](https://github.com/iDunklet/cloudops-platform/pull/44) | Separate offline dev IAM preparer/executor definitions and tests | IAM policies have **not** been provisioned or tested against an AWS account |
| Merged [PR #46](https://github.com/iDunklet/cloudops-platform/pull/46) | Synthetic offline metadata consistency validation | No AWS provenance, real approval or change-set execution |
| [Blueprint](blueprints/dev-change-set-workflow.yaml) | Outside `.github/workflows/`, both jobs unconditionally disabled | No actual prepare/execute implementation |
| GitHub | Repository **public** at review time; required reviewers supported on public repositories in GitHub Free | **Actual environment protection settings unverified**: the connected GitHub tool could not retrieve environment configuration |
| AWS Free Plan | Support confirmed a closed-project retention period | Reopening/renaming, IAM availability, balance and cost safeguards still unconfirmed |

## Proposed sequence — not implemented

1. **Prepare on trusted main.** Validate CI on an immutable reviewed `main`
   commit. A future OIDC preparer job must verify AWS account and region, use
   only `CloudOps-GitHubDeploy-dev`, specify the approved CloudFormation
   execution role, and create one uniquely named `cloudops-dev-*` change set.
2. **Inspect real change set.** Call AWS `DescribeChangeSet` for the *exact*
   ChangeSetId/ARN, collect **all pages** of the proposed `Changes`, inspect
   replacements, parameters, capabilities, template provenance, stack identity
   and status. Reconcile expected `CloudOps-dev`, `eu-north-1` and account
   identity with independently obtained AWS evidence. A failed, no-change,
   stale or incomplete change set is **NO-GO**. First-time stack creation may
   have different StackId behavior and must be explicitly tested before use.
3. **Publish an immutable review request.** Capture the reviewed input,
   full list/digest of changes and an exact versioned manifest of fields below.
   Derive a canonical SHA-256 digest of the *entire* review request. Bind
   that manifest to a GitHub run ID, source commit, expected environment and
   the actual AWS ChangeSetId. Show human-readable changes **before** approval.
4. **Enforce independent human review.** A separate execution job should
   start only after an eligible independent reviewer confirms the *exact
   manifest digest*. Configure `dev-change-set-approval` with required
   reviewers, prevent self-review, restrict deployments to protected `main`,
   disable bypass where supported, and ensure the initiator cannot modify
   reviewer policy. **These settings are NOT currently verified or enabled.**
5. **Revalidate after approval.** The executor must authenticate using only
   its distinct approved environment/role, load expected values through a
   trusted immutable handoff, fetch the exact ChangeSetId from AWS again,
   compare account, region, StackId/name, template/source hash, role, status,
   every page of changes and the approved manifest digest. Require
   `Status = CREATE_COMPLETE` and `ExecutionStatus = AVAILABLE`. Reject
   any altered, already-executed, no-change or substituted change set. Never
   select by a prefix, a free-form input or "latest".
6. **Execute and observe (future authorized PR only).** Only a separately
   approved live implementation may execute this verified change set. Record
   reviewer identity, approval event, run/commit IDs, manifest digest,
   exact ARN, stack events and final result. Define cleanup and rollback
   before provisioning; DynamoDB's `Retain` may preserve billable resources.

### Proposed real-review manifest (not an executable schema)

| Field | Authoritative source / required invariant |
| --- | --- |
| `repository`, `workflow_ref`, `run_id`, `commit_sha` | Trusted GitHub run + protected reviewed `main` SHA |
| `environment`, `region`, `account_id` | Dev only, `eu-north-1`, AWS identity checked independently |
| `stack_name`, `stack_id` | `CloudOps-dev`, AWS StackId where available; initial-stack case reviewed separately |
| `change_set_id`, `change_set_name` | Exact AWS-generated identifier/ARN plus allowed dev namespace |
| `template_sha256`, `template_source` | Byte hash of reviewed source and immutable source supplied to AWS; avoid confusing processed template representation with source bytes |
| `execution_role_arn`, `parameters`, `capabilities` | Exact intended CloudFormation inputs, not attacker-controlled defaults |
| `change_set_status`, `execution_status` | AWS `CREATE_COMPLETE`, `AVAILABLE` immediately before action |
| `changes_digest`, `change_count`, `pagination_complete` | Canonical digest/count of **all** proposed resource changes including replacements |
| `manifest_digest`, `reviewed_digest` | Cryptographic link to exact reviewed manifest, verified through a trusted channel |
| `reviewer`, `approval_event_id` | Independent, verifiable GitHub deployment approval event after inspection |

**Trust boundary:** a ZIP artifact checksum, a JSON `approved` flag,
an issue comment, an environment name or a change-set name prefix is not
proof that a *particular* AWS change set was reviewed. A malicious producer
may change a payload and recompute its checksum. The future implementation
must identify trusted sources for both the manifest and reviewer decision;
no API or artifact alone establishes this. Re-fetch the AWS data just before
execution to reduce, though not eliminate, time-of-check/time-of-use risk.

## Original independent GitHub approval configuration — presently BLOCKED

GitHub documents required reviewers for **public** repositories, including
GitHub Free, and optional **Prevent self-review**. But we could not read this
repository's deployment environment rules through the connected GitHub access.
**Do not claim the gate is active.** The maintainer must verify and record
dated evidence from **Settings → Environments → dev-change-set-approval**:

- Required reviewer(s) are actually configured; a **distinct trusted human**
  can approve. Multiple listed reviewers do not necessarily imply multiple
  signatures; verify the effective quorum.
- Prevent self-review is enabled; **protected main only** is permitted;
  bypass permissions are disabled/restricted; workflow and environment
  maintainers cannot silently weaken those controls.
- The real job's `environment` gate prevents issuing the executor's OIDC
  token **until after** approval, and the approval happens after the
  preparer has published the actual reviewed manifest.
- If an independent human reviewer is unavailable, the verdict is **BLOCK**.
  A solo manual-approval exception is proposed in ADR 0003, but is not
  accepted or implemented by this design. A controlled **non-deploying** gate test
  requires its own separate authorization and is not part of this PR.

The separately scoped [GitHub-only approval experiment](approval-evidence.md#github-only-gate-experiment-manual-no-aws)
is the only diagnostic workflow permitted to reference the approval
environment. It reads actual GitHub review history for synthetic data, with
no AWS or OIDC. This does not activate the live deployment gate or accept
the solo-maintainer risk exception.

## Threats and fail-closed behavior

| Risk | Required response |
| --- | --- |
| Human asked to approve before seeing real AWS changes | **BLOCK** until inspection complete |
| Wrong AWS account, region, stack, change set ID or execution role | **BLOCK** without broadening IAM |
| Artifact changed, same hash recomputed, or approval digest mismatch | **BLOCK**, compare trusted expectations |
| Missing pages or replacement details in `DescribeChangeSet` | **BLOCK**, require complete canonical review |
| No-change, failed, already executed or expired change set | **BLOCK**, do not execute |
| Unexpected branch, policy bypass or self-review | **BLOCK**, independent gate required |
| State changes between approval, reinspection and execution | **BLOCK** on mismatch; exact identifier and immediate recheck |
| Initial stack ID does not match intended behavior | **BLOCK** until verified in the target account |

## Explicit activation checklist (none completed by this PR)

- [ ] Free Plan and AWS project/region available; costs, billing alerts and
      retained-resource cleanup reviewed (Linear HUG-16).
- [ ] IAM role permissions, CloudFormation condition/dependent permissions,
      first-stack creation and OIDC trust actually validated in target account.
- [ ] Independent GitHub reviewer, self-review prevention, protected branch
      and bypass policy verified in real environment configuration.
- [ ] Trusted, immutable **after-inspection** manifest/reviewer binding tested.
- [ ] Full AWS change-set pagination and substitution/failure cases validated.
- [ ] Executor independently rechecks real AWS data and fails closed before action.
- [ ] An authorized separate activation PR, explicit human deployment approval,
      recovery plan and cost controls are available.

**Until then: existing workflows are simulation-only and the blueprint
remains unregistered and disabled.**

## Primary references

- [GitHub: managing environments](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments)
- [GitHub: reviewing deployments](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/review-deployments)
- [AWS: DescribeChangeSet](https://docs.aws.amazon.com/AWSCloudFormation/latest/APIReference/API_DescribeChangeSet.html)
