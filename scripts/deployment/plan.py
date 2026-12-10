
"""Generate safe, environment-specific deployment plans."""

import argparse
import json

from shared.config import (
    APPLICATION_TEMPLATE,
    AWS_REGION,
    ENVIRONMENTS,
    execution_role_name,
    stack_name,
)


def build_deployment_plan(environment):
    """Build a simulation-only deployment plan."""
    if environment not in ENVIRONMENTS:
        raise ValueError(
            f"Unsupported environment: {environment}"
        )

    return {
        "environment": environment,
        "region": AWS_REGION,
        "stack_name": stack_name(environment),
        "execution_role_name": execution_role_name(environment),
        "template": APPLICATION_TEMPLATE,
        "parameters": {
            "Environment": environment,
        },
        "mode": "simulation",
    }


def main():
    """Generate and print a deployment plan as JSON."""
    parser = argparse.ArgumentParser(
        description="Generate a CloudOps deployment simulation plan"
    )

    parser.add_argument(
        "--environment",
        required=True,
        choices=ENVIRONMENTS,
        help="Target deployment environment",
    )

    args = parser.parse_args()

    plan = build_deployment_plan(args.environment)

    print(json.dumps(plan, indent=2))


if __name__ == "__main__":
    main()
