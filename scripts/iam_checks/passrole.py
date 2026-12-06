
"""SEC006: Validate CloudFormation execution-role passing."""

from iam_checks.config import (
    EXPECTED_PASSROLE_ARNS,
    EXPECTED_PASSROLE_CONDITION,
)


def validate_passrole_statement(
    filename, statement, actions, resources, index
):
    """Return whether PassRole was found and any violations."""
    errors = []

    if filename not in EXPECTED_PASSROLE_ARNS:
        return False, errors

    if "iam:PassRole" not in actions:
        return False, errors

    if actions != ["iam:PassRole"]:
        errors.append(
            f"SEC006 - Statement {index}: "
            "PassRole must be in a dedicated statement"
        )

    expected_role = EXPECTED_PASSROLE_ARNS[filename]

    if resources != [expected_role]:
        errors.append(
            f"SEC006 - Statement {index}: "
            f"Expected execution role {expected_role}"
        )

    if statement.get("Condition") != EXPECTED_PASSROLE_CONDITION:
        errors.append(
            f"SEC006 - Statement {index}: "
            "PassRole must be restricted to CloudFormation"
        )

    return True, errors


def require_passrole_permissions(filename, found):
    """Ensure deployment policies include iam:PassRole."""
    if filename in EXPECTED_PASSROLE_ARNS and not found:
        return ["SEC006 - Missing required PassRole permissions"]

    return []
