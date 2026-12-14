"""Explicit inventory and strict JSON decoding for offline IAM fixtures."""

import json
from pathlib import Path


EXPECTED_POLICY_PATHS = frozenset({
    "cloudformation-execution/cloudformation-dev-execution-permissions.json",
    "cloudformation-execution/cloudformation-execution-trust-policy.json",
    "cloudformation-execution/cloudformation-prod-execution-permissions.json",
    "github-deployment/github-dev-deployment-permissions.json",
    "github-deployment/github-dev-execute-permissions.json",
    "github-deployment/github-dev-execute-trust-policy.json",
    "github-deployment/github-dev-trust-policy.json",
    "github-deployment/github-prod-deployment-permissions.json",
    "github-deployment/github-prod-trust-policy.json",
})


def check_policy_inventory(directory, paths):
    """Reject missing, renamed or unreviewed policy fixture paths."""
    actual = {path.relative_to(directory).as_posix() for path in paths}
    errors = []
    for path in sorted(EXPECTED_POLICY_PATHS - actual):
        errors.append(f"Missing IAM policy fixture: {path}")
    for path in sorted(actual - EXPECTED_POLICY_PATHS):
        errors.append(f"Unexpected IAM policy fixture: {path}")
    return errors


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON field: {key}")
        result[key] = value
    return result


def _reject_constant(value):
    raise ValueError(f"Non-standard JSON constant: {value}")


def load_policy_json(path):
    """Read unambiguous UTF-8 JSON, rejecting duplicate keys at any depth."""
    return json.loads(
        Path(path).read_text(encoding="utf-8"),
        object_pairs_hook=_unique_pairs,
        parse_constant=_reject_constant,
    )
