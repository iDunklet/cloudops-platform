# Development IAM bootstrap

The owner reports a completed manual dev bootstrap. Review the
[stack evidence and service role risk](../../docs/aws-readiness.md) before
any changes. Do not recreate the stack.

The separate [identity template](identity-dev.yaml) defines one proposed
diagnostic role. It reuses the provider and requires its own stack.
**Never replace the bootstrap stack template with the identity template.**
See the [activation and rollback plan](../../docs/oidc-security-design.md#controlled-activation-and-rollback).

`iam-dev.yaml` describes **four IAM resources**:

1. `GitHubOIDCProvider`: GitHub Actions OIDC provider (`sts.amazonaws.com` audience).
2. `CloudOps-CfnExecution-dev`: AWS CloudFormation service role limited to
   the `CloudOpsTasks-dev` DynamoDB table in `eu-north-1`.
3. `CloudOps-GitHubDeploy-dev`: GitHub `dev` environment **preparer**. It
   can create and inspect change sets for `CloudOps-dev`, limiting creation
   to the `cloudops-dev-*` name prefix and specifying only the designated
   CloudFormation service role. It can pass only that service role
   and **cannot execute change sets or directly create/update stacks**.
4. `CloudOps-GitHubExecute-dev`: GitHub
   `dev-change-set-approval` environment **executor**. It can inspect and
   execute change sets named `cloudops-dev-*` on the `CloudOps-dev` stack,
   but **cannot create change sets, pass roles or directly update stacks**.

The JSON IAM policy fixtures under `infrastructure/iam/` intentionally mirror
the YAML template and are checked by offline parity and privilege tests.

## Important limits of the design

**The roles alone do not prove a change set was reviewed or approved.**
The executor's IAM condition narrows the name namespace, **not the exact
approved change-set ARN**. A future executor must bind a human approval to
the exact stack, account, region, change-set ID, source commit and template
fingerprint, verify them again after approval, and fail closed on mismatches.

A GitHub `environment:` setting and different OIDC `sub` values alone are
**not** an enforceable human review gate. Repository metadata confirmed **public** visibility on 2026-12-13, for
which GitHub generally supports required reviewers on Free. This does **not**
prove independent reviewers are configured or enforced: verify the actual
approval environment, reviewer identity, self-approval prevention and bypass
settings. If this cannot be enforced, do not activate the executor.

CloudFormation IAM resource and condition-key behavior must be verified with
the intended account and **IAM simulation or controlled test** before a live
workflow is enabled. In particular, `cloudformation:RoleArn` and
`cloudformation:ChangeSetName` conditions restrict `CreateChangeSet`;
the eventual preparer workflow must provide the designated role ARN and
use a change-set name starting with `cloudops-dev-`.
The `cloudformation:ChangeSetName` condition restricts the executor to the
`cloudops-dev-*` namespace, but does not bind it to a reviewed change set.
Additional IAM permissions may be needed for first-time stack creation,
tagging, progress reporting or complete change-set inspection; do not broaden
to `*` to bypass a failing API call.

## Current safety boundary

- **No AWS resources are provisioned by this repository change.** GitHub's
  real deployment workflow is still simulation-only, and the change-set
  blueprint under `docs/blueprints/` remains inactive.
- `AWS::AccountId` and `AWS::Partition` resolve only on CloudFormation
  deployment. JSON IAM policy fixtures use **placeholder**
  `123456789012`, not a real AWS account ID.
- IAM roles and OIDC identity providers are account-global. Check for an
  existing GitHub OIDC provider and role-name conflicts before provisioning.
- The owner could inspect IAM through CloudShell while the Roles page was
  unavailable. No plan upgrade or feature activation is authorized.
- Bootstrap requires an authorized identity and
  `CAPABILITY_NAMED_IAM`; the GitHub OIDC role cannot bootstrap itself.
- A GitHub Environment's `sub` trust condition is **not** a branch restriction.
  Verify branch restrictions and independent approval controls before use.
- The application DynamoDB template uses `Retain`; orphaned resources can
  continue to incur charges after stack deletion.

## Before an actual AWS session

Follow the [AWS readiness and legacy inventory checklist](../../docs/aws-readiness.md).
The IAM validator requires the reviewed fixture inventory and unambiguous JSON.
Add or rename a fixture only together with an intentional inventory update and
review. Passing validation is not authorization to provision IAM resources.

## Local validation

After installing `requirements-dev.txt`:

```powershell
cfn-lint infrastructure/bootstrap/iam-dev.yaml infrastructure/bootstrap/identity-dev.yaml
$env:PYTHONPATH = "scripts"
python -m unittest tests.iam.test_iam_bootstrap tests.iam.test_policy_parity tests.iam.test_dev_role_separation -v
python scripts/validate_iam.py
```

The CI workflows lint the bootstrap template and run the complete test suite.
If Windows Application Control blocks `cfn-lint.exe`, rely on the CI lint job
without disabling system protections.

## References

- [CloudFormation IAM role resource](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-iam-role.html)
- [AWS CloudFormation IAM action and condition-key reference](https://docs.aws.amazon.com/service-authorization/latest/reference/list_cloudformation.html)
- [GitHub deployment environment availability](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments)
- [CloudOps change-set architecture](../../docs/change-set-pipeline.md)
