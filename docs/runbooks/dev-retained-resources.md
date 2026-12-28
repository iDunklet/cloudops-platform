# Dev DynamoDB retention and cost-safe cleanup review

**Status: offline checklist only — NO actual AWS cleanup or data removal.**
Applies to the **proposed** `CloudOpsTasks-dev` table in `eu-north-1`.
No actual dev table, CloudFormation stack, cost level or deletion has
been verified. This is a preparatory runbook, not an instruction
to create, delete or modify AWS resources.

## What the actual template declares

[Source](../../infrastructure/template.yaml):
- `TasksTable` is an `AWS::DynamoDB::Table` with
  `TableName: CloudOpsTasks-${Environment}`, so the planned dev
  physical name is `CloudOpsTasks-dev`.
- `BillingMode: PAY_PER_REQUEST` (usage dependent, not a promise of zero
  charges). Review AWS pricing/Free Plan entitlement separately.
- `DeletionPolicy: Retain`: CloudFormation can delete/remove its
  stack while leaving the DynamoDB table **in place**; the table
  no longer has normal stack lifecycle management in that case.
- `UpdateReplacePolicy: Retain`: if an update replaces this logical
  resource, the *old* physical table can also remain after replacement.
  A replacement may create a **new** resource while an old one survives.
- These protections reduce accidental data loss but **do not** prevent
  charges or automatically clean up resources.

An empty or deleted CloudFormation stack does **not** prove that an
unmanaged DynamoDB table is gone. Similarly, a hypothetical rollback
is not evidence that old retained data or billing was removed.

## Pre-deployment ownership and stop checklist

- [ ] The actual AWS project/account and `eu-north-1` are accessible
      with **separate explicit authorization**.
- [ ] The account owner confirms Free Plan eligibility, service pricing,
      outstanding/restarted charges and a safe billing review process.
- [ ] Budget alerts are configured if available, with clear understanding
      that **alerts are not hard spending limits**.
- [ ] The exact stack name, table name, resource ID and intended owner
      are recorded privately; no account number or live data in public Git.
- [ ] Data classification, whether any real user data exists, retention
      requirements and any necessary backup/recovery plan are documented.
- [ ] A separate reviewer approves any irreversible or cost-incurring
      action. IAM permissions must remain least-privilege.
- [ ] There is a written exit plan for both stack and **all** retained
      physical resources, including possible tables from replacement.
- [ ] The first live change set is reviewed under the
      [exact-identity approval gate](../change-set-approval-gate.md).

**If any check fails: NO-GO.** No Paid Plan upgrade, resource changes,
deployment or deletion should be inferred from this runbook.

## Future inventory procedure (read-only, not run)

Once an authorized stack exists, use AWS Console or strictly read-only
CloudFormation and DynamoDB requests to compare **both** the stack
resource mapping and actual physical table inventory in the intended
account/region. A resource absent from CloudFormation after a stack
deletion may still exist in DynamoDB.

The following examples require a **separately authorized** AWS identity
and are **not executed in this PR**:

```powershell
aws cloudformation list-stack-resources --stack-name CloudOps-dev --region eu-north-1
aws dynamodb describe-table --table-name CloudOpsTasks-dev --region eu-north-1 --query "Table.{Name:TableName,Status:TableStatus,Arn:TableArn}"
```

- The stack query may fail after stack deletion or return only
  historical entries; **do not treat that error as proof of deletion**.
- Examine actual DynamoDB table existence and owners even if the
  CloudFormation stack no longer appears. A replacement could leave
  another old physical resource; names/IDs must be reconciled with
  dated stack events and the approval record.
- Check cost usage via the **billing owner's** read-only billing view.
  Never conclude "free" from `PAY_PER_REQUEST`, empty item count or
  the absence of an alarm.
- Store sanitized results in a private operations record and reference
  only non-sensitive evidence in a public PR.

## Approval checklist before any future cleanup

1. **Inventory:** exact AWS account/region, physical table ARN/name,
   whether it belongs to a stack, tags, any replacement history,
   age, current billing signals and owner.
2. **Data protection:** determine whether retention is intentional,
   whether data must be preserved, and whether export/backup is required
   and affordable. Verify the owner can recover it if needed.
3. **Change impact:** identify dependent consumers, permissions,
   downtime, recreation or name-collision risks, and whether the action
   would affect `dev` only. Never assume a retained table is disposable.
4. **Independent decision:** owner plus separately authorized approver
   agree on **keep, archive or remove** for every physical resource;
   confirm cost and audit requirements before proceeding.
5. **Execution:** a **separate authorized** change/runbook will specify
   approved operations and rollback. This document intentionally
   supplies **no delete-table, delete-stack or destructive command**.
6. **Aftercare:** verify the table's actual physical state and billing
   impact separately, update evidence and mark whether the result
   was *offline designed* or *AWS observed*.

## Offline tabletop: retained table

Without accessing AWS:
1. Read the actual table attributes in
   [template.yaml](../../infrastructure/template.yaml).
2. Imagine a future authorized `CloudOps-dev` stack is removed
   and a DynamoDB table named `CloudOpsTasks-dev` remains.
3. State why `Retain` explains that outcome and why stack
   deletion cannot be treated as cost cleanup.
4. Identify the *minimum evidence* the billing owner and data owner
   would need before deciding what to do with the table.
5. Record a **BLOCK** if any proposed response includes unapproved
   destructive steps, paid features or a claim that the table is gone
   without a physical inventory.

**Acceptance:** a reviewed and dated **hypothetical** checklist, not
a performed AWS cleanup or proof of zero cost.

## Primary AWS references

- [CloudFormation DeletionPolicy](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-attribute-deletionpolicy.html)
- [CloudFormation UpdateReplacePolicy](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-attribute-updatereplacepolicy.html)
- [CloudFormation stack deletion](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/cfn-console-delete-stack.html)
- [DynamoDB on-demand capacity](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/on-demand-capacity-mode.html)
