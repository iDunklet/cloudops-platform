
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

# Production is still a separate offline policy fixture (not deployed).
STACK_ACTIONS = {
    "cloudformation:CreateStack",
    "cloudformation:UpdateStack",
    "cloudformation:DescribeStacks",
}

DEV_PREPARER_FILE = "github-dev-deployment-permissions.json"
DEV_EXECUTOR_FILE = "github-dev-execute-permissions.json"

DEV_PREPARER_ACTIONS = [
    frozenset({"cloudformation:CreateChangeSet"}),
    frozenset({
        "cloudformation:DescribeChangeSet",
        "cloudformation:DescribeStacks",
    }),
]
DEV_EXECUTOR_ACTIONS = [
    frozenset({"cloudformation:ExecuteChangeSet"}),
    frozenset({
        "cloudformation:DescribeChangeSet",
        "cloudformation:DescribeStacks",
    }),
]

EXPECTED_STACK_ACTION_GROUPS = {
    DEV_PREPARER_FILE: DEV_PREPARER_ACTIONS,
    DEV_EXECUTOR_FILE: DEV_EXECUTOR_ACTIONS,
    "github-prod-deployment-permissions.json": [frozenset(STACK_ACTIONS)],
}

EXPECTED_STACK_ARNS = {
    f"github-{env}-deployment-permissions.json": (
        f"arn:aws:cloudformation:{AWS_REGION}:"
        f"{AWS_ACCOUNT_ID}:stack/{stack_name(env)}/*"
    )
    for env in ENVIRONMENTS
}
EXPECTED_STACK_ARNS[DEV_EXECUTOR_FILE] = EXPECTED_STACK_ARNS[DEV_PREPARER_FILE]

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
