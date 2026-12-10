"""Regression tests for IAM wildcard, shape and trust validation."""

import json
import tempfile
import unittest
from pathlib import Path

from iam_checks.config import IAM_DIRECTORY
from validate_iam import validate_policy


PERMISSIONS = (
    IAM_DIRECTORY
    / "cloudformation-execution"
    / "cloudformation-dev-execution-permissions.json"
)
EXECUTION_TRUST = (
    IAM_DIRECTORY
    / "cloudformation-execution"
    / "cloudformation-execution-trust-policy.json"
)


class TestIAMSafetyShapes(unittest.TestCase):
    def setUp(self):
        self.permissions = json.loads(PERMISSIONS.read_text(encoding="utf-8"))

    def check_policy(self, policy, filename=PERMISSIONS.name):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / filename
            path.write_text(json.dumps(policy), encoding="utf-8")
            return validate_policy(path)

    def assert_rejected(self, policy, rule="SEC007", filename=PERMISSIONS.name):
        errors = self.check_policy(policy, filename)
        self.assertTrue(
            any(rule in error for error in errors),
            f"Expected {rule}, got: {errors}",
        )

    def test_existing_dev_permissions_are_valid(self):
        self.assertEqual(self.check_policy(self.permissions), [])

    def test_rejects_partial_action_wildcard(self):
        self.permissions["Statement"][0]["Action"] = "dynamodb:*"
        self.assert_rejected(self.permissions, "SEC001")

    def test_rejects_question_mark_action_wildcard(self):
        self.permissions["Statement"][0]["Action"] = "dynamodb:Descr?beTable"
        self.assert_rejected(self.permissions, "SEC001")

    def test_rejects_partial_resource_wildcard(self):
        self.permissions["Statement"][0]["Resource"] = (
            "arn:aws:dynamodb:eu-north-1:123456789012:table/*"
        )
        self.assert_rejected(self.permissions, "SEC002")

    def test_rejects_question_mark_resource_wildcard(self):
        self.permissions["Statement"][0]["Resource"] = (
            "arn:aws:dynamodb:eu-north-1:123456789012:table/CloudOpsTasks-de?"
        )
        self.assert_rejected(self.permissions, "SEC002")

    def test_rejects_not_action(self):
        statement = self.permissions["Statement"][0]
        statement["NotAction"] = "iam:DeleteUser"
        del statement["Action"]
        self.assert_rejected(self.permissions)

    def test_rejects_not_resource(self):
        statement = self.permissions["Statement"][0]
        statement["NotResource"] = "arn:aws:dynamodb:*:*:table/Locked"
        del statement["Resource"]
        self.assert_rejected(self.permissions)

    def test_rejects_nested_action_type(self):
        self.permissions["Statement"][0]["Action"] = [{"bad": "value"}]
        self.assert_rejected(self.permissions)

    def test_rejects_numeric_resource_type(self):
        self.permissions["Statement"][0]["Resource"] = 123
        self.assert_rejected(self.permissions)

    def test_rejects_missing_action_field(self):
        del self.permissions["Statement"][0]["Action"]
        self.assert_rejected(self.permissions)

    def test_rejects_empty_resource_list(self):
        self.permissions["Statement"][0]["Resource"] = []
        self.assert_rejected(self.permissions)

    def test_rejects_unknown_effect(self):
        self.permissions["Statement"][0]["Effect"] = "Audit"
        self.assert_rejected(self.permissions)

    def test_rejects_principal_in_identity_policy(self):
        self.permissions["Statement"][0]["Principal"] = "*"
        self.assert_rejected(self.permissions)

    def test_rejects_old_policy_version(self):
        self.permissions["Version"] = "2008-10-17"
        self.assert_rejected(self.permissions)

    def test_existing_cloudformation_trust_is_valid(self):
        self.assertEqual(validate_policy(EXECUTION_TRUST), [])

    def test_rejects_unexpected_cloudformation_trust_service(self):
        trust = json.loads(EXECUTION_TRUST.read_text(encoding="utf-8"))
        trust["Statement"][0]["Principal"]["Service"] = "ec2.amazonaws.com"
        self.assert_rejected(
            trust, filename="cloudformation-execution-trust-policy.json"
        )

    def test_rejects_extra_cloudformation_trust_statement(self):
        trust = json.loads(EXECUTION_TRUST.read_text(encoding="utf-8"))
        trust["Statement"].append({
            "Effect": "Allow",
            "Principal": {"AWS": "*"},
            "Action": "sts:AssumeRole",
        })
        self.assert_rejected(
            trust, filename="cloudformation-execution-trust-policy.json"
        )


if __name__ == "__main__":
    unittest.main()
