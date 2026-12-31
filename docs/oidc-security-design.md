# GitHub OIDC Security Design

## 1. Purpose

We plan to use OpenID Connect (OIDC) to improve the security of our CI/CD pipelines. Instead of storing permanent AWS access keys in GitHub, workflows can request temporary AWS credentials. This reduces the risks associated with long-lived credentials.

## 2. Trust Policy

The production IAM trust policy fixture is restricted to the `iDunklet/cloudops-platform` repository and the `prod` GitHub Environment.

The [dev bootstrap record](aws-readiness.md) describes the separate preparer
and executor roles. The diagnostic targets only the preparer in `dev`.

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
`DEV_AWS_ACCOUNT_ID` before using it to construct the preparer role ARN.
It requests a 15-minute session with an explicit deny on all actions.
[AWS session policies](https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRoleWithWebIdentity.html)
restrict the credentials issued for that request.
[GetCallerIdentity](https://docs.aws.amazon.com/STS/latest/APIReference/API_GetCallerIdentity.html)
works even with an explicit deny. The job compares the entire assumed-role
ARN including the run ID and emits a fixed result. It performs no checkout,
artifact upload, change-set operation or application deployment.

**Limit of this control.** The session policy restricts one session. A job
with access to the OIDC token could request another session without it.
The existing trust subject identifies the repository and environment only.
Review all code with token access, including the pinned action. If that
trust is unacceptable, isolate the diagnostic in a dedicated environment
with a separate role that has no deployment permissions.

### Before activation

- Review [bootstrap stack access and recovery](aws-readiness.md), billing,
  branch rules, workflow review requirements and the actual environment
  restrictions on branches, tags, reviewers and bypass. Resolve the
  [approval decision](adr/0003-solo-maintainer-dev-approval.md) first.
- Obtain separate authorization to register and run the workflow. Review
  the environment secret, action logging and exact workflow revision.
  Retain the simulation boundary for every other workflow. Never publish
  tokens, account IDs, raw STS output or debug logs.
- A successful identity check establishes only the assumed identity.
  Stop on failure or unexpected output. Disable any registered diagnostic
  before investigating, and review issued sessions if exposure is suspected.
  Reverting this inactive blueprint requires no AWS changes.

Run `python -m unittest tests.workflows.test_dev_oidc_identity -v` offline.
The Linux tests use a Bash stub for STS. They do not execute the external
action, verify environment protections or establish live trust.
