# Offline dev change-set review contract (PR #46)

**Status:** synthetic metadata validation only. **No live Change Set, AWS API calls, GitHub approval, OIDC credentials or deployment**. This module is not an execution gate and must never be treated as permission to deploy.

## Why this exists

The [inactive change-set blueprint](change-set-pipeline.md) requires the preparer and executor to refer to **exactly the same reviewed change set**. Before any AWS integration, we can regression-test the representation and fail-closed consistency checks. It is intentionally implemented under `scripts/deployment/`, not under an active GitHub workflow.

## Contract v1

The example [synthetic dev fixture](../tests/fixtures/change-set-review-dev.json) contains:

| Field | Meaning |
| --- | --- |
| `schema_version` | Fixed integer `1`. |
| `mode`, `source` | Exactly `offline-contract-validation`, `synthetic-fixture`. |
| `approval_status`, `change_set_status` | Exactly `not_approved`, `not_created`; never a real AWS status. |
| `aws_api_calls_performed` | Exactly JSON boolean `false`. |
| `environment`, `region`, `stack_name` | Exactly `dev`, `eu-north-1`, `CloudOps-dev`. |
| `account_id` | 12 digits; example `123456789012` is deliberately fictional. |
| `change_set_arn` | Canonical, syntactically valid CloudFormation dev change-set ARN; **synthetic, never created**. |
| `commit_sha` | Full lowercase 40-hex commit hash; synthetic in fixture. |
| `template_sha256` | Lowercase 64-hex digest of the local `infrastructure/template.yaml` **raw bytes** at fixture creation. |

The validator rejects missing or additional fields, wrong types, malformed or inconsistent ARN/region/account, hash mismatches, unsupported environment, duplicate JSON keys, nonstandard JSON constants and oversized input. It **does not** verify that an ARN exists, that the synthetic commit exists or that any human approved anything.

## Run locally

From the repository root, after installing `requirements-dev.txt`, run:

```powershell
$env:PYTHONPATH = "scripts"
python -m deployment.review_contract \
    --contract tests/fixtures/change-set-review-dev.json \
    --expected-account-id 123456789012 \
    --expected-change-set-arn "arn:aws:cloudformation:eu-north-1:123456789012:changeSet/cloudops-dev-example/123e4567-e89b-12d3-a456-426614174000" \
    --expected-commit-sha 0123456789abcdef0123456789abcdef01234567
```

**PowerShell:** use a single line or replace each trailing `\` with PowerShell's backtick continuation. The CLI hashes the checked-out template bytes and compares them with the fixture, and compares other fields with **separately supplied expected values**. It prints an explicit **NOT approved** message on success. A changed template requires review and regeneration of the fixture digest; do not bypass the check.

For automated checks:

```powershell
python -m scripts.check
```

## Limitations and future activation blockers

- The example account, commit and ARN are fake. Do not copy this record into real change-set execution logic.
- Matching fields is only a **consistency check**. Untrusted input can be altered together; exact expected values must come from separate trusted, immutable sources.
- A future active implementation must obtain actual AWS `DescribeChangeSet` evidence, verify **StackId/StackName**, change-set status and complete paginated resource changes, validate template provenance, re-fetch immediately before execution, and cryptographically or operationally bind the approved artifact to the exact commit/change-set/account/region.
- An enforceable **independent human approval** must follow real inspection, with GitHub protection capabilities verified for the repository. This PR implements none of this.
- Approval, AWS authentication and execution require a **different, explicitly authorized PR** and verified account/billing safeguards.

See [AWS change-set ARN examples](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/using-cfn-updating-stacks-changesets-execute.html) and the [AWS CloudFormation service authorization reference](https://docs.aws.amazon.com/service-authorization/latest/reference/list_cloudformation.html).
