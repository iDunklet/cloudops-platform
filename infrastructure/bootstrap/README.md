# Development IAM bootstrap (design and validation only)

`iam-dev.yaml` describes **three account-level IAM resources**:

1. An AWS IAM OIDC provider for GitHub Actions (`sts.amazonaws.com` audience).
2. `CloudOps-CfnExecution-dev`, trusted by CloudFormation, with permissions limited to the `CloudOpsTasks-dev` DynamoDB table in `eu-north-1`.
3. `CloudOps-GitHubDeploy-dev`, trusted only for `repo:iDunklet/cloudops-platform:environment:dev`, with narrowly scoped stack and `iam:PassRole` permissions.

The GitHub deployment policy intentionally mirrors the current repository JSON policy. **It is not yet a complete CloudFormation change-set workflow policy**: change-set actions, resource scoping, and a separate post-inspection approval gate still need design and review.

## Current safety boundary

- **No AWS resources are provisioned by adding this file.** The current GitHub Actions deployment workflow remains simulation-only and does not request AWS credentials.
- `AWS::AccountId` and `AWS::Partition` resolve only when CloudFormation deploys the template. The existing JSON IAM policy fixtures still use the placeholder account ID `123456789012`; they are not ready for deployment.
- IAM roles and OIDC identity providers are account-wide resources. Before creating them, confirm that **no matching OIDC provider or named roles already exist**. Duplicate provider URLs or role names can make deployment fail.
- The AWS Free plan previously showed advanced IAM features as unavailable. **Do not activate advanced features or upgrade** just to deploy this bootstrap template; resolve the account/project access and billing conditions first.
- Future deployment requires an authorized bootstrap identity, a reviewed CloudFormation change set, and `CAPABILITY_NAMED_IAM` for the named roles. A GitHub OIDC deployment role cannot create itself before it exists.
- In GitHub, the `dev` Environment must restrict deployable branches and, if available, require reviewers. The trusted OIDC `sub` claim alone is not a branch restriction.
- This template does **not** create a DynamoDB table. The separate `infrastructure/template.yaml` defines the application table, with `Retain` policies that can leave billable resources after stack deletion.

## Local validation

After installing `requirements-dev.txt`, run:

```powershell
cfn-lint infrastructure/bootstrap/iam-dev.yaml
$env:PYTHONPATH = "scripts"
python -m unittest scripts.test_iam_bootstrap -v
```

The infrastructure CI job also lints both the application and bootstrap templates, and IAM CI runs the new regression tests. On Windows devices that block the `cfn-lint.exe` launcher, rely on GitHub Actions CI and do not weaken application-control policies to run it.

## References

- [CloudFormation IAM role resource](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-iam-role.html)
- [CloudFormation IAM OIDC provider resource](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-iam-oidcprovider.html)
- [CloudFormation capabilities for IAM](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/using-iam-template.html)
- [AWS bootstrap plan](../../docs/aws-bootstrap-design.md)
