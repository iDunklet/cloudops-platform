# AWS readiness and dev bootstrap

## Dev bootstrap evidence — 2026-12-31

**Manual IAM bootstrap complete according to the owner. Further live changes
remain NO-GO.** The owner supplied CloudFormation screenshots and read-only
AWS CLI results from CloudShell. No independent account inspection or
comparison of the uploaded template digest with Git was performed.

Before bootstrap, the owner reported a Free Plan account, a budget with
verified email, five absent inventory targets and no DynamoDB tables in
the target region. Budget alerts do not cap spending. The earlier 25 allowed
simulations covered selected caller operations (section 5), not the new roles.

On December 30 the owner created `CloudOps-IAM-Bootstrap-dev` through the
CloudFormation console in `eu-north-1`. The stack reached `CREATE_COMPLETE`
with the four resources below. The visible policy fields match the
[dev template](../infrastructure/bootstrap/iam-dev.yaml). Each role listed
one inline policy and no attached managed policies.

| Resource | Observed configuration |
| --- | --- |
| `token.actions.githubusercontent.com` | Sole audience `sts.amazonaws.com` |
| `CloudOps-GitHubDeploy-dev` | GitHub environment `dev`. `CloudOpsDevChangeSetPreparation` allows inspection and creation of change sets on `CloudOps-dev`. Creation requires `cloudops-dev-*` and the designated execution role. Only `CloudOps-CfnExecution-dev` can be passed to CloudFormation. |
| `CloudOps-GitHubExecute-dev` | GitHub environment `dev-change-set-approval`. `CloudOpsDevChangeSetExecution` allows inspection on `CloudOps-dev` and execution limited to `cloudops-dev-*`. A name prefix cannot identify an approved change set. |
| `CloudOps-CfnExecution-dev` | Trusts `cloudformation.amazonaws.com`. `CloudOpsDevDynamoDB` allows CreateTable, DescribeTable, UpdateTable and DeleteTable only on `CloudOpsTasks-dev` in `eu-north-1`. |

Both GitHub roles require the provider above, the STS audience and an exact
subject of the form `repo:iDunklet/cloudops-platform:environment:<environment>`.
See the separate [manual identity check](oidc-security-design.md) for diagnostic access. No
successful GitHub role assumption, application stack or table is evidenced.

After bootstrap, expect the three roles and provider to be present and
`CloudOps-dev` absent if nothing else changed. A conclusive discovery would
then exit 1 (section 3). Verify ownership against stack resources. Do not
repeat bootstrap or delete resources to obtain a zero exit code.

### Bootstrap service role risk

Stack info identifies **a separate service role**,
`CloudFormationRoleManager-eu-north-1-stack`. The owner confirmed
`IAMFullAccess` and `PowerUserAccess` on this role. It operates the bootstrap
stack and is outside the four template resources. As explained in
[AWS service role guidance](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/using-iam-servicerole.html),
users who can operate this stack can leverage its role without passing it
again. Review stack operators, update permissions and shared dependencies.
Plan a least-privilege replacement with rollback and recovery access before
changing anything. Do not delete the role or detach policies during discovery.

### Next decision

Review the service role and GitHub workflow, branch and environment protections
before considering a separately authorized, manual identity-only OIDC test.
Limit credentials for the test itself. A workflow that only prints identity
could still obtain write permissions from the preparer role. Keep change-set
creation and execution disabled pending private inspection, enforceable
approval bound to the exact change set, cost and recovery checks and explicit
authorization. See the [approval design](change-set-approval-gate.md).

## 1. Account and cost checks

The owner reported project reopening without a Paid Plan upgrade on
2026-12-14 and subsequent renaming and legacy cleanup.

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

Compare these expected names with the dated evidence above.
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

### Check dev names with Python

Run `python -m scripts.inventory` from the repository root for an offline
preview. No AWS credentials or SDK are needed. The [inventory CLI](../scripts/inventory.py)
checks only the three role names, the GitHub issuer and the application stack
`CloudOps-dev` in `eu-north-1`. IAM is global. Review the table, retained
resources, other stacks, regional inventory and billing separately.

For a separately authorized read-only session, privately confirm the account
and profile first. Install Boto3 in your virtual environment if needed, then
run `python -m scripts.inventory --discover`. The current session calls STS
GetCallerIdentity, IAM GetRole and GetOpenIDConnectProvider, and CloudFormation
DescribeStacks by name. No role assumption or resource changes are requested
by the tool. Keep discovery out of CI.

| Exit | Interpretation |
| --- | --- |
| 0 | Offline preview completed, or all five lookups reported absence in discovery mode |
| 1 | At least one name exists and every lookup was conclusive. Review ownership and dependencies before proceeding. |
| 2 | Invocation, SDK, identity or lookup failure, including any inconclusive result. Stop and investigate privately even if other names exist. |

Only IAM NoSuchEntity and a CloudFormation ValidationError with the exact
expected missing-stack message count as absence. A changed message may
require manual verification. Never delete or replace a matching resource
automatically. No result validates trust, grants approval or enables deployment.
Run the [offline tests](../tests/tooling/test_inventory.py) with
`python -m unittest tests.tooling.test_inventory`.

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

### Repeat the permission checks with Python

From the repository root, preview all 25 checks offline with
`python -m scripts.preflight`. This default mode needs no AWS SDK or credentials.
It prints the planned targets and actions without evaluating permissions.

