# CloudOps code architecture

This document describes the **implemented code**, not a live AWS deployment.

## Components and ownership

| Location | Responsibility |
| --- | --- |
| `infrastructure/template.yaml` | CloudFormation application stack: DynamoDB TasksTable |
| `infrastructure/bootstrap/iam-dev.yaml` | Offline-reviewed IAM and OIDC resource definitions |
| `infrastructure/iam/` | JSON IAM trust / permission policy fixtures |
| `scripts/shared/config.py` | AWS region, environment allowlist, naming, repository paths |
| `scripts/shared/cloudformation.py` | CloudFormation-aware YAML parser and source bytes |
| `scripts/deployment/` | Build/validate simulation plans, generate offline previews and validate synthetic dev review contracts (no AWS) |
| `scripts/iam_checks/` | Specialized IAM and OIDC policy validators |
| `scripts/validate_iam.py` | CLI orchestration for JSON policy checks |
| `scripts/check.py` | Local validation runner, no AWS access |
| `tests/` | Unit, CLI, IAM, workflow and tooling regression tests |
| `docs/runbooks/` | Offline incident triage and retained-resource cleanup review (no AWS operations) |
| `.github/actions/setup-validation/` | Shared CI Python and pinned dependency setup |

## Why the boundaries matter

- Deployment imports general settings from `scripts/shared/`, not from the
  IAM validator. IAM fixtures keep the placeholder account ID
  `123456789012` and are **never** a runtime account source.
- Only `scripts/shared/cloudformation.py` interprets CloudFormation `!Sub`
  and other intrinsic tags for Python validation. It does **not** evaluate
  CloudFormation expressions or contact AWS.
- CLI interfaces remain compatible: `python -m deployment.plan`,
  `python -m deployment.validate` and `python -m deployment.preview`
  still produce the same plan/preview JSON contract.
- All existing tests moved out of `scripts/` to make responsibilities
  obvious. CI discovers them with
  `python -m unittest discover -s tests -t .`.
- IAM policy parity tests guard against drift between the JSON reference
  documents and the CloudFormation dev IAM bootstrap template.

## Validation flow

```mermaid
flowchart TD
    SOURCE[Reviewed source changes] --> CI[GitHub Actions validation]
    CI --> SETUP[Shared composite validation setup]
    SETUP --> LINT[CloudFormation cfn-lint]
    SETUP --> POLICY[IAM JSON validation]
    SETUP --> TESTS[Python unit + integration tests]
    MANUAL[Manual simulation] --> PLAN[Build simulation plan]
    PLAN --> VALIDATE[Validate template and IAM]
    VALIDATE --> PREVIEW[Optional dev offline preview]
    PREVIEW --> ARTIFACT[Upload JSON artifact]
```

There is no AWS authentication, CloudFormation change-set creation or
deployment in these workflows. The protected change-set architecture under
`docs/blueprints/` remains **inactive** and requires separate security
and billing approval before activation.
