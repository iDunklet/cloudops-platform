# ☁️ CloudOps Platform

**An AWS DevOps portfolio project focused on Infrastructure as Code, secure CI/CD pipelines, IAM security automation, and operational reliability.**

## 📌 Project Overview

CloudOps Platform demonstrates how cloud infrastructure can be defined, validated, secured, and eventually deployed using modern DevOps engineering practices.

The project uses **AWS CloudFormation, GitHub Actions, Python, AWS IAM, and OpenID Connect (OIDC)** to build a controlled infrastructure delivery pipeline.

The main engineering principles are:

- Infrastructure as Code
- Automated validation and testing
- Least-privilege access
- Development and production environment isolation
- Secure authentication without long-lived AWS credentials
- Controlled deployments and operational reliability

> **Project status:** Active development. Infrastructure validation, IAM security automation, and deployment simulation are implemented. AWS authentication and real infrastructure deployment are not yet configured.

**AWS Region:** `eu-north-1`

## 🏗️ Architecture

The project separates infrastructure validation, deployment authorization, and infrastructure execution.

### Planned Deployment Architecture

```text
Developer
    |
    v
GitHub Pull Request
    |
    v
GitHub Actions CI
    |
    +-- CloudFormation linting
    +-- IAM security validation
    +-- Python unit tests
    |
    v
Protected main branch
    |
    v
Manual Deployment Workflow
    |
    v
GitHub Environment (dev / prod)
    |
    v
GitHub OIDC
    |
    v
AWS Deployment IAM Role
    |
    +-- Restricted CloudFormation permissions
    +-- Restricted iam:PassRole
    |
    v
CloudFormation Execution Role
    |
    v
AWS CloudFormation Stack
    |
    v
Amazon DynamoDB
```

**Current implementation:** The CI validation and manual deployment simulation are implemented. The IAM policies and OIDC trust policies are maintained and tested as code, but the corresponding AWS identities and deployment integration are not yet configured.

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| AWS CloudFormation | Infrastructure as Code |
| Amazon DynamoDB | Serverless database resource |
| GitHub Actions | CI/CD automation |
| GitHub Environments | Deployment environment separation |
| AWS IAM | Least-privilege authorization design |
| GitHub OIDC | Planned temporary AWS credential federation |
| Python | Security validation and automated testing |
| `unittest` | Regression testing |
| `cfn-lint` | CloudFormation template validation |
| Git / GitHub | Version control and pull-request workflow |

## ✅ Implemented Features

### Infrastructure as Code

- CloudFormation template defining a DynamoDB table
- `dev` and `prod` environment parameters
- DynamoDB on-demand billing configuration
- Resource retention policies
- CloudFormation template validation with `cfn-lint`

### CI/CD Automation

- Automated infrastructure validation workflow
- Automated IAM security validation workflow
- Python unit tests executed through GitHub Actions
- Manual deployment simulation supporting `dev` and `prod`
- Workflow concurrency controls
- Job execution timeouts
- Restricted GitHub Actions permissions

### IAM Security Automation

- Separate IAM policy definitions for development and production
- Separate GitHub deployment and CloudFormation execution role policies
- Environment-specific OIDC trust policies
- Modular Python security validation
- Automated regression tests for IAM permissions and OIDC trust restrictions

### Repository Organization

- Infrastructure policies grouped by role responsibility
- Reusable Python security validation modules
- Separate test modules
- Security architecture documentation

## 🔐 Security Design

Security is a core component of CloudOps Platform.

The project follows these principles:

**Least privilege:** IAM permissions should allow only the actions required by each role.

**Separation of duties:** GitHub deployment roles initiate CloudFormation operations, while CloudFormation execution roles manage infrastructure resources.

**Environment isolation:** Development and production have separate IAM policy definitions and deployment environments.

**Temporary credentials:** The planned AWS integration uses GitHub OIDC instead of storing permanent AWS access keys.

**Defense in depth:** IAM validation, unit tests, GitHub environment protections, and pull-request reviews provide complementary security controls.

### Automated IAM Security Rules

| Rule | Purpose |
|---|---|
| SEC001 | Reject unrestricted `Action: "*"` |
| SEC002 | Reject unrestricted `Resource: "*"` |
| SEC003 | Reject wildcard resources for `iam:PassRole` |
| SEC004 | Detect references to resources from the opposite environment |
| SEC005 | Validate required CloudFormation stack permissions |
| SEC006 | Validate required `iam:PassRole` permissions and service restrictions |

These checks are project-specific security controls, not a complete IAM policy analysis engine.

OIDC trust validation also checks the expected provider, repository, environment, audience, and STS action.

For additional details, see [OIDC Security Design](docs/oidc-security-design.md).

