
"""General IAM policy security rules (SEC001–SEC004)."""


def as_list(value):
    """Normalize an IAM string or list field."""
    if isinstance(value, str):
        return [value]

    if isinstance(value, list):
        return value

    return []


def validate_common_rules(filename, statement, index):
    """Check general IAM permissions and environment isolation."""
    errors = []

    actions = as_list(statement.get("Action", []))
    resources = as_list(statement.get("Resource", []))

    if "*" in actions:
        errors.append(
            f"SEC001 - Statement {index}: Action '*' is forbidden"
        )

    if "*" in resources:
        errors.append(
            f"SEC002 - Statement {index}: Resource '*' is forbidden"
        )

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

    # SEC004 applies only to environment-specific permissions.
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
        if not isinstance(resource, str):
            continue

        if any(marker in resource for marker in forbidden_markers):
            errors.append(
                f"SEC004 - Statement {index}: "
                f"{environment} policy references "
                f"{forbidden} resource: {resource}"
            )

    return errors
