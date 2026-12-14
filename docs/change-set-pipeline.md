# PR #40 — Protected CloudFormation change-set pipeline blueprint

**Status: design + fail-closed YAML blueprint only (no live AWS deployment).**  
**Target:** `CloudOps-dev` in `eu-north-1`. Production is out of scope.

The example [dev change-set workflow](blueprints/dev-change-set-workflow.yaml)
is deliberately stored **outside** `.github/workflows/`, so GitHub Actions
will not register or run it. Both jobs have unconditional `if: ${{ false }}`
guards and explicit failure steps. **Do not copy or activate the file.**

## Intended pipeline (not implemented)

```mermaid
flowchart TD
    CODE[Reviewed main commit] --> PREP[Prepare job - GitHub dev environment]
    PREP --> VALIDATE[Lint IaC / validate policies and tests]
    VALIDATE --> OIDC[Assume restricted preparer role using OIDC]
    OIDC --> CREATE[Create CloudFormation change set ONLY]
    CREATE --> VIEW[Describe, paginate and archive full change set]
    VIEW --> HUMAN[Human inspects changes and approves exact change set]
    HUMAN --> EXEC[Protected execution job - separate environment and role]
    EXEC --> VERIFY[Execute unchanged approved change set / verify stack]
```

A CloudFormation change set is an AWS-generated proposed set of changes.
Unlike our existing `deployment-preview.json` offline simulation, a real
change set requires authenticated AWS API calls. **CloudFormation does not
modify the application resources until that change set is executed.**
Change-set creation may still have AWS usage implications, so billing approval
is required before any AWS API integration.

## Secure separation of duties

1. **Prepare** — manually triggered on reviewed `main` for `dev` only.
   Authenticate through GitHub OIDC with the `dev` subject, using the
   account's **as-code** preparer role `CloudOps-GitHubDeploy-dev` (not
   provisioned). The offline IAM policies restrict its CloudFormation actions
   to preparing and inspecting change sets for `CloudOps-dev`, with a
   specific CloudFormation execution-role ARN, a `cloudops-dev-*` change-set
   naming condition, and scoped `iam:PassRole`.
   They do not grant direct `CreateStack`, `UpdateStack` or
   `ExecuteChangeSet`. This policy still needs live IAM authorization checks
   before provisioning.
2. **Inspect** — use `DescribeChangeSet` and pagination (and relevant
   CloudFormation read APIs) to capture the complete proposed resource actions,
   replacement risks, stack/change-set ARN, account, region, originating commit
   SHA and template SHA-256. Upload an immutable review artifact where possible.
   Treat artifacts as untrusted until their provenance and checksums are verified.
   A no-change change set needs explicit handling and **must not** be executed.
3. **Approve** — have a human inspect the actual AWS change set **before**
   authorizing execution. Configure an environment named
   `dev-change-set-approval` with branch restrictions and required reviewers
   *if supported by the repository plan*. GitHub metadata showed this repo
   as **public on 2026-12-13**: required reviewers are generally available
   for public repositories even on GitHub Free. However, **no independent
   reviewer or enforced self-review restriction has been verified**.
   Verify the actual environment and bypass settings. Merely writing an `environment:`
   field **does not prove review enforcement**; the future real executor
   must remain disabled until an enforceable review mechanism is verified.
4. **Execute** — a separate role, with trust restricted to
   `repo:iDunklet/cloudops-platform:environment:dev-change-set-approval`,
   is defined in `iam-dev.yaml` as `CloudOps-GitHubExecute-dev` but
   **has not been provisioned**. Its IAM condition limits execution to
   `cloudops-dev-*` change sets on `CloudOps-dev`, **not** to the exact
   reviewed change set. The execution job must check AWS account, region,
   exact change-set ARN, stack, change-set status and template/commit provenance **again**,
   and fail closed if anything differs. Never choose "latest" change set
   based on untrusted inputs. Record final stack status and operation ID.

