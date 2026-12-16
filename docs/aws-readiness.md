# AWS readiness — first real account session

**Status: preflight only; no CloudOps IAM bootstrap or application
deployment authorized.** The project owner reports that AWS Support reopened
the former learning project without a Paid Plan upgrade and confirmed that
renaming is possible (2026-12-14). The owner subsequently reported renaming
the project and performing legacy cleanup and read-only checks. This is
owner-reported evidence, not an independent inspection of the account,
its billing or its resources.

## 1. Account and cost checks

Before any infrastructure change, an authorized account owner must verify:

- The intended project is open, renamed as desired, and its Free Plan status,
  remaining credits, eligibility and expiration are visible.
- Billing, existing resources, resumed charges and service availability have
  been reviewed. Do not start a paid support trial or upgrade to overcome a
  limitation. Budget alerts are notifications, not a hard spending cap.
- The intended AWS account is selected and the development region is
  `eu-north-1`. IAM is account-global; a region selection does not isolate IAM.
- Access uses an authorized identity with appropriate permissions and MFA.
  Do not put credentials, account identifiers or unredacted inventory into Git,
  public PRs, logs or chat.

## 2. Read-only legacy inventory (console)

No deletion is authorized by this checklist. Start in AWS Settings, Billing,
IAM, CloudFormation and the relevant service consoles. Review all regions
where the previous project operated, not only the target region.

| Inspect | Evidence to record privately | Decision |
| --- | --- | --- |
| IAM roles | Name/path, trust, attached and inline policies, permissions boundary, last accessed, owner and service/stack dependencies | Keep / investigate / cleanup candidate |
| Customer-managed policies | Default version, attachments to users/groups/roles, owner and dependencies | Keep / investigate / cleanup candidate |
| OIDC providers | Provider URL, audiences, roles trusting it, other projects using it | Reuse after review / investigate |
| CloudFormation | Existing stacks, service roles, physical resources and retained resources | Resolve ownership before removing any identity |
| Billing and resources | Running services, regional inventory, credits and current estimated cost | Resolve unexpected charges before activation |

A missing or old last-used timestamp does not prove a role is disposable.
Preserve administrator access, AWS service-linked roles, shared identities and
any role used by a stack. A CloudFormation service role may remain associated
with a stack after its creation. Inspect dependencies before proposing removal.
For legacy cleanup, use a separate owner-approved change with a precise list
of resources, impact assessment and recovery plan. Do not delete all IAM
policies or the existing GitHub OIDC provider indiscriminately.

## 3. Compare the repository with AWS

The following are **expected definitions, not verified deployed resources**.
See [bootstrap](../infrastructure/bootstrap/README.md) and
[template](../infrastructure/template.yaml).

| Component | Expected |
| --- | --- |
| GitHub OIDC provider | token.actions.githubusercontent.com; audience sts.amazonaws.com |
| CloudFormation service role | CloudOps-CfnExecution-dev |
| GitHub preparer role | CloudOps-GitHubDeploy-dev; dev environment |
| GitHub executor role | CloudOps-GitHubExecute-dev; dev-change-set-approval environment |
| Application stack/table | CloudOps-dev / CloudOpsTasks-dev |
| Target region | eu-north-1 |

Existing provider or role names can collide with the bootstrap template.
Determine whether existing resources are shared, correctly configured and
owned by this project before designing a reuse/import or replacement approach.
Do not deploy the template to discover conflicts. The example account ID in
JSON fixtures is not the real account ID and must not be used for provisioning.

## 4. Code review findings and remaining gates

- IAM JSON fixtures are now validated against an explicit path inventory and
  strict JSON parser. This protects the **repository**, not the live account.
- Run `python -m scripts.check` locally and inspect both GitHub validation
  workflows on the exact commit. No active workflow may request AWS OIDC
  credentials during this preflight.
- Check IAM action/resource/condition support and dependent permissions for
  first-stack creation, complete change-set inspection and execution.
  Test actual role behavior only in a separately authorized account session.
- Verify a distinct human reviewer, protected main branch, self-review
  prevention and bypass restrictions in GitHub Settings. The
  [approval design](change-set-approval-gate.md) is not an enforced gate.
  A review event must be bound to the exact inspected AWS change set.
- DynamoDB is on-demand with Retain policies. Plan ownership, data safety and
  costs for retained tables; a stack deletion is not proof of cleanup.

## 5. GO / NO-GO record — checkpoint 2026-12-16

Record only sanitized results here. Do not publish actual AWS account IDs,
credit balances, expiry dates, raw inventory or support correspondence.

| Gate | Current evidence |
| --- | --- |
| Project reopened without plan upgrade | Owner supplied AWS Support confirmation and reports the intended project is open on Free Plan |
| Rename, billing, credits, legacy inventory | Owner reports rename, removal of old Lambda/API Gateway/DynamoDB resources and their roles, no customer-managed policies or active stacks in the reviewed region, and zero net December billing. Gross usage/credit consumption and full regional inventory still need verification. |
| IAM/OIDC collisions and permissions | Owner reports empty OIDC inventory and no matching CloudOps roles; IAM simulation of `iam:CreateOpenIDConnectProvider` returned `allowed`, Organizations allowed, no missing context. Simulation is not proof of actual API eligibility or bootstrap permissions. |
| GitHub approval configuration | Owner reports both dev environments restricted to main with administrator bypass disabled; the approval environment requires the sole maintainer, allows self-review. No independent reviewer and no actual gate test. |
| Exact approval and AWS provenance | Unimplemented; blocks execution. See [proposed solo-maintainer option](adr/0003-solo-maintainer-dev-approval.md). |
| Dev bootstrap or application deployment | Not authorized or verified |

First complete inventory and cost checks. Only then propose a separately
reviewed, explicitly authorized dev bootstrap change. Live change-set
preparation and execution remain disabled pending the applicable gates.
Production is out of scope. Do not infer deployment from passing CI.

## References

- [AWS IAM role deletion and last-used information](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_manage_delete.html)
- [AWS CloudFormation service roles](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/using-iam-servicerole.html)
- [AWS CloudFormation service authorization](https://docs.aws.amazon.com/service-authorization/latest/reference/list_cloudformation.html)
- [GitHub deployment environments](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments)
