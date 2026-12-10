"""General IAM permission-policy safety and structure rules."""

from iam_checks.config import EXPECTED_STACK_ARNS


def as_list(value):
    """Normalize an IAM string or list field."""
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return value
    return []


def validate_statement_shape(statement, index):
    """Reject ambiguous or unsupported IAM identity-policy structures."""
    errors = []

    if statement.get("Effect") not in ("Allow", "Deny"):
        errors.append(
            f"SEC007 - Statement {index}: Effect must be Allow or Deny"
        )

    # A permission policy is not a role trust policy. Negated selectors
    # are forbidden because they can unintentionally grant broad access.
    for field in ("NotAction", "NotResource", "Principal", "NotPrincipal"):
        if field in statement:
            errors.append(
                f"SEC007 - Statement {index}: {field} is not permitted"
            )

    for field in ("Action", "Resource"):
        value = statement.get(field)
        if isinstance(value, str):
            valid = bool(value.strip())
        elif isinstance(value, list):
            valid = bool(value) and all(
                isinstance(item, str) and bool(item.strip())
                for item in value
            )
        else:
            valid = False

        if not valid:
            errors.append(
                f"SEC007 - Statement {index}: {field} must be a "
                "nonempty string or list of nonempty strings"
            )
    return errors


def validate_common_rules(filename, statement, index):
    """Check wildcard grants, PassRole safety and environment isolation."""
    errors = []
    actions = as_list(statement.get("Action", []))
    resources = as_list(statement.get("Resource", []))

    if any("*" in action or "?" in action for action in actions):
        errors.append(
            f"SEC001 - Statement {index}: Action wildcards are forbidden"
        )

    # CloudFormation stack ARNs require a trailing /* stack-ID suffix.
    # Only the exact environment-specific stack ARN is permitted here.
    expected_stack_arn = EXPECTED_STACK_ARNS.get(filename)
    if any(
        ("*" in resource or "?" in resource)
        and resource != expected_stack_arn
        for resource in resources
    ):
        errors.append(
            f"SEC002 - Statement {index}: Unexpected Resource wildcard"
        )

    if "iam:PassRole" in actions:
        for resource in resources:
            if "*" in resource or "?" in resource:
                errors.append(
                    f"SEC003 - Statement {index}: "
                    "PassRole must target a specific role ARN"
                )

    if not filename.endswith("-permissions.json"):
        return errors

    if "-dev-" in filename:
        environment = "dev"
        forbidden = "prod"
    elif "-prod-" in filename:
        environment = "prod"
        forbidden = "dev"
    else:
        return errors

    forbidden_markers = (
        f"CloudOpsTasks-{forbidden}",
        f"CloudOps-CfnExecution-{forbidden}",
    )
    for resource in resources:
        if any(marker in resource for marker in forbidden_markers):
            errors.append(
                f"SEC004 - Statement {index}: "
                f"{environment} policy references "
                f"{forbidden} resource: {resource}"
            )
    return errors
