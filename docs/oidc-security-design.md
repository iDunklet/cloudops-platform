# GitHub OIDC Security Design

## 1. Purpose

The identity workflow uses OpenID Connect (OIDC) to improve the security of our CI/CD pipelines. Instead of storing permanent AWS access keys in GitHub, workflows can request temporary AWS credentials. This reduces the risks associated with long-lived credentials.

## 2. Trust Policy

The production IAM trust policy fixture is restricted to the `iDunklet/cloudops-platform` repository and the `prod` GitHub Environment.

The [dev bootstrap record](aws-readiness.md) describes the separate preparer
and executor roles. The diagnostic uses a separate
[identity role](../infrastructure/bootstrap/identity-dev.yaml) and the
`dev-identity` environment. No deployment role is needed for this check.

## 3. Permissions Policy

We follow the principle of least privilege. Each IAM role should receive only the permissions required to perform its specific tasks.

We avoid granting administrator permissions to deployment roles because excessive permissions increase the potential impact of a security breach.

## 4. Security Limitations

OIDC provides secure identity federation, but it does not guarantee that workflow code is trustworthy.

We must also protect our branches, review workflow changes, configure environment protections, and monitor AWS activity. These controls work together to reduce security risks.

## 5. Manual dev identity diagnostic

The [workflow](../.github/workflows/dev-oidc-identity.yaml) is the only
job allowed to request an OIDC token. Pushes and pull requests run offline
validation. Merging enables manual dispatch without triggering a run.

The job runs only on the first attempt of a manual dispatch from
this repository's `main` branch. It checks a 12-digit environment secret
`DEV_AWS_ACCOUNT_ID` before using it to construct the identity role ARN.
It requests a 15-minute session with an explicit deny on all actions.
[AWS session policies](https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRoleWithWebIdentity.html)
restrict the credentials issued for that request.
[GetCallerIdentity](https://docs.aws.amazon.com/STS/latest/APIReference/API_GetCallerIdentity.html)
works even with an explicit deny. The job compares the entire assumed-role
ARN including the run ID and emits a fixed result. It performs no checkout,
artifact upload, change-set operation or application deployment.

The role itself explicitly denies all actions. Omitting the optional
session policy therefore cannot restore deployment permissions. An
identity check alone cannot prove that the deny policy is attached.
Inspect the deployed role separately before running the diagnostic.

### Expected subject and evidence

GitHub reports this repository was created on 2026-11-23. Its public
owner and repository IDs give this expected
[immutable default subject](https://docs.github.com/en/actions/reference/security/oidc):

`repo:iDunklet@152725396/cloudops-platform@1469290612:environment:dev-identity`

The owner's GitHub settings show this immutable prefix and the default
template. CloudShell readbacks show the expected trust, one deny-all
inline policy and no attached managed policies on the diagnostic role.
The owner reported `CREATE_COMPLETE` for `CloudOps-Identity-dev`. A live
token exchange remains unverified. The trust
policy requires an exact match and the `sts.amazonaws.com` audience.
The subject identifies an environment. It does not enforce the branch
or workflow file. Protect the environment and review every job that can
request tokens. The existing preparer and executor use name-only subjects.
Verify their subjects separately before deployment integration. Do not
add wildcards or accept both formats to work around an assumption failure.

### Controlled activation and rollback

1. Before merging, confirm the repository's `dev-identity` environment
   permits only the `main` branch, excludes tags, requires review and
   disables administrator bypass. Verify the environment secret above,
   [stack access and recovery](aws-readiness.md) and billing safeguards.
   These settings are external to YAML. Self-review provides no independent
   approval. Record any diagnostic-only exception explicitly. The
   [deployment approval proposal](adr/0003-solo-maintainer-dev-approval.md)
   remains unresolved.
2. After separate authorization, check the reviewed main commit and its
   CI results. Select **Actions → Verify dev AWS identity → Run workflow**
   on `main`. Inspect the commit and environment before approving.
   Stop if the review gate is missing. Never print tokens, raw identity
   responses or account identifiers.
3. Require a successful **Check exact assumed identity** step with
   `Dev identity verified.`. A skipped job or a green validation workflow
   proves nothing about AWS access. Investigate failures privately and
   use a fresh authorized dispatch after correction. Do not broaden trust.
4. To stop new runs, disable the diagnostic and cancel outstanding runs.
   Review issued sessions if exposure is suspected. Revert registration
   through a PR. This leaves AWS unchanged. Keep the dedicated identity
   stack separate from the existing bootstrap and shared provider.

Run `python -m unittest tests.iam.test_identity_role tests.workflows.test_dev_oidc_identity -v`
offline. Linux tests stub STS. They do not execute the external action,
verify environment protections or establish live trust.
