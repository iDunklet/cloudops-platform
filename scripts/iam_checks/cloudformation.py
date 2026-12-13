
"""SEC005: Validate CloudFormation deployment permissions."""

from iam_checks.config import (
    EXPECTED_STACK_ACTION_GROUPS,
    EXPECTED_STACK_ARNS,
)


def validate_cloudformation_statement(
    filename, actions, resources, index
):
    """Return whether stack actions were found and any violations."""
    errors = []

    if filename not in EXPECTED_STACK_ARNS:
        return False, errors

    stack_actions = {
        action
        for action in actions
        if isinstance(action, str)
        and action.lower().startswith("cloudformation:")
    }

    if not stack_actions:
        return False, errors

    allowed_groups = EXPECTED_STACK_ACTION_GROUPS[filename]
    if not any(
        len(actions) == len(group) and set(actions) == group
        for group in allowed_groups
    ):
        errors.append(
            f"SEC005 - Statement {index}: "
            "Unexpected or missing CloudFormation actions"
        )

    expected_arn = EXPECTED_STACK_ARNS[filename]

    if resources != [expected_arn]:
        errors.append(
            f"SEC005 - Statement {index}: "
            f"Expected stack ARN {expected_arn}"
        )

    return True, errors


def require_cloudformation_permissions(filename, found):
    """Ensure deployment policies include CloudFormation actions."""
    if filename in EXPECTED_STACK_ARNS and not found:
        return [
            "SEC005 - Missing required CloudFormation stack permissions"
        ]

    return []


def validate_cloudformation_trust(policy):
    """Require the exact execution-role trust boundary for CloudFormation."""
    expected = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Principal": {"Service": "cloudformation.amazonaws.com"},
                "Action": "sts:AssumeRole",
            }
        ],
    }
    if policy != expected:
        return [
            "SEC007 - CloudFormation execution trust must allow only "
            "cloudformation.amazonaws.com to call sts:AssumeRole"
        ]
    return []
