
"""Generate a safe, offline preview of a development deployment."""

import argparse
import hashlib
import json
import sys

import yaml

from deployment.plan import build_deployment_plan
from deployment.validate import (
    CloudFormationLoader,
    TEMPLATE_PATH,
    validate_deployment_plan,
)
from iam_checks.config import PROJECT_ROOT


def build_preview(environment, template, template_bytes):
    """Build a preview without making any AWS API calls."""
    if environment != "dev":
        raise ValueError(
            "Offline change-set preview supports dev only"
        )

    plan = build_deployment_plan(environment)
    errors = validate_deployment_plan(plan, template)

    if errors:
        raise ValueError("; ".join(errors))

    return {
        "mode": "offline-preview",
        "environment": plan["environment"],
        "region": plan["region"],
        "stack_name": plan["stack_name"],
        "execution_role_name": plan["execution_role_name"],
        "template": plan["template"],
        "template_sha256": hashlib.sha256(
            template_bytes
        ).hexdigest(),
        "parameters": plan["parameters"],
        "proposed_action": "prepare_change_set_for_review",
        "change_set_status": "not_created",
        "requires_manual_approval": True,
        "aws_api_calls_performed": False,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Preview a development deployment offline"
    )
    parser.add_argument(
        "--environment",
        choices=("dev",),
        required=True,
    )
    args = parser.parse_args()

    try:
        template_bytes = (
            PROJECT_ROOT / TEMPLATE_PATH
        ).read_bytes()

        template = yaml.load(
            template_bytes.decode("utf-8"),
            Loader=CloudFormationLoader,
        )

        preview = build_preview(
            args.environment,
            template,
            template_bytes,
        )

    except (OSError, ValueError, yaml.YAMLError) as error:
        print(f"Preview failed: {error}", file=sys.stderr)
        return 1

    print(json.dumps(preview, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
