"""Generate safe, environment-specific deployment plans."""

from iam_checks.config import AWS_REGION, ENVIRONMENTS


def build_deployment_plan(environment):
    """Build a simulation-only deployment plan."""
    if environment not in ENVIRONMENTS:
        raise ValueError(
            f"Unsupported environment: {environment}"
        )

    return {
        "environment": environment,
        "region": AWS_REGION,
        "stack_name": f"CloudOps-{environment}",
        "execution_role_name": (
            f"CloudOps-CfnExecution-{environment}"
        ),
        "template": "infrastructure/template.yaml",
        "parameters": {
            "Environment": environment,
        },
        "mode": "simulation",
    }