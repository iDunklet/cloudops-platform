# CloudOps runbooks — offline-first

These runbooks prepare the **future** `CloudOps-dev` operations process.
They are **not** evidence that CloudFormation, IAM/OIDC or DynamoDB has been
provisioned. The repository's current workflows validate and simulate only.

| Runbook | Purpose | Status |
| --- | --- | --- |
| [Dev incident triage](dev-incident-response.md) | Diagnose CI, OIDC, change-set and CloudFormation failures; rehearse responses offline | **Documentation and tabletop only** |
| [Dev retained-resource review](dev-retained-resources.md) | Avoid data loss and surprise charges from DynamoDB `Retain` policies | **Documentation and checklist only** |

## Safety boundaries

- **Offline steps** read checked-out files and public GitHub CI evidence.
- **Future AWS diagnostics** are read-only examples that require a
  separately authorized account, appropriate identity and cost review;
  **do not run them for this documentation PR**.
- A recovery suggestion is not permission to change IAM, activate workflows,
  re-open/upgrade an AWS project, execute a change set or delete data.
- Real tests and resource changes must be separately authorized with an
  independently enforceable review mechanism and a documented rollback plan.
- Keep AWS account IDs, tokens, customer/data records and unredacted stack
  events out of public issues, CI artifacts and PR comments.

For the release gate and exact change-set approval design, see
[HUG-18](../change-set-approval-gate.md). For the inactive workflow,
see the [change-set blueprint](../blueprints/dev-change-set-workflow.yaml).

**Owner:** project maintainer; update after the first *authorized* real
deployment, keeping the offline and AWS-verified results distinct.
