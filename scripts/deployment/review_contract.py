"""Fail-closed, OFFLINE validation of synthetic change-set review metadata.

This module never calls AWS and never confers approval or execution rights.
It checks only format and agreement with independently supplied expectations.
"""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from shared.config import APPLICATION_TEMPLATE, AWS_REGION, PROJECT_ROOT, stack_name


MAX_CONTRACT_BYTES = 16 * 1024
FIELDS = frozenset({
    "schema_version", "mode", "source", "approval_status",
    "change_set_status", "aws_api_calls_performed", "environment",
    "region", "stack_name", "account_id", "change_set_arn",
    "commit_sha", "template_sha256",
})
FIXED_FIELDS = {
    "mode": "offline-contract-validation",
    "source": "synthetic-fixture",
    "approval_status": "not_approved",
    "change_set_status": "not_created",
    "aws_api_calls_performed": False,
    "environment": "dev",
    "region": AWS_REGION,
    "stack_name": stack_name("dev"),
}
ACCOUNT_RE = re.compile(r"[0-9]{12}\Z", re.ASCII)
COMMIT_RE = re.compile(r"[a-f0-9]{40}\Z", re.ASCII)
SHA256_RE = re.compile(r"[a-f0-9]{64}\Z", re.ASCII)
CHANGE_SET_ARN_RE = re.compile(
    r"arn:aws:cloudformation:(?P<region>[a-z0-9-]+):"
    r"(?P<account>[0-9]{12}):changeSet/"
    r"(?P<name>[A-Za-z][A-Za-z0-9-]{0,127})/"
    r"(?P<id>[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12})\Z",
    re.ASCII,
)


def _matches(pattern, value):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def _check_change_set_arn(value):
    """Parse only the canonical AWS partition/region/dev name form."""
    if not isinstance(value, str):
        return None
    match = CHANGE_SET_ARN_RE.fullmatch(value)
    if match is None or not match.group("name").startswith("cloudops-dev-"):
        return None
    return match


def _unique_pairs(pairs):
    """Reject ambiguous JSON that repeats a key, even within nested objects."""
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"Duplicate JSON field: {key}")
        obj[key] = value
    return obj


def _reject_json_constant(value):
    raise ValueError(f"Non-standard JSON constant: {value}")


def load_review_contract(path):
    """Read bounded UTF-8 JSON with duplicate/non-finite values rejected."""
    raw = Path(path).read_bytes()
    if len(raw) > MAX_CONTRACT_BYTES:
        raise ValueError("Offline review contract exceeds 16 KiB")
    return json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=_unique_pairs,
        parse_constant=_reject_json_constant,
    )


def validate_review_contract(
    contract,
    *,
    expected_account_id,
    expected_change_set_arn,
    expected_commit_sha,
    expected_template_sha256,
):
    """Return consistency errors. An empty list NEVER authorizes execution."""
    if not isinstance(contract, dict):
        return ["Review contract must be a JSON object"]

    errors = []
    missing = FIELDS - contract.keys()
    unexpected = contract.keys() - FIELDS
    if missing:
        errors.append("Missing fields: " + ", ".join(sorted(missing)))
    if unexpected:
        errors.append("Unexpected fields: " + ", ".join(sorted(unexpected)))

    if type(contract.get("schema_version")) is not int or contract.get("schema_version") != 1:
        errors.append("Unsupported review contract schema version")

    for key, required in FIXED_FIELDS.items():
        value = contract.get(key)
        if type(value) is not type(required) or value != required:
            errors.append(f"Invalid offline-only field: {key}")

    account = contract.get("account_id")
    if not _matches(ACCOUNT_RE, account):
        errors.append("Malformed AWS account ID")
    if not _matches(ACCOUNT_RE, expected_account_id):
        errors.append("Malformed expected AWS account ID")
    elif account != expected_account_id:
        errors.append("AWS account ID does not match expected value")

    commit = contract.get("commit_sha")
    if not _matches(COMMIT_RE, commit):
        errors.append("Malformed commit SHA")
    if not _matches(COMMIT_RE, expected_commit_sha):
        errors.append("Malformed expected commit SHA")
    elif commit != expected_commit_sha:
        errors.append("Commit SHA does not match expected value")

    template_sha = contract.get("template_sha256")
    if not _matches(SHA256_RE, template_sha):
        errors.append("Malformed template SHA-256")
    if not _matches(SHA256_RE, expected_template_sha256):
        errors.append("Malformed expected template SHA-256")
    elif template_sha != expected_template_sha256:
        errors.append("Template SHA-256 does not match checked-out template")

    arn = contract.get("change_set_arn")
    parsed = _check_change_set_arn(arn)
    if parsed is None:
        errors.append("Malformed dev change-set ARN")
    else:
        if parsed.group("region") != contract.get("region"):
            errors.append("Change-set ARN region does not match record")
        if parsed.group("account") != account:
            errors.append("Change-set ARN account does not match record")

    if _check_change_set_arn(expected_change_set_arn) is None:
        errors.append("Malformed expected dev change-set ARN")
    elif arn != expected_change_set_arn:
        errors.append("Change-set ARN does not match expected value")

    return errors


def main():
    parser = argparse.ArgumentParser(
        description="Validate a synthetic change-set review contract OFFLINE"
    )
    parser.add_argument("--contract", required=True)
    parser.add_argument("--expected-account-id", required=True)
    parser.add_argument("--expected-change-set-arn", required=True)
    parser.add_argument("--expected-commit-sha", required=True)
    args = parser.parse_args()

    try:
        contract = load_review_contract(args.contract)
        template_bytes = (PROJECT_ROOT / APPLICATION_TEMPLATE).read_bytes()
        template_hash = hashlib.sha256(template_bytes).hexdigest()
    except (OSError, UnicodeError, ValueError) as error:
        print(f"FAIL: Cannot load offline review contract: {error}", file=sys.stderr)
        return 1

    errors = validate_review_contract(
        contract,
        expected_account_id=args.expected_account_id,
        expected_change_set_arn=args.expected_change_set_arn,
        expected_commit_sha=args.expected_commit_sha,
        expected_template_sha256=template_hash,
    )
    if errors:
        for error in errors:
            print(f"FAIL: {error}", file=sys.stderr)
        return 1

    print(
        "PASS: Synthetic metadata consistent with supplied expectations "
        "(OFFLINE ONLY; NOT AWS-verified; NOT approved)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
