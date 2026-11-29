
import json
import sys
from pathlib import Path

IAM_DIRECTORY = Path("infrastructure/iam")


def as_list(value):
    """IAM allows Action and Resource to be strings or lists."""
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

    for index, statement in enumerate(statements, start=1):
        if not isinstance(statement, dict):
            errors.append(f"Statement {index}: must be an object")
            continue

        if statement.get("Effect") != "Allow":
            continue

        actions = as_list(statement.get("Action", []))
        resources = as_list(statement.get("Resource", []))

        # SEC001: Unrestricted AWS actions
        if "*" in actions:
            errors.append(
                f"SEC001 - Statement {index}: Action '*' is forbidden"
            )

        # SEC002: Unrestricted resources
        if "*" in resources:
            errors.append(
                f"SEC002 - Statement {index}: Resource '*' is forbidden"
            )

        # SEC003: Wildcard iam:PassRole permissions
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
