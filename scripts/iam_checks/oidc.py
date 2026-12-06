
"""Validate GitHub Actions OIDC trust policies."""

import json

from iam_checks.config import (
    AWS_ACCOUNT_ID,
    GITHUB_REPOSITORY,
    IAM_DIRECTORY,
    OIDC_PROVIDER,
)


def load_policy(environment):
    """Load an environment-specific GitHub OIDC trust policy."""
    path = (
        IAM_DIRECTORY
        / "github-deployment"
        / f"github-{environment}-trust-policy.json"
    )

    with path.open(encoding="utf-8") as file:
        return json.load(file)


def validate_oidc_trust(policy, environment):
    """Return violations of the expected OIDC trust configuration."""
    errors = []

    if not isinstance(policy, dict):
        return ["OIDC trust policy must be a JSON object"]

    expected_principal = (
        f"arn:aws:iam::{AWS_ACCOUNT_ID}:"
        f"oidc-provider/{OIDC_PROVIDER}"
    )

    expected_subject = (
        f"repo:{GITHUB_REPOSITORY}:environment:{environment}"
    )

    statements = policy.get("Statement")

    if not isinstance(statements, list) or len(statements) != 1:
        return ["Expected exactly one trust statement"]

    statement = statements[0]

    if not isinstance(statement, dict):
        return ["Trust statement must be an object"]

    if statement.get("Effect") != "Allow":
        errors.append("Unexpected statement effect")

    if statement.get("Principal") != {
        "Federated": expected_principal
    }:
        errors.append("Unexpected OIDC provider")

    if statement.get("Action") != "sts:AssumeRoleWithWebIdentity":
        errors.append("Unexpected STS action")

    expected_condition = {
        "StringEquals": {
            f"{OIDC_PROVIDER}:aud": "sts.amazonaws.com",
            f"{OIDC_PROVIDER}:sub": expected_subject,
        }
    }

    if statement.get("Condition") != expected_condition:
        errors.append(
            "OIDC audience or subject is not restricted correctly"
        )

    return errors