For a separately authorized read-only session, confirm the intended account
and profile privately first. Use an environment with Boto3 installed
(`python -m pip install boto3` in a virtual environment if needed).
Run `python -m scripts.preflight --simulate` manually. Keep CI offline.

The [preflight CLI](../scripts/preflight.py) uses the current SDK session for
STS GetCallerIdentity, IAM GetRole and IAM SimulatePrincipalPolicy. It looks up
the full path of AccountFullAccessRole in the caller's account and evaluates
that role against the targets below. The caller can be a different identity.
Each target gets a separate paginated simulation. The tool checks both
aggregate and resource-specific results for missing context.

| Exit | Meaning |
| --- | --- |
| 0 | Offline preview completed, or every requested simulation was allowed with Organizations confirmation |
| 1 | At least one decision was denied or could not be confirmed, including missing context or absent Organizations evidence |
| 2 | Invocation, SDK, request or response error. Discard partial results and investigate privately |

No result authorizes deployment. Billing, inventory, GitHub review and actual
role assumption remain separate checks. Run the [offline tests](../tests/tooling/test_preflight.py)
with `python -m unittest tests.tooling.test_preflight`.

## 5. Historical pre-bootstrap GO / NO-GO record — checkpoint 2026-12-28

Record only sanitized results here. Do not publish actual AWS account IDs,
credit balances, expiry dates, raw inventory or support correspondence.

| Gate | Current evidence |
| --- | --- |
| Project reopened without plan upgrade | Owner supplied AWS Support confirmation and reports the intended project is open on Free Plan |
| Rename, billing, credits, legacy inventory | Owner reports rename, legacy cleanup, no customer-managed policies and no credit consumption in the Billing view at this checkpoint. A live read-only `DescribeStacks` request succeeded with an empty list in `eu-north-1`. Full regional inventory, current plan eligibility, billing controls and costs must still be reviewed before activation. |
| IAM/OIDC collisions and permissions | Earlier owner-reported inventory found no matching OIDC provider or CloudOps roles. The owner supplied 25 successful principal-policy simulation evaluations for selected CloudFormation/IAM actions (details below); no Organizations denials were reported. Recheck collisions and dependent permissions before any change. |
| GitHub approval configuration | Owner reports main-only dev environments, administrator bypass disabled and a required sole-maintainer review on the approval environment with self-review allowed. The GitHub-only synthetic diagnostic has been exercised; see [observed outcomes and limitations](approval-evidence.md#observed-outcomes). This is not independent review or live AWS approval. |
| Exact approval and AWS provenance | Unimplemented; blocks execution. See [proposed solo-maintainer option](adr/0003-solo-maintainer-dev-approval.md). |
| Dev bootstrap or application deployment | Not authorized or verified |

### Permission simulation evidence

The owner ran `iam:SimulatePrincipalPolicy` from CloudShell against the
existing administrative IAM role, not the proposed deployment roles.
The following summarizes the supplied results without account identifiers.

| Scope | Actions and context | Result |
| --- | --- | --- |
| CloudFormation | `CreateStack`, `DescribeStacks`, `DescribeStackEvents`; `aws:RequestedRegion=eu-north-1`; default simulation resource `*` | 3/3 allowed; Organizations allowed; no missing context reported |
| IAM roles | `CreateRole`, `PutRolePolicy`, `GetRole`, `TagRole`, `DeleteRolePolicy`, `DeleteRole` against each of the three named bootstrap role ARNs; `aws:RequestedRegion=us-east-1` | 18/18 allowed; Organizations allowed; missing-context field not collected |
| GitHub OIDC provider | `CreateOpenIDConnectProvider`, `GetOpenIDConnectProvider`, `TagOpenIDConnectProvider`, `DeleteOpenIDConnectProvider` against the planned provider ARN; `aws:RequestedRegion=us-east-1` | 4/4 allowed; Organizations allowed; no missing context reported |

The legacy graphical simulator initially reported Organizations denials for
all three CloudFormation actions. The live read-only `DescribeStacks`
request succeeded in the target region; the CLI simulation with explicit
regional context allowed all three actions. The exact reason for the
interface discrepancy is unconfirmed. IAM is a global service; the
`us-east-1` request context models its standard global endpoint, not the
project workload region.

These are 25 selected evaluations, not a complete resource-handler or
rollback permission inventory, not evidence that the planned roles exist,
and not proof of Free Plan eligibility, OIDC trust, or successful creation.
The simulation calls neither create nor delete the resources tested.

**Decision on December 28: NO-GO for live activation.** Complete inventory/cost checks,
confirm actual account eligibility and dependent permissions, and resolve the
approval policy and exact-change-set evidence blockers. Only then propose a
separately reviewed, explicitly authorized dev bootstrap change. Live
change-set preparation and execution remain disabled pending the applicable
gates. Production is out of scope. Do not infer deployment from passing CI.

## References

- [AWS IAM policy simulator](https://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies_testing-policies.html)
- [AWS global condition context keys](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_condition-keys.html)
- [AWS IAM role deletion and last-used information](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_manage_delete.html)
- [AWS CloudFormation service roles](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/using-iam-servicerole.html)
- [AWS CloudFormation service authorization](https://docs.aws.amazon.com/service-authorization/latest/reference/list_cloudformation.html)
- [GitHub deployment environments](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments)
