
import json
import sys
from pathlib import Path

IAM_DIRECTORY = Path("infrastructure/iam")

AWS_REGION = "eu-north-1"
AWS_ACCOUNT_ID = "123456789012"

EXPECTED_STACK_ARNS = {
    "github-dev-deployment-permissions.json": (
        f"arn:aws:cloudformation:{AWS_REGION}:"
        f"{AWS_ACCOUNT_ID}:stack/CloudOps-dev/*"
    ),
    "github-prod-deployment-permissions.json": (
        f"arn:aws:cloudformation:{AWS_REGION}:"
        f"{AWS_ACCOUNT_ID}:stack/CloudOps-prod/*"
    ),
}

STACK_ACTIONS = {
    "cloudformation:CreateStack",
    "cloudformation:UpdateStack",
    "cloudformation:DescribeStacks",
}


def as_list(value):
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return value
    return []


def validate_policy(file_path):
    errors = []

    try:
        policy = json.loads(file_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeError) as error:
        return [f"Invalid JSON: {error}"]

    if not isinstance(policy, dict):
        return ["Policy must be a JSON object"]

    statements = policy.get("Statement")

    if isinstance(statements, dict):
        statements = [statements]

    if not isinstance(statements, list) or not statements:
        return ["Policy must contain at least one Statement"]

    filename = file_path.name

    # Only environment-specific permissions files receive SEC004.
    # Shared trust policies are checked separately by the basic rules.
    if filename.endswith("-permissions.json"):
        if "-dev-" in filename:
            expected_environment = "dev"
            forbidden_environment = "prod"
        elif "-prod-" in filename:
            expected_environment = "prod"
            forbidden_environment = "dev"
        else:
            expected_environment = None
            forbidden_environment = None
    else:
        expected_environment = None
        forbidden_environment = None

    # Track CloudFormation permissions across all statements.
    found_stack_permissions = False

    for index, statement in enumerate(statements, start=1):
        if not isinstance(statement, dict):
            errors.append(f"Statement {index}: must be an object")
            continue

        if statement.get("Effect") != "Allow":
            continue

        actions = as_list(statement.get("Action", []))
        resources = as_list(statement.get("Resource", []))

        # SEC001: Reject unrestricted actions.
        if "*" in actions:
            errors.append(
                f"SEC001 - Statement {index}: Action '*' is forbidden"
            )

        # SEC002: Reject unrestricted resources.
        if "*" in resources:
            errors.append(
                f"SEC002 - Statement {index}: Resource '*' is forbidden"
            )

        # SEC003: Restrict iam:PassRole to specific role ARNs.
        if "iam:PassRole" in actions:
            for resource in resources:
                if not isinstance(resource, str):
                    errors.append(
                        f"SEC003 - Statement {index}: Invalid PassRole resource"
                    )
                elif "*" in resource or "?" in resource:
                    errors.append(
                        f"SEC003 - Statement {index}: "
                        "PassRole must target a specific role ARN"
                    )

        # SEC004: Environment isolation.
        if expected_environment:
            for resource in resources:
                if not isinstance(resource, str):
                    continue

                if forbidden_environment == "prod":
                    forbidden_markers = (
                        "CloudOpsTasks-prod",
                        "CloudOps-CfnExecution-prod",
                    )
                else:
                    forbidden_markers = (
                        "CloudOpsTasks-dev",
                        "CloudOps-CfnExecution-dev",
                    )

                if any(marker in resource for marker in forbidden_markers):
                    errors.append(
                        f"SEC004 - Statement {index}: "
                        f"{expected_environment} policy references "
                        f"{forbidden_environment} resource: {resource}"
                    )

        # SEC005: Exact CloudFormation stack permissions.
        if filename in EXPECTED_STACK_ARNS:
            expected_arn = EXPECTED_STACK_ARNS[filename]

            stack_actions = {
                action
                for action in actions
                if isinstance(action, str)
                and action.lower().startswith("cloudformation:")
            }

            if stack_actions:
                found_stack_permissions = True

                if set(actions) != STACK_ACTIONS:
                    errors.append(
                        f"SEC005 - Statement {index}: "
                        "Unexpected or missing actions in "
                        "CloudFormation permission statement"
                    )

                if resources != [expected_arn]:
                    errors.append(
                        f"SEC005 - Statement {index}: "
                        f"Expected stack ARN {expected_arn}"
                    )

    # SEC005: Require CloudFormation permissions in deployment policies.
    if filename in EXPECTED_STACK_ARNS and not found_stack_permissions:
        errors.append(
            "SEC005 - Missing required CloudFormation stack permissions"
        )

    return errors


def main():
    if not IAM_DIRECTORY.is_dir():
        print(f"ERROR: Directory not found: {IAM_DIRECTORY}")
        return 1

    policy_files = sorted(IAM_DIRECTORY.glob("*.json"))

    if not policy_files:
        print("ERROR: No IAM policy files found")
        return 1

    failed = False

    for file_path in policy_files:
        print(f"\nChecking: {file_path}")

        errors = validate_policy(file_path)

        if errors:
            failed = True
            for error in errors:
                print(f"  FAIL: {error}")
        else:
            print("  PASS: No violations of configured rules")

    if failed:
        print("\nIAM security validation FAILED")
        return 1

    print("\nIAM security validation PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
