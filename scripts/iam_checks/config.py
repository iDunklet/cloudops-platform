
"""Shared configuration for IAM security checks."""

from shared.config import (
    AWS_REGION,
    ENVIRONMENTS,
    PROJECT_ROOT,
    execution_role_name,
    stack_name,
)

IAM_DIRECTORY = PROJECT_ROOT / "infrastructure" / "iam"

# Placeholder used only by offline IAM JSON fixtures. Never deploy this ID.
AWS_ACCOUNT_ID = "123456789012"

GITHUB_REPOSITORY = "iDunklet/cloudops-platform"
OIDC_PROVIDER = "token.actions.githubusercontent.com"

STACK_ACTIONS = {
    "cloudformation:CreateStack",
    "cloudformation:UpdateStack",
    "cloudformation:DescribeStacks",
}

EXPECTED_STACK_ARNS = {
    f"github-{env}-deployment-permissions.json": (
        f"arn:aws:cloudformation:{AWS_REGION}:"
        f"{AWS_ACCOUNT_ID}:stack/{stack_name(env)}/*"
    )
    for env in ENVIRONMENTS
}

EXPECTED_PASSROLE_ARNS = {
    f"github-{env}-deployment-permissions.json": (
        f"arn:aws:iam::{AWS_ACCOUNT_ID}:"
        f"role/{execution_role_name(env)}"
    )
    for env in ENVIRONMENTS
}

EXPECTED_PASSROLE_CONDITION = {
    "StringEquals": {
        "iam:PassedToService": "cloudformation.amazonaws.com"
    }
}
