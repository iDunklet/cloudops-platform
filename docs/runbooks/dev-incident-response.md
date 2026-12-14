# CloudOps-dev incident triage and offline exercises

**Scope:** developer learning environment `CloudOps-dev`, AWS region
`eu-north-1`. **Status: offline tabletop and future reference only.**
No verified AWS stack, OIDC credentials or operational CloudWatch alarms
exist in the project. This runbook is **not** a tested cloud recovery plan.

## Start with a stop/go decision

1. **STOP** any proposed rollout if CI fails, credentials/permissions are
   unexpected, change-set evidence is incomplete, a reviewer gate is
   bypassed, costs are unknown or data could be lost.
2. **Preserve evidence without exposing secrets:** timestamp in UTC,
   repository commit, workflow run URL, failed step, sanitized error and
   the intended `dev` environment. Do **not** copy AWS account IDs,
   OIDC tokens, CloudFormation parameter secrets or table contents into
   this public repository.
3. **Classify** the failure using the table below. Correct only the
   *smallest cause* in a reviewable PR. Do not retry an AWS mutation,
   bypass a protection rule or broaden IAM as an emergency workaround.
4. **Escalate** to the account owner/billing administrator and a
   separately authorized reviewer before any resource-changing recovery.
   If a credible risk of ongoing charges exists, check billing with the
   authorized owner; budget alerts are notifications, **not spend caps**.
5. **Close only with evidence:** record whether the result was an offline
   reproduction, CI result, or actual AWS observation; never conflate them.

| Signal | Safe first investigation | Stop / escalation condition |
| --- | --- | --- |
| GitHub Actions validation fails | Read failed `Validate Infrastructure` / `Validate IAM Policies` step, compare code at run SHA, run local checker | Do not merge while required checks fail |
| Synthetic preview/plan mismatch | Inspect `deployment-plan.json` and `deployment-preview.json` from the exact run; compare template/region/env | Generated artifacts are **not** AWS review or approval |
| OIDC assume-role is denied (future only) | Inspect expected `aud`/`sub`, repo, branch, environment and trust policy **as code**; validate source SHA | No credentials, no forced bypass, no wildcard trust |
| Actual change-set is failed, no-change or stale (future only) | View full AWS change set and status reason by exact ARN, check stack identity and complete pages | Never execute unless approved exact ID is `CREATE_COMPLETE` / `AVAILABLE` |
| Stack operation fails/rolls back (future only) | Review CloudFormation operation/events, resource status and `StatusReason` | Do not disable rollback or run recovery commands without approval |
| DynamoDB remains after a stack deletion or replacement (future only) | Check resource mapping and the retention policy; follow [retention runbook](dev-retained-resources.md) | Never assume deleting the stack removed the table or stopped billing |
| Unexpected charges or Free Plan limitation | Pause activation and request billing/Support confirmation without sharing private account details | No Paid Plan upgrade or resource creation without separate authorization |

## Offline evidence collection — safe today

Run from the repo root, with the pinned dev dependencies installed.
These commands **do not call AWS**:

```powershell
git status
git log -1 --oneline
python -m scripts.check
```

Record whether the local checker was executed successfully or whether
GitHub Actions supplied the CI evidence. If the checker fails, retain
the error output and fix the root cause in a PR rather than weakening a
validator. Inspect GitHub Actions → relevant workflow → exact commit
→ failed step; its `Validate IAM Policies` job runs Python unit tests.

The [active workflow](../../.github/workflows/deploy-infrastructure.yaml)
is **simulation-only**, and the
[inactive change-set blueprint](../blueprints/dev-change-set-workflow.yaml)
is located outside `.github/workflows/` with disabled jobs. **Do not move
the blueprint, remove its guards or run an AWS deployment as an exercise.**

## Future read-only AWS investigation (not run; authorization required)

Once a real dev account/stack exists and an authorized operator grants
read-only access, these are **example diagnostic queries**, not steps for
this PR. Verify the AWS identity and intended region first. Redact
sensitive output before sharing it.

