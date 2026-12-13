"""SEC008: exact, non-overlapping dev change-set IAM permission contracts.

This module deliberately defines the accepted statements independently of
the checked-in JSON policy documents. Bootstrap parity tests cross-check
the same restrictions against the CloudFormation YAML role resources.
"""

from iam_checks.config import (
    DEV_EXECUTOR_FILE,
    DEV_PREPARER_FILE,
    EXPECTED_PASSROLE_ARNS,
    EXPECTED_PASSROLE_CONDITION,
    EXPECTED_STACK_ARNS,
)


def expected_dev_preparer_policy():
    """Only prepare/inspect CloudFormation change sets and pass one role."""
    stack = EXPECTED_STACK_ARNS[DEV_PREPARER_FILE]
    role = EXPECTED_PASSROLE_ARNS[DEV_PREPARER_FILE]
    return {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Sid": "PrepareDevChangeSet",
                "Effect": "Allow",
                "Action": ["cloudformation:CreateChangeSet"],
                "Resource": stack,
                "Condition": {
                    "StringEquals": {"cloudformation:RoleArn": role},
                    "StringLike": {
                        "cloudformation:ChangeSetName": "cloudops-dev-*"
                    },
                },
            },
            {
                "Sid": "PassDevExecutionRole",
                "Effect": "Allow",
                "Action": "iam:PassRole",
                "Resource": role,
                "Condition": EXPECTED_PASSROLE_CONDITION,
            },
            {
                "Sid": "InspectDevChangeSet",
                "Effect": "Allow",
                "Action": [
                    "cloudformation:DescribeChangeSet",
                    "cloudformation:DescribeStacks",
                ],
                "Resource": stack,
            },
        ],
    }


def expected_dev_executor_policy():
    """Only inspect and execute named change sets on the dev stack."""
    stack = EXPECTED_STACK_ARNS[DEV_EXECUTOR_FILE]
    return {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Sid": "ExecuteNamedDevChangeSet",
                "Effect": "Allow",
                "Action": "cloudformation:ExecuteChangeSet",
                "Resource": stack,
                "Condition": {
                    "StringLike": {
                        "cloudformation:ChangeSetName": "cloudops-dev-*"
                    }
                },
            },
            {
                "Sid": "InspectDevChangeSet",
                "Effect": "Allow",
                "Action": [
                    "cloudformation:DescribeChangeSet",
                    "cloudformation:DescribeStacks",
                ],
                "Resource": stack,
            },
        ],
    }


def validate_dev_role_separation(filename, policy):
    """Reject any privilege expansion in either identity-policy fixture."""
    expected = {
        DEV_PREPARER_FILE: expected_dev_preparer_policy,
        DEV_EXECUTOR_FILE: expected_dev_executor_policy,
    }
    factory = expected.get(filename)
    if factory is None:
        return []
    if policy != factory():
        return [
            "SEC008 - Dev change-set role policy must match its "
            "exact preparer/executor least-privilege contract"
        ]
    return []
