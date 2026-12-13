# AWS Bootstrap and Cost-Safe Development Deployment Design

**Issue:** HUG-9  
**Repository:** `iDunklet/cloudops-platform`  
**Target region:** `eu-north-1`  
**Status:** Historical HUG-9 design; no AWS resources are provisioned.

> **Update (2026-12-13):** The dev IAM bootstrap design includes separate preparer/executor IAM definitions, tests and a shared `cloudops-dev-*` change-set naming restriction. These are **offline definitions, not provisioned resources**. The older permission descriptions below remain a historical baseline. See [current change-set architecture](change-set-pipeline.md) and [bootstrap README](../infrastructure/bootstrap/README.md). AWS Free Plan eligibility, independent approval and costs still need verification.

## 1. Goal and boundaries

Design the minimum secure path from a reviewed GitHub Actions workflow to a controlled CloudFormation deployment of the development DynamoDB table. Preserve the existing simulation workflow until an explicitly authorized deployment implementation is reviewed and approved.

**Out of scope for HUG-9:** AWS CLI bootstrap commands, actual IAM role creation, AWS credentials, enabling a real deployment workflow, production deployments, and changes to existing IAM permissions.

## 2. Current implementation (verified against `main`)

- `infrastructure/template.yaml` defines `TasksTable`, named `CloudOpsTasks-${Environment}`, with `PAY_PER_REQUEST`, `DeletionPolicy: Retain`, and `UpdateReplacePolicy: Retain`.
- `infrastructure/iam/github-deployment/github-dev-trust-policy.json` trusts GitHub OIDC for the `dev` environment and a specific repository.
- `infrastructure/iam/github-deployment/github-dev-deployment-permissions.json` permits a limited set of stack operations and `iam:PassRole` to a designated CloudFormation execution role.
- `infrastructure/iam/cloudformation-execution/cloudformation-dev-execution-permissions.json` scopes DynamoDB table management to the development table.
- `.github/workflows/deploy-infrastructure.yaml` generates a JSON plan, validates infrastructure and IAM, runs tests, and uploads an artifact. Its mode remains **simulation-only**.
- `scripts/iam_checks/config.py` and the checked-in IAM JSON policies use **`123456789012` as a placeholder account ID**. This must be replaced with a verified AWS account ID and validated before any real provisioning. Avoid committing account credentials or secrets.

## 3. Proposed trust and authorization design

1. A developer merges reviewed code into the protected `main` branch.
2. A manually initiated GitHub Actions job targets the `dev` GitHub Environment, with branch restrictions and required reviewers configured before real deployment.
3. GitHub requests an OIDC token for `https://token.actions.githubusercontent.com` with audience `sts.amazonaws.com`.
4. AWS STS permits role assumption only when the identity matches the repository and `dev` environment conditions in the deployment role trust policy. Restrict additional claims and permissions as supported, and review the exact trust policy prior to provisioning.
5. The assumed development deployment role can prepare and inspect a CloudFormation change set for the named development stack and pass only the designated CloudFormation execution role.
6. A human reviews the proposed change set and approves execution using a separately controlled approval mechanism. A GitHub Environment approval occurs *before* the protected job starts; if approval must occur *after* viewing the change set, split preparation and execution into separate approved jobs/workflows.
7. CloudFormation assumes its restricted execution role to operate on the development table.
8. The workflow verifies final stack status and records an auditable summary.

**Least-privilege review required:** The existing deployment permission JSON does *not* yet include `cloudformation:CreateChangeSet`, `cloudformation:DescribeChangeSet`, or `cloudformation:ExecuteChangeSet`. Additional narrowly scoped read and status permissions may also be necessary. Design and test exact resource scopes before enabling these operations in HUG-10; do not broaden to `*` indiscriminately.

## 4. Bootstrap prerequisites (manual verification checklist)

- [ ] Select an AWS account dedicated to experimentation, ideally separate from production accounts.
- [ ] Confirm the actual 12-digit AWS account ID, account owner, and authorized billing administrator.
- [ ] Confirm `eu-north-1` as the deployment region.
- [ ] Verify billing visibility and cost controls *before* any resource creation.
- [ ] Confirm the GitHub `dev` Environment has appropriate protection and branch restrictions.
- [ ] Review the existing OIDC trust policy and ensure the `sub` value matches the intended job environment.
- [ ] Review and test exact CloudFormation and DynamoDB IAM permissions, including change-set operations.
- [ ] Separate the bootstrap administrator's privileges from the long-lived deployment permissions; no AWS access keys in GitHub secrets.
- [ ] Require explicit project-owner approval before executing any AWS provisioning action.

## 5. Cost controls

- Retain the current **no-AWS-deployment** default until budget controls are verified.
- Have the account's billing administrator review available AWS account spending limits and/or configure a small monthly AWS Budget with email alerts and an agreed spending threshold.
- Budget notifications are **not a hard stop**; charges can occur before an alert arrives. Spending-limit availability and enforcement depend on account eligibility and configuration.
- Prefer a single development DynamoDB table with on-demand billing; avoid unnecessary services, always-running compute, and production resources in the initial deployment.
- Review CloudFormation change sets before execution, especially any unexpected resources or replacements.
- The current `Retain` policies intentionally preserve DynamoDB tables when a stack is deleted or replaced. Document and separately approve any cleanup because retained resources can continue to incur charges.

## 6. Milestone sequencing

| Milestone | Outcome | AWS resource changes? |
| --- | --- | --- |
| HUG-9 | Written bootstrap, security, approval, and cost-safety design | **No** |
| HUG-10 | Implement and review controlled `dev` deployment with change-set validation and authorization gates | Only after explicit authorization |
| HUG-11 | Verify deployed resources and exercise failure/rollback procedures | Only after explicit authorization |

## 7. Acceptance criteria for HUG-9

- [ ] Documentation accurately distinguishes verified implementation from the proposed architecture.
- [ ] OIDC issuer, audience, GitHub subject condition, target environment, and AWS role responsibilities are documented.
- [ ] Placeholder AWS account IDs and existing change-set permission gaps are explicitly called out.
- [ ] A human-review gate and protection of the `dev` environment are documented.
- [ ] Cost monitoring, `Retain` behavior, and the limits of budget alerts are recorded.
- [ ] No changes to AWS infrastructure, live deployment settings, or credentials are made in this issue.

## References

- [AWS IAM: Create an OIDC identity provider](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_providers_create_oidc.html)
- [AWS IAM: Create an OIDC federation role](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_create_for-idp_oidc.html)
- [AWS CloudFormation: Create a change set](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/using-cfn-updating-stacks-changesets-create.html)
- [AWS CloudFormation service authorization reference](https://docs.aws.amazon.com/service-authorization/latest/reference/list_cloudformation.html)
- [AWS Budgets and cost notifications](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html)