```powershell
aws cloudformation describe-stacks --stack-name CloudOps-dev --region eu-north-1 --query "Stacks[].{Status:StackStatus,Reason:StackStatusReason}"
aws cloudformation describe-stack-events --stack-name CloudOps-dev --region eu-north-1 --query "StackEvents[].{Time:Timestamp,Resource:LogicalResourceId,Status:ResourceStatus,Reason:ResourceStatusReason}"
aws cloudformation list-stack-resources --stack-name CloudOps-dev --region eu-north-1 --query "StackResourceSummaries[].{Id:LogicalResourceId,PhysicalId:PhysicalResourceId,Status:ResourceStatus}"
```

For a real proposed change set, inspect the **exact ARN** in the AWS
CloudFormation console, or use the read-only `DescribeChangeSet` API
with all pages. Do not use the test-fixture ARN from
[PR #46's synthetic contract](../change-set-review-contract.md) as
real evidence. Read-only calls may still generate operational logs
and require a properly authorized AWS account.

**Interpretation:** `UPDATE_ROLLBACK_COMPLETE` or similar statuses
do not by themselves prove data retention, correct application behavior
or zero costs. Compare physical resources and billing with their
independent evidence. For initial-stack failures, inspect the applicable
creation-failure status and authorized recovery options.

## Offline tabletop exercise checklist

Run these as **reasoning and repository-inspection exercises** without
AWS credentials, cloud accounts or resource mutations.

| Scenario | Offline exercise | Acceptance evidence |
| --- | --- | --- |
| T1: IAM/OIDC trust mismatch | Identify the dev preparer vs executor trust subjects in `infrastructure/bootstrap/iam-dev.yaml`; describe why changing `sub` to a wildcard is prohibited | File/line references, restricted trust explanation, no edits/deploy |
| T2: CI failure | Pick a *historical* failed check or reason from test code, map it to the relevant checker and affected PR | Diagnosis note with exact test name, no bypass |
| T3: change-set substitution | Compare [approval design](../change-set-approval-gate.md) to synthetic contract; identify exact ID, stack, commit, hash and independent review requirements | "NO-GO" for forged `approved` flag or changed digest |
| T4: retained table after deletion | Inspect `DeletionPolicy` and `UpdateReplacePolicy` in template; identify which physical resources need separate accounting and ownership checks | [Retention checklist](dev-retained-resources.md) filled with **hypothetical** values, no deletion |
| T5: CloudFormation rollback failure | Describe what events/status reason an authorized operator would inspect and when to stop/escalate | No destructive commands; mark AWS behavior untested |

### Short tabletop record (copy into a **private** work note)

```text
Scenario ID / date (UTC):
Mode: OFFLINE TABLETOP (no AWS)
Checked Git commit and CI run:
Observed hypothetical failure:
Suspected root cause and source references:
Stop condition / required reviewer:
Next authorized action (if any):
Result: PASS / NEEDS REVIEW / BLOCKED
Evidence location (no secrets or personal data):
```

The exercise is complete when the team can explain **what it would
check and when it would stop**. It is not complete as a real incident
response until an authorized dev stack exists, actual evidence is
recorded and any recovery is independently approved.

## Future recovery and postmortem

- Before any live action: verify run identity, actual AWS account,
  ChangeSetId/StackId, current events, costs, intended effect and
  independent approval. Review DynamoDB data retention separately.
- Select a documented AWS recovery procedure for the specific state.
  Avoid guessing that CloudFormation rollbacks restore data or remove
  retained resources.
- After authorized recovery: confirm exact stack state **and** physical
  DynamoDB existence, capture sanitized operation ID/events and check
  billing. An apparently green GitHub run is not sufficient.
- Postmortem: UTC timeline, symptoms, detection gap, safe fix,
  guardrail regression tests, data/cost implications and follow-up
  issue/PR with an owner.

## Reference material

- [AWS — View stack events](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/view-stack-events.html)
- [AWS — Troubleshoot CloudFormation](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/troubleshooting.html)
- [AWS — DescribeChangeSet API](https://docs.aws.amazon.com/AWSCloudFormation/latest/APIReference/API_DescribeChangeSet.html)
- [HUG-13 — future real incident exercise](https://linear.app/hugopalacin/issue/HUG-13)