**PR #44 update:** `infrastructure/bootstrap/iam-dev.yaml` now
defines separate preparer and executor OIDC roles. The preparer has
`CreateChangeSet`/`DescribeChangeSet` and conditional `iam:PassRole`,
but not `ExecuteChangeSet` or direct stack mutations. The executor has
`ExecuteChangeSet` scoped to the dev stack and `cloudops-dev-*` namespace,
but cannot prepare a change set or pass roles. These are **offline definitions**
only. The preparer is also constrained to the same `cloudops-dev-*` namespace.
Verify CloudFormation's exact action, condition-key and dependent
permission behavior in the authorized account before activation.
**A naming restriction is not a human approval mechanism.**

[PR #46](https://github.com/iDunklet/cloudops-platform/pull/46) has merged an
[offline synthetic metadata review contract](https://github.com/iDunklet/cloudops-platform/blob/main/docs/change-set-review-contract.md).
Its checks do not establish AWS provenance, that any change set exists, or human
approval. Do not copy its fictional test fixture into an active workflow.

## HUG-18 — proposed secure approval gate (not active)

The [post-inspection approval design](change-set-approval-gate.md) defines
the exact AWS review manifest, independent human decision, fail-closed status
checks and reinspection before execution. [ADR 0002](adr/0002-post-inspection-approval-gate.md)
records the proposed decision. **The repository's actual GitHub environment
reviewer configuration has not been verified.** Neither this design nor the
synthetic offline validator authorizes an AWS operation.

## Prerequisites before activation

- AWS Support confirms a usable project/account and IAM OIDC availability
  without an unwanted Free-plan upgrade. Billing safeguards are verified.
- Bootstrap permissions and duplicate OIDC provider / IAM role checks are
  reviewed. Never place long-lived AWS access keys in GitHub.
- The GitHub `dev` and `dev-change-set-approval` environments are configured
  with appropriate branch restrictions; required reviewers are verified as
  *available and enforced* for the repository.
- Two distinct restricted roles and their OIDC trust subjects are provisioned
  only after AWS and GitHub account eligibility is confirmed.
  Exact CloudFormation change-set resource ARNs and any necessary
  `iam:PassRole` permissions have been reviewed.
- A secure handoff binds the preparer output to the **exact** execution
  request, commit and template hash. A reviewer can inspect the complete
  proposed changes before approving execution.
- The workflow uses pinned actions, least GitHub permissions, separate
  approvals, safe concurrency, timeouts and explicit failure handling.
- DynamoDB table retention behavior and cleanup costs are understood; follow the [offline retained-resource checklist](runbooks/dev-retained-resources.md) and [incident/rollback runbook](runbooks/dev-incident-response.md) before any real cleanup.
- Only a separate, explicitly authorized PR enables the actual workflow.
  Enabling a role or workflow is **not** an instruction to deploy immediately.

## What's implemented (PR #40 blueprint plus PR #44 IAM roles)

- A checked-in non-active YAML architecture scaffold showing the two jobs,
  manual `dev` trigger, OIDC token scope per job, distinct GitHub
  environments, and fail-closed guards.
- Automated regression tests that assert this blueprint stays inactive and
  cannot silently obtain credentials or deploy infrastructure.
- The dev bootstrap design contains offline preparer/executor IAM role
  definitions and regression tests, without enabling the approval gate.

**No** live `aws cloudformation create-change-set`, describe, execute, AWS
credentials, or CloudFormation stack deployments have been implemented.

## Offline contract validation (separate PR #46)

A strictly [synthetic review contract and Python validator](change-set-review-contract.md) exercise identity, hash and ARN consistency with **no** AWS authentication or live change set. Success is **not** evidence of independent approval and cannot be used to activate the execution blueprint. The account, status and provenance must be verified against actual AWS evidence in a future separately authorized implementation.

## References

- [AWS — Update CloudFormation stacks using change sets](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/using-cfn-updating-stacks-changesets.html)
- [AWS — CloudFormation IAM service authorization](https://docs.aws.amazon.com/service-authorization/latest/reference/list_cloudformation.html)
- [GitHub — Secure use of GitHub Actions](https://docs.github.com/en/actions/reference/security/secure-use)
