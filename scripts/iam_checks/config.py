
"""Shared configuration for IAM security checks."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
IAM_DIRECTORY = PROJECT_ROOT / "infrastructure" / "iam"

AWS_REGION = "eu-north-1"
AWS_ACCOUNT_ID = "123456789012"

GITHUB_REPOSITORY = "iDunklet/cloudops-platform"
OIDC_PROVIDER = "token.actions.githubusercontent.com"

ENVIRONMENTS = ("dev", "prod")

STACK_ACTIONS = {
    "cloudformation:CreateStack",
    "cloudformation:UpdateStack",
    "cloudformation:DescribeStacks",
}

EXPECTED_STACK_ARNS = {
    f"github-{env}-deployment-permissions.json": (
        f"arn:aws:cloudformation:{AWS_REGION}:"
        f"{AWS_ACCOUNT_ID}:stack/CloudOps-{env}/*"
    )
    for env in ENVIRONMENTS
}

EXPECTED_PASSROLE_ARNS = {
    f"github-{env}-deployment-permissions.json": (
        f"arn:aws:iam::{AWS_ACCOUNT_ID}:"
        f"role/CloudOps-CfnExecution-{env}"
    )
    for env in ENVIRONMENTS
}

EXPECTED_PASSROLE_CONDITION = {
    "StringEquals": {
        "iam:PassedToService": "cloudformation.amazonaws.com"
    }
}