## 📂 Repository Structure

```text
cloudops-platform/
├── .github/
│   └── workflows/
│       ├── deploy-infrastructure.yaml
│       ├── validate-iam.yaml
│       └── validate-infrastructure.yaml
│
├── docs/
│   └── oidc-security-design.md
│
├── infrastructure/
│   ├── template.yaml
│   └── iam/
│       ├── cloudformation-execution/
│       │   ├── cloudformation-dev-execution-permissions.json
│       │   ├── cloudformation-execution-trust-policy.json
│       │   └── cloudformation-prod-execution-permissions.json
│       │
│       └── github-deployment/
│           ├── github-dev-deployment-permissions.json
│           ├── github-dev-trust-policy.json
│           ├── github-prod-deployment-permissions.json
│           └── github-prod-trust-policy.json
│
├── scripts/
│   ├── iam_checks/
│   │   ├── __init__.py
│   │   ├── cloudformation.py
│   │   ├── common.py
│   │   ├── config.py
│   │   ├── oidc.py
│   │   └── passrole.py
│   │
│   ├── test_github_oidc_trust.py
│   ├── test_iam_policy_rules.py
│   └── validate_iam.py
│
├── .gitignore
└── README.md
```

## 🔄 CI/CD Workflows

### 1. Infrastructure Validation

**Workflow:** `.github/workflows/validate-infrastructure.yaml`

Runs on pushes and pull requests targeting `main`.

The workflow:

1. Checks out the repository.
2. Configures Python.
3. Installs a pinned version of `cfn-lint`.
4. Validates `infrastructure/template.yaml`.
5. Reports success or failure.

### 2. IAM Security Validation

**Workflow:** `.github/workflows/validate-iam.yaml`

Runs automated IAM validation and Python unit tests.

It checks IAM policy restrictions, environment isolation, CloudFormation permissions, PassRole restrictions, and OIDC trust policies.

### 3. Deployment Simulation

**Workflow:** `.github/workflows/deploy-infrastructure.yaml`

This workflow is started manually using GitHub Actions.

It supports selecting:

- `dev`
- `prod`

The workflow validates the infrastructure and IAM policies, then displays deployment configuration such as the target environment, stack name, execution role name, and AWS region.

**Important:** Deployment is currently simulation-only. The workflow does not request AWS credentials or create AWS resources.

## 🧪 Local Validation

### Requirements

- Python
- Git
- Optional: `cfn-lint` for local CloudFormation validation

### Run IAM Validation

From the repository root:

```bash
python scripts/validate_iam.py
```

### Run Unit Tests

```bash
python -m unittest discover -s scripts -p "test_*.py" -v
```

### Validate CloudFormation

Install the version used by CI:

```bash
python -m pip install cfn-lint==1.61.0
```

Run:

```bash
cfn-lint infrastructure/template.yaml
```

These commands validate project configuration locally without deploying AWS resources.

## 🚧 Planned Features

- Configure GitHub OIDC federation in AWS
- Provision development deployment and execution roles
- Enable controlled CloudFormation deployment to `dev`
- Introduce deployment verification and rollback procedures
- Implement CloudWatch monitoring and alarms
- Add operational troubleshooting documentation
- Introduce a controlled production deployment process

## 📈 Roadmap

### Phase 1 — Infrastructure Foundation

- [x] Create the CloudFormation template
- [x] Define development and production environments
- [x] Implement infrastructure validation
- [x] Add manual deployment simulation

### Phase 2 — Security Automation

- [x] Define environment-specific IAM policies
- [x] Define GitHub OIDC trust policies
- [x] Implement IAM security validation rules
- [x] Add automated IAM and OIDC tests
- [x] Modularize Python security validation
- [x] Organize IAM policies by role responsibility

### Phase 3 — Deployment Automation

- [ ] Configure AWS OIDC federation
- [ ] Provision the required IAM roles
- [ ] Deploy the CloudFormation stack to `dev`
- [ ] Verify deployed infrastructure
- [ ] Implement controlled deployment failure handling

### Phase 4 — Operational Reliability

- [ ] Add CloudWatch monitoring
- [ ] Configure relevant alarms
- [ ] Document incident-response procedures
- [ ] Implement deployment rollback procedures
- [ ] Prepare production deployment controls

## 📖 Engineering Approach

CloudOps Platform is developed incrementally through focused Git branches, pull requests, automated checks, and documented engineering decisions.

The objective is to demonstrate practical DevOps engineering skills through a working system rather than infrastructure definitions alone.

Each new feature should improve at least one of the following:

- Automation
- Security
- Reliability
- Maintainability
- Operational visibility

---

**Status:** Active development  
**AWS Region:** `eu-north-1`  
**Deployment Mode:** Simulation only