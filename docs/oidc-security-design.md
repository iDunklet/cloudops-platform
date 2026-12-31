# GitHub OIDC Security Design

## 1. Purpose

We plan to use OpenID Connect (OIDC) to improve the security of our CI/CD pipelines. Instead of storing permanent AWS access keys in GitHub, workflows can request temporary AWS credentials. This reduces the risks associated with long-lived credentials.

## 2. Trust Policy

The production IAM trust policy fixture is restricted to the `iDunklet/cloudops-platform` repository and the `prod` GitHub Environment.

The [dev bootstrap record](aws-readiness.md) describes the separate preparer
and executor roles. The proposed diagnostic uses a separate
[identity role](../infrastructure/bootstrap/identity-dev.yaml) and the
`dev-identity` environment. No deployment role is needed for this check.

## 3. Permissions Policy

We follow the principle of least privilege. Each IAM role should receive only the permissions required to perform its specific tasks.

We avoid granting administrator permissions to deployment roles because excessive permissions increase the potential impact of a security breach.

## 4. Security Limitations

OIDC provides secure identity federation, but it does not guarantee that workflow code is trustworthy.

We must also protect our branches, review workflow changes, configure environment protections, and monitor AWS activity. These controls work together to reduce security risks.

## 5. Manual dev identity diagnostic

The [workflow](blueprints/dev-oidc-identity.yaml) lives outside
`.github/workflows/`. GitHub cannot dispatch it here. The existing deployment
simulation and registered workflow permission checks remain unchanged.

The proposed job runs only on the first attempt of a manual dispatch from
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

The actual subject and any custom settings remain unverified. The trust
policy requires an exact match and the `sts.amazonaws.com` audience.
The subject identifies an environment. It does not enforce the branch
or workflow file. Protect the environment and review every job that can
request tokens. The existing preparer and executor use name-only subjects.
Verify their subjects separately before deployment integration. Do not
add wildcards or accept both formats to work around an assumption failure.

### Controlled activation and rollback

1. Before provisioning, verify OIDC settings and the expected subject,
   review [stack access and recovery](aws-readiness.md), billing and
   [approval policy](adr/0003-solo-maintainer-dev-approval.md). Confirm the
   existing provider and check for a role-name collision separately.
   The original five-target inventory does not include this role.
2. With separate authorization, use a dedicated stack in `eu-north-1` for
   the identity template. Never use it to update the existing bootstrap
   stack. Inspect the proposed change set for exactly one role addition,
   verify least-privilege stack operations and inspect trust and deny after
   creation. Stop on any discrepancy.
3. Before registering the workflow, separately authorize and protect
   `dev-identity` for the `main` branch only, exclude tags, enforce review
   and disable bypass. Configure only the expected account ID as the
   environment secret above. Review the pinned action and log masking.
4. Require separate approval to register and dispatch the diagnostic.
   Limit any future workflow test exception to this exact job. Verify the
   reviewed commit and use a fresh dispatch. Stop on any error. Never
   print tokens, raw identity responses or account identifiers.
5. On unexpected access, disable the diagnostic and investigate issued
   sessions. Remove only the dedicated stack after checking dependencies
   and obtaining approval. Preserve the shared provider and deployment
   roles. Reverting the inactive files alone has no AWS effect.

Run `python -m unittest tests.iam.test_identity_role tests.workflows.test_dev_oidc_identity -v`
offline. Linux tests stub STS. They do not execute the external action,
verify environment protections or establish live trust.
