"""Shared application configuration, separate from IAM fixture data."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
AWS_REGION = "eu-north-1"
ENVIRONMENTS = ("dev", "prod")
APPLICATION_TEMPLATE = "infrastructure/template.yaml"


def require_environment(environment: str) -> str:
    """Fail closed for unsupported deployment environments."""
    if environment not in ENVIRONMENTS:
        raise ValueError(f"Unsupported environment: {environment}")
    return environment


def stack_name(environment: str) -> str:
    return f"CloudOps-{require_environment(environment)}"


def execution_role_name(environment: str) -> str:
    return f"CloudOps-CfnExecution-{require_environment(environment)}"


IAM_REGION = "us-east-1"
GITHUB_ISSUER = "token.actions.githubusercontent.com"
DEV_ROLE_NAMES = (
    execution_role_name("dev"),
    "CloudOps-GitHubDeploy-dev",
    "CloudOps-GitHubExecute-dev",
)
