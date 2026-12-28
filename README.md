# ☁️ CloudOps Platform

**AWS DevOps engineering portfolio | Infrastructure as Code · Secure CI/CD · IAM automation · Deployment reliability**

[![Validate Infrastructure](https://github.com/iDunklet/cloudops-platform/actions/workflows/validate-infrastructure.yaml/badge.svg)](https://github.com/iDunklet/cloudops-platform/actions/workflows/validate-infrastructure.yaml)
[![Validate IAM Policies](https://github.com/iDunklet/cloudops-platform/actions/workflows/validate-iam.yaml/badge.svg)](https://github.com/iDunklet/cloudops-platform/actions/workflows/validate-iam.yaml)

CloudOps Platform is an incremental AWS DevOps portfolio project that treats infrastructure, security policies, and release validation as code. The goal is to demonstrate practical engineering workflows—from pull-request checks and least-privilege policy design to controlled deployments and operational reliability.

> [!IMPORTANT]
> **Current status: validation and deployment simulation only.** GitHub Actions generates and validates deployment plans but **does not authenticate to AWS, deploy CloudFormation stacks, or create AWS resources**. AWS OIDC federation and real deployments are planned, not implemented.

| Project detail | Value |
| --- | --- |
| Repository | [`iDunklet/cloudops-platform`](https://github.com/iDunklet/cloudops-platform) |
| Target AWS Region | `eu-north-1` |
| Infrastructure environments | `dev`, `prod` (planned) |
| GitHub approval environment | `dev-change-set-approval` (a review gate, not another AWS stack) |
| Infrastructure as Code | AWS CloudFormation |
| CI/CD | GitHub Actions |
| Validation | Python `unittest`, custom IAM checks, `cfn-lint` |
| Deployment status | **Simulation only — no AWS resources created** |

## Contents

- [Architecture](#architecture)
- [What is implemented](#what-is-implemented)
- [Technology stack](#technology-stack)
- [Quick start](#quick-start)
- [CI/CD workflows](#cicd-workflows)
- [Deployment simulation](#deployment-simulation)
- [Security design](#security-design)
- [Repository structure](#repository-structure)
- [Troubleshooting](#troubleshooting)
- [Operational runbooks](#operational-runbooks)
- [AWS cost and safety](#aws-cost-and-safety)
- [Roadmap](#roadmap)

## Architecture

The project deliberately separates the **implemented validation/simulation path** from the **planned AWS deployment path**.

### Current architecture — implemented

```mermaid
flowchart TD
    DEV[Developer] --> PR[Pull request targeting main]
    PR --> CI[GitHub Actions CI]
    CI --> CFN[CloudFormation lint]
    CI --> IAM[IAM security validation]
    CI --> TEST[Python unit and integration tests]
    CFN --> REVIEW[Review and merge after required checks]
    IAM --> REVIEW
    TEST --> REVIEW

    MANUAL[Manual workflow_dispatch] --> ENV[Select dev or prod]
    ENV --> PLAN[Generate simulation-only deployment plan]
    PLAN --> VALIDATE[Validate template, plan, IAM, and tests]
    VALIDATE -->|dev only| PREVIEW[Generate offline deployment preview]
    VALIDATE -->|prod| ARTIFACT[Upload JSON plan artifact]
    PREVIEW --> ARTIFACT
    ARTIFACT --> SUMMARY[GitHub Actions run summary]
```

**How it works today:**

- Pull requests and pushes to `main` trigger automated validation workflows.
- A separate, manually started GitHub Actions workflow accepts `dev` or `prod` as input.
- The workflow generates a simulation-only JSON deployment plan, validates the CloudFormation template, IAM policies and Python tests, then generates an additional **offline preview for `dev` only**.
- If required checks pass, the workflow uploads an artifact: `dev` contains both the plan and preview; `prod` contains the plan only.
- A workflow summary reports the selected environment, expected stack and execution-role names, and validation outcomes.
- **No AWS credentials are requested or used by these workflows.** The generated plan is not executed against AWS.

### Future architecture — planned, not deployed

```mermaid
flowchart TD
    MAIN[Reviewed main commit] --> PREP[dev environment / preparer OIDC role]
    PREP --> CHANGE[Create and inspect exact CloudFormation change set]
    CHANGE --> GATE[dev-change-set-approval / manual review]
    GATE --> EXECUTOR[Executor OIDC role]
    EXECUTOR --> CFN[Revalidate and execute approved change set]
    CFN --> EXEC[CloudFormation service role]
    EXEC --> TABLE[Amazon DynamoDB table]
    CFN --> VERIFY[Deployment verification and rollback controls]
```

The [inactive change-set pipeline blueprint](docs/change-set-pipeline.md) specifies the planned approval process. Development **preparer and executor role definitions exist as offline code**, with distinct OIDC environment trust policies and matching dev change-set name restrictions. They have not been provisioned; no live approval enforcement or AWS deployment is active. The GitHub approval environment is a job-control boundary, not a third infrastructure environment.

See the [AWS readiness checklist](docs/aws-readiness.md) for the dated,
sanitized preflight results and [ADR 0003](docs/adr/0003-solo-maintainer-dev-approval.md)
for the proposed dev-only solo-maintainer approval option. The original
independent-review requirement remains in force pending explicit acceptance
of the proposed exception. Neither document authorizes deployment.

IAM permissions and OIDC trust policies are already maintained and tested **as repository files**. The corresponding AWS roles, identity provider, deployment integration, and infrastructure stacks have **not** been provisioned by this project.

## What is implemented

| Capability | Current implementation |
| --- | --- |
| Infrastructure as Code | CloudFormation template for a DynamoDB tasks table |
| Environment configuration | `dev` and `prod` parameters and environment-specific IAM policy definitions |
| Cost-aware table definition | DynamoDB `PAY_PER_REQUEST` billing mode; retention policies specified in the template |
| Infrastructure validation | `cfn-lint` in CI and local checks |
| IAM security automation | Project-specific SEC001–SEC008 checks, IAM trust validation, and OIDC role-separation tests |
| Deployment plan generation | Environment-specific, simulation-only JSON plan |
| Deployment plan validation | Plan consistency checks against template, region, environment, stack, role, and resource naming |
| Offline change-set review contract | Synthetic metadata format and fail-closed identity/fingerprint checks ([design](docs/change-set-review-contract.md)); **not** AWS review or approval |
| Automated tests | Python unit, CLI integration, IAM parity, and workflow security tests (see CI for the current count) |
| Deployment simulation | Manual GitHub Actions workflow, dev-only offline preview, gated artifact upload, and run summary; a manual `dev` run and its two JSON artifacts have been verified |
| Developer experience | Shared pinned dependencies and one-command local validation |

### Infrastructure resource defined in code

`infrastructure/template.yaml` describes an `AWS::DynamoDB::Table` resource named `TasksTable` with:

- A table name derived from the selected environment: `CloudOpsTasks-dev` or `CloudOpsTasks-prod`.
- A string partition key named `id`.
- `PAY_PER_REQUEST` billing.
- `DeletionPolicy: Retain` and `UpdateReplacePolicy: Retain`.

**This is a template definition, not an already deployed DynamoDB table.**

## Technology stack

| Technology | Purpose |
| --- | --- |
| AWS CloudFormation | Declarative infrastructure definition |
| Amazon DynamoDB | Planned infrastructure resource |
| AWS IAM | Least-privilege deployment and execution role policy design |
| GitHub OIDC | Planned temporary AWS credential federation |
| GitHub Actions | Pull-request checks and manual deployment simulation |
| GitHub Environments | `dev`/`prod` workflow environment selection |
| Python | Plan generation, security checks, and automated tests |
| `unittest` | Unit and CLI integration testing |
| `cfn-lint` | CloudFormation template linting |
| PyYAML | CloudFormation-aware template parsing in the plan validator |

## Quick start

You can validate the repository locally **without an AWS account, AWS CLI, or AWS credentials**.

### Prerequisites

- Git
- Python **3.13** (the version used in GitHub Actions; a compatible newer version may also work)

The repository pins development tools in `requirements-dev.txt`:

```text
cfn-lint==1.61.0
PyYAML==6.0.4
```

### Windows PowerShell

```powershell
git clone https://github.com/iDunklet/cloudops-platform.git
cd cloudops-platform

python -m venv .venv
.\.venv\Scripts\Activate.ps1

python -m pip install -r requirements-dev.txt
python -m pip check
python -m scripts.check
```

If PowerShell prevents virtual environment activation, you can invoke its Python executable directly instead:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m scripts.check
```

### macOS / Linux

```bash
git clone https://github.com/iDunklet/cloudops-platform.git
cd cloudops-platform

python3.13 -m venv .venv
source .venv/bin/activate

python -m pip install -r requirements-dev.txt
python -m pip check
python -m scripts.check
```

### What does the one-command checker do?

Run from the repository root:

```bash
python -m scripts.check
```

The command runs, in order:

1. `cfn-lint infrastructure/template.yaml infrastructure/bootstrap/iam-dev.yaml` — CloudFormation linting of the application and IAM bootstrap templates.
2. `python scripts/validate_iam.py` — IAM policy and trust-policy validation.
3. `python -m unittest discover -s tests -t . -p "test_*.py" -v` — all Python unit and integration tests.

It prints a summary and returns a nonzero exit code if any check fails. The checker **does not deploy or contact AWS**.

## CI/CD workflows

| Workflow | Trigger | Purpose |
| --- | --- | --- |
| [Validate Infrastructure](.github/workflows/validate-infrastructure.yaml) | Push and pull request targeting `main` | Lint the CloudFormation template |
| [Validate IAM Policies](.github/workflows/validate-iam.yaml) | Push and pull request targeting `main` | Validate IAM policies and run Python tests |
| [Deploy Infrastructure](.github/workflows/deploy-infrastructure.yaml) | Manual `workflow_dispatch` | **Simulate** a deployment; publish a validated JSON plan for either environment and an additional offline preview for `dev` |

All three workflows install the same pinned packages from `requirements-dev.txt`. They run on GitHub-hosted Ubuntu runners using Python 3.13. Workflow permissions are scoped to `contents: read`; jobs also have timeout and concurrency settings.

> [!NOTE]
> The workflow named **Deploy Infrastructure** currently performs a **deployment preview/simulation**, not a real AWS deployment.

## Deployment simulation

### Run a simulation in GitHub Actions

1. Open the repository's [Actions tab](https://github.com/iDunklet/cloudops-platform/actions).
2. Select **Deploy Infrastructure**.
3. Choose **Run workflow**.
4. Select `dev` or `prod`, then start the run.
5. Review the **CloudOps Deployment Preview** summary.
6. If all checks succeed, use the **Deployment Artifact** link in the run summary to download the `cloudops-deployment-plan-<environment>` ZIP artifact. The summary also records its artifact SHA-256 digest; the archive expires after seven days.
7. For `dev`, verify both `deployment-plan.json` and `deployment-preview.json` are present. For `prod`, verify `deployment-plan.json` is present and the dev-only preview step is skipped.

Artifacts are retained for **7 days**. They are **offline simulation outputs**, not real AWS CloudFormation change sets or stack deployment results.

A manually triggered `dev` simulation has completed successfully, and both JSON files were confirmed in its artifact. This validates the CI/CD packaging flow; it does not demonstrate a live AWS deployment.

### Plan content

For `dev`, the generated plan contains the following fields:

```json
{
  "environment": "dev",
  "region": "eu-north-1",
  "stack_name": "CloudOps-dev",
  "execution_role_name": "CloudOps-CfnExecution-dev",
  "template": "infrastructure/template.yaml",
  "parameters": {
    "Environment": "dev"
  },
  "mode": "simulation"
}
```

For `prod`, the environment-specific names and parameter use `prod`; the mode remains `simulation`.

The validation code rejects unexpected regions, environments, deployment modes, template paths, stack names, and execution-role names. It also checks selected details of the CloudFormation template, including the DynamoDB table definition and its expected naming pattern.

### Offline development preview

For `dev`, `scripts/deployment/preview.py` produces `deployment-preview.json`. It records the target stack, region, environment, parameters, execution-role name, and a SHA-256 fingerprint of the local CloudFormation template. It explicitly reports:

```json
{
  "mode": "offline-preview",
  "change_set_status": "not_created",
  "requires_manual_approval": true,
  "aws_api_calls_performed": false
}
```

This is an excerpt, not the complete output. It **does not describe actual AWS resource changes**, since CloudFormation has not been contacted. The preview CLI accepts `dev` only. To run it locally:

```powershell
$env:PYTHONPATH = "scripts"
python -m deployment.preview --environment dev
```

**Safety invariant:** The simulation does not authenticate to AWS, create or execute a CloudFormation change set, or deploy a stack.

## Security design

The development IAM bootstrap template has offline
[policy parity tests](tests/iam/test_policy_parity.py) to catch drift
from the checked-in JSON policy documents. No IAM roles are active in AWS.


Security controls are defined and tested before any real AWS access is introduced.

- **Least privilege:** CloudFormation and `iam:PassRole` permissions are restricted to expected operations and role resources.
- **Environment separation:** Distinct `dev` and `prod` IAM policy definitions and OIDC trust policies.
- **Separation of duties:** Dev change-set preparation, post-review execution and CloudFormation service permissions have distinct role definitions. Approval enforcement is **not** implemented yet.
- **Temporary credentials (planned):** GitHub OIDC is intended to replace long-lived AWS access keys when AWS deployment integration is implemented.
- **Defense in depth:** Repository checks, unit tests, trust-policy validation, and review processes complement each other.

### Automated IAM security rules

| Rule | Purpose |
| --- | --- |
| SEC001 | Reject action wildcards such as `*`, `dynamodb:*`, and `?` |
| SEC002 | Reject resource wildcards except the exact CloudFormation stack ARN suffix |
| SEC003 | Reject wildcard resources for `iam:PassRole` |
| SEC004 | Detect references to resources from the opposite environment |
| SEC005 | Validate required CloudFormation stack permissions |
| SEC006 | Validate required `iam:PassRole` permissions and service restrictions |
| SEC007 | Reject unsafe IAM policy structures and unexpected CloudFormation execution-role trust |
| SEC008 | Enforce non-overlapping dev change-set preparation and execution IAM policies |

OIDC trust-policy checks additionally validate the expected provider, GitHub repository, environment, audience, and STS action.

These are **project-specific checks**, not a complete IAM policy-analysis or cloud-security solution.

Read [GitHub OIDC Security Design](docs/oidc-security-design.md) for the threat model and intended role separation.

## Repository structure

```text
cloudops-platform/
├── .github/
│   ├── actions/setup-validation/action.yml
│   ├── workflows/
│   │   ├── deploy-infrastructure.yaml
│   │   ├── validate-iam.yaml
│   │   └── validate-infrastructure.yaml
│   └── PULL_REQUEST_TEMPLATE.md
├── infrastructure/
│   ├── bootstrap/iam-dev.yaml
│   ├── iam/
│   │   ├── cloudformation-execution/
│   │   └── github-deployment/
│   └── template.yaml
├── scripts/
│   ├── deployment/              # Plan, validation, offline preview
│   ├── iam_checks/              # IAM security rules and fixtures
│   ├── shared/                  # Config and CloudFormation YAML parser
│   ├── check.py
│   └── validate_iam.py
├── tests/
│   ├── deployment/
│   ├── iam/
│   ├── workflows/
│   ├── tooling/
│   └── helpers.py
├── docs/                       # Architecture and security designs
├── .editorconfig
├── CONTRIBUTING.md
├── requirements-dev.txt
└── README.md
```

See [Architecture](docs/architecture.md) and [Contributing](CONTRIBUTING.md)
for ownership boundaries, test locations and developer guidance.

## Troubleshooting

### `Missing cfn-lint`

Activate your project virtual environment and install the pinned dependencies:

```bash
python -m pip install -r requirements-dev.txt
python -m scripts.check
```

### Python package dependency conflicts

Use the versions committed in `requirements-dev.txt` and inspect the environment with:

```bash
python -m pip check
```

Do not combine `cfn-lint==1.61.0` with `PyYAML==6.0.2`; the project uses `PyYAML==6.0.4` to satisfy the declared dependency requirements.

### A test or validation step fails

Run `python -m scripts.check` from the repository root. Read the name of the failing check and the corresponding error output. A failure is not an instruction to bypass validation.

### PowerShell 5.1 produces unreadable JSON

Windows PowerShell 5.1 can write UTF-16 when using output redirection (`>`). The deployment-plan validator expects UTF-8. Avoid redirecting the generator's output with `>` in that environment. The GitHub Actions simulation uses Bash on Ubuntu, where the generated JSON is UTF-8.

For a local UTF-8 plan, from the repository root in PowerShell:

```powershell
$env:PYTHONPATH = "scripts"
python -c "import json; from pathlib import Path; from deployment.plan import build_deployment_plan; Path('deployment-plan.json').write_text(json.dumps(build_deployment_plan('dev'), indent=2), encoding='utf-8')"
python -m deployment.validate --plan deployment-plan.json
```

This produces and validates a **simulation plan only**.

## Operational runbooks

The [offline runbook index](docs/runbooks/README.md) contains a
[dev incident diagnosis and tabletop guide](docs/runbooks/dev-incident-response.md)
and a [retained DynamoDB resource/cost checklist](docs/runbooks/dev-retained-resources.md).
These are **pre-deployment documentation**, not tested AWS recovery procedures.

## AWS cost and safety

**Current state:** Local validation and the GitHub Actions deployment simulation do not make AWS API deployment calls or provision AWS resources.

**When real deployment is introduced:** AWS charges may apply. Review service pricing, use least-privilege IAM, add cost guardrails and deployment approvals, and inspect CloudFormation changes before execution. The DynamoDB resource defined in `infrastructure/template.yaml` uses retention policies, so deleting a future CloudFormation stack may **not** delete the DynamoDB table or stop associated charges.

The AWS account ID currently present in Python configuration is an example placeholder; do not treat it as a connected account or an indicator of deployed infrastructure. Before any future CloudFormation cleanup, use the [retained-resource ownership and cost checklist](docs/runbooks/dev-retained-resources.md); `Retain` means the table may survive stack deletion or replacement.

## Roadmap

This work is organized as incremental, reviewable issues in [Linear](https://linear.app/hugopalacin/project/cloudops-platform-aws-devops-professional-c78792c8cb2a), with practical engineering outcomes aligned to AWS DevOps Engineer – Professional skills.

### Foundation and developer experience

- [x] Define the CloudFormation foundation and environment-specific IAM policy files.
- [x] Add security rules, deployment-plan validation, and regression tests.
- [x] Build a manual deployment simulation and artifact publishing.
- [x] Centralize development dependencies and local checks.
- [x] Establish onboarding documentation and architecture descriptions (maintained as implementation evolves).
- [x] Pin external GitHub Actions to immutable commit SHAs and configure Dependabot.
- [x] Add an offline `dev` deployment preview, artifact packaging, and workflow-order regression test.
- [x] Add an inactive two-stage CloudFormation change-set workflow blueprint with fail-closed regression tests.

### Secure deployment automation

- [x] Document cost-safe AWS OIDC bootstrap and dev deployment design (documentation only).
- [ ] Complete AWS account/project setup and cost-control verification before provisioning.
- [x] Document protected CloudFormation change-set preparation and post-inspection approval architecture ([blueprint](docs/change-set-pipeline.md)).
- [ ] Resolve the dev-only solo-maintainer [approval design](docs/adr/0003-solo-maintainer-dev-approval.md), verify the actual gate and bind approval to the exact reviewed change set.
- [ ] Implement protected CloudFormation deployment with real, reviewable change sets after AWS access and approval.
- [ ] Add deployment verification and failure/rollback handling.

### Reliability and observability

- [ ] Add CloudWatch observability with budget guardrails.
- [ ] Document incident response and test failure scenarios.

### AI-assisted operations and portfolio evidence

- [ ] Optionally prototype a read-only CI/CD failure investigator after AWS deployment and operations milestones.
- [ ] Publish portfolio evidence and a certification-domain coverage map.

## AI-assisted engineering context

This repository includes [shared agent instructions](AGENTS.md), an [AI context index](docs/ai-context/README.md), a [simulated LLM Council review protocol](docs/ai-context/LLM_COUNCIL.md), and a [ChatGPT project setup guide](docs/ai-context/CHATGPT_PROJECT_SETUP.md). Technical truth comes from current files and verified CI/PR evidence, not from stale snapshots.

## Engineering approach

CloudOps Platform is built through small feature branches, meaningful commits, automated checks, and reviewed pull requests. The emphasis is on **verifiable implementation rather than claims of infrastructure that has not been deployed**.

**Status:** Active development · **AWS Region:** `eu-north-1` · **Deployment mode:** Simulation only

> [!NOTE]
> Live AWS deployment remains blocked pending the project/account setup, reviewed OIDC roles and billing safeguards. Do not mistake the checked-in IAM policy JSON or the preview artifact for active AWS permissions or provisioned infrastructure.
