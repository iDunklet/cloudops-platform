
"""Validate deployment plans against the CloudFormation template."""

import argparse
import json
import sys
from pathlib import Path

import yaml

from shared.config import (
    APPLICATION_TEMPLATE,
    AWS_REGION,
    ENVIRONMENTS,
    PROJECT_ROOT,
    execution_role_name,
    stack_name,
)
from shared.cloudformation import (
    CloudFormationLoader,
    construct_intrinsic,
    read_cloudformation_template,
)

# Preserve the existing import path expected by tests and CLI clients.
TEMPLATE_PATH = APPLICATION_TEMPLATE


def validate_deployment_plan(plan, template):
    """Return consistency errors between a plan and template."""
    errors = []

    if not isinstance(plan, dict) or not isinstance(template, dict):
        return ["Plan and template must be objects"]

    environment = plan.get("environment")

    if environment not in ENVIRONMENTS:
        errors.append("Unsupported deployment environment")
        return errors

    if plan.get("mode") != "simulation":
        errors.append("Deployment mode must be simulation")

    if plan.get("region") != AWS_REGION:
        errors.append("Unexpected AWS region")

    if plan.get("template") != TEMPLATE_PATH:
        errors.append("Unexpected CloudFormation template path")

    if plan.get("stack_name") != stack_name(environment):
        errors.append("Stack name does not match environment")

    expected_role = execution_role_name(environment)

    if plan.get("execution_role_name") != expected_role:
        errors.append("Execution role does not match environment")

    parameters = plan.get("parameters")

    if parameters != {"Environment": environment}:
        errors.append("Deployment parameters do not match environment")

    template_parameters = template.get("Parameters", {})
    if not isinstance(template_parameters, dict):
        errors.append("CloudFormation Parameters must be an object")
        return errors

    environment_parameter = template_parameters.get("Environment", {})
    if not isinstance(environment_parameter, dict):
        errors.append("CloudFormation Parameters.Environment must be an object")
        return errors

    if environment_parameter.get("Type") != "String":
        errors.append("CloudFormation Environment must be a String")

    allowed_values = environment_parameter.get("AllowedValues", [])

    if not isinstance(allowed_values, list) or environment not in allowed_values:
        errors.append("Environment is not allowed by CloudFormation")

    resources = template.get("Resources", {})
    if not isinstance(resources, dict):
        errors.append("CloudFormation Resources must be an object")
        return errors

    tasks_table = resources.get("TasksTable", {})
    if not isinstance(tasks_table, dict):
        errors.append("CloudFormation Resources.TasksTable must be an object")
        return errors

    if tasks_table.get("Type") != "AWS::DynamoDB::Table":
        errors.append("Expected DynamoDB TasksTable is missing")

    properties = tasks_table.get("Properties", {})
    if not isinstance(properties, dict):
        errors.append(
            "CloudFormation Resources.TasksTable.Properties must be an object"
        )
        return errors

    if properties.get("TableName") != {
        "Sub": "CloudOpsTasks-${Environment}"
    }:
        errors.append("DynamoDB table naming is inconsistent")

    return errors


def main():
    """Validate a generated deployment plan from the command line."""
    parser = argparse.ArgumentParser(
        description="Validate a CloudOps deployment plan"
    )
    parser.add_argument("--plan", required=True)
    args = parser.parse_args()

    try:
        plan = json.loads(
            Path(args.plan).read_text(encoding="utf-8")
        )

        template, _ = read_cloudformation_template(
            PROJECT_ROOT / TEMPLATE_PATH
        )
    except (OSError, ValueError, yaml.YAMLError) as error:
        print(f"Deployment plan validation failed: {error}")
        return 1

    errors = validate_deployment_plan(plan, template)

    if errors:
        for error in errors:
            print(f"FAIL: {error}")
        return 1

    print("Deployment plan validation PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
