
"""Run IAM permission and OIDC trust policy validation."""

import sys
from pathlib import Path

from iam_checks.common import (
    as_list,
    validate_common_rules,
    validate_statement_shape,
)
from iam_checks.config import (
    DEV_EXECUTOR_FILE,
    DEV_PREPARER_FILE,
    IAM_DIRECTORY,
)
from iam_checks.cloudformation import (
    require_cloudformation_permissions,
    validate_cloudformation_statement,
    validate_cloudformation_trust,
)
from iam_checks.inventory import check_policy_inventory, load_policy_json
from iam_checks.passrole import (
    require_passrole_permissions,
    validate_passrole_statement,
)
from iam_checks.oidc import validate_oidc_trust
from iam_checks.separation import validate_dev_role_separation


def validate_policy(file_path):
    """Validate a policy file and return its security violations."""
    file_path = Path(file_path)

    try:
        policy = load_policy_json(file_path)
    except (OSError, ValueError) as error:
        return [f"Cannot read policy JSON: {error}"]

    if not isinstance(policy, dict):
        return ["Policy must be a JSON object"]

    if policy.get("Version") != "2012-10-17":
        return ["SEC007 - IAM policy Version must be 2012-10-17"]

    filename = file_path.name

    if filename == "cloudformation-execution-trust-policy.json":
        return validate_cloudformation_trust(policy)

    # Trust policies have different IAM statement semantics.
    if filename in (
        "github-dev-trust-policy.json",
        "github-prod-trust-policy.json",
        "github-dev-execute-trust-policy.json",
    ):
        environment = (
            "dev-change-set-approval"
            if filename == "github-dev-execute-trust-policy.json"
            else ("dev" if "-dev-" in filename else "prod")
        )
        return validate_oidc_trust(policy, environment)

    statements = policy.get("Statement")

    if isinstance(statements, dict):
        statements = [statements]

    if not isinstance(statements, list) or not statements:
        return ["Policy must contain at least one Statement"]

    errors = []
    found_stack = False
    found_passrole = False

    for index, statement in enumerate(statements, start=1):
        if not isinstance(statement, dict):
            errors.append(f"Statement {index}: must be an object")
            continue

        shape_errors = validate_statement_shape(statement, index)
        if shape_errors:
            errors.extend(shape_errors)
            continue

        if statement["Effect"] == "Deny":
            continue

        actions = as_list(statement["Action"])
        resources = as_list(statement["Resource"])

        errors.extend(
            validate_common_rules(filename, statement, index)
        )

        stack_found, stack_errors = validate_cloudformation_statement(
            filename, actions, resources, index
        )

        passrole_found, passrole_errors = validate_passrole_statement(
            filename, statement, actions, resources, index
        )

        found_stack = found_stack or stack_found
        found_passrole = found_passrole or passrole_found

        errors.extend(stack_errors)
        errors.extend(passrole_errors)

    errors.extend(
        require_cloudformation_permissions(filename, found_stack)
    )
    errors.extend(
        require_passrole_permissions(filename, found_passrole)
    )
    if filename in (DEV_PREPARER_FILE, DEV_EXECUTOR_FILE):
        errors.extend(validate_dev_role_separation(filename, policy))

    return errors


def main():
    """Validate every IAM policy and return a CI-compatible exit code."""
    if not IAM_DIRECTORY.is_dir():
        print(f"ERROR: Directory not found: {IAM_DIRECTORY}")
        return 1

    policy_files = sorted(IAM_DIRECTORY.rglob("*.json"))

    inventory_errors = check_policy_inventory(IAM_DIRECTORY, policy_files)
    if inventory_errors:
        for error in inventory_errors:
            print(f"  FAIL: {error}")
        print("\nIAM security validation FAILED")
        return 1

    failed = False

    for file_path in policy_files:
        print(f"\nChecking: {file_path.name}")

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
