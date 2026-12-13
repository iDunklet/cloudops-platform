
"""Regression tests for IAM security rules SEC001–SEC006."""

import copy
import json
import tempfile
import unittest
from pathlib import Path

from iam_checks.config import (
    EXPECTED_PASSROLE_ARNS,
    EXPECTED_PASSROLE_CONDITION,
    EXPECTED_STACK_ARNS,
    STACK_ACTIONS,
)
from validate_iam import validate_policy
from iam_checks.separation import expected_dev_preparer_policy


class TestIAMPolicyRules(unittest.TestCase):

    def check_policy(self, filename, statements):
        """Validate an in-memory policy through a temporary JSON file."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / filename

            path.write_text(
                json.dumps({
                    "Version": "2012-10-17",
                    "Statement": statements,
                }),
                encoding="utf-8",
            )

            return validate_policy(path)

    def valid_statements(self, environment="dev"):
        """Build the expected CloudFormation and PassRole statements."""
        filename = f"github-{environment}-deployment-permissions.json"

        if environment == "dev":
            return copy.deepcopy(expected_dev_preparer_policy()["Statement"])

        return [
            {
                "Effect": "Allow",
                "Action": sorted(STACK_ACTIONS),
                "Resource": EXPECTED_STACK_ARNS[filename],
            },
            {
                "Effect": "Allow",
                "Action": "iam:PassRole",
                "Resource": EXPECTED_PASSROLE_ARNS[filename],
                "Condition": copy.deepcopy(
                    EXPECTED_PASSROLE_CONDITION
                ),
            },
        ]

    def check_deployment(self, environment, statements):
        filename = f"github-{environment}-deployment-permissions.json"
        return self.check_policy(filename, statements)

    def assert_rule(self, errors, rule):
        self.assertTrue(
            any(rule in error for error in errors),
            f"Expected {rule}, got: {errors}",
        )

    def test_valid_dev_policy(self):
        errors = self.check_deployment(
            "dev", self.valid_statements("dev")
        )
        self.assertEqual(errors, [])

    def test_valid_prod_policy(self):
        errors = self.check_deployment(
            "prod", self.valid_statements("prod")
        )
        self.assertEqual(errors, [])

    def test_wildcard_actions_and_resources(self):
        statements = self.valid_statements()
        statements.append({
            "Effect": "Allow",
            "Action": "*",
            "Resource": "*",
        })

        errors = self.check_deployment("dev", statements)
        self.assert_rule(errors, "SEC001")
        self.assert_rule(errors, "SEC002")

    def test_wildcard_passrole(self):
        statements = self.valid_statements()
        statements[1]["Resource"] = (
            "arn:aws:iam::123456789012:role/*"
        )

        errors = self.check_deployment("dev", statements)
        self.assert_rule(errors, "SEC003")

    def test_dev_cannot_reference_prod(self):
        statements = self.valid_statements()
        statements[1]["Resource"] = (
            "arn:aws:iam::123456789012:"
            "role/CloudOps-CfnExecution-prod"
        )

        errors = self.check_deployment("dev", statements)
        self.assert_rule(errors, "SEC004")

    def test_prod_cannot_reference_dev(self):
        errors = self.check_policy(
            "cloudformation-prod-execution-permissions.json",
            [{
                "Effect": "Allow",
                "Action": "dynamodb:DescribeTable",
                "Resource": (
                    "arn:aws:dynamodb:eu-north-1:"
                    "123456789012:table/CloudOpsTasks-dev"
                ),
            }],
        )

        self.assert_rule(errors, "SEC004")

    def test_rejects_extra_cloudformation_action(self):
        statements = self.valid_statements()
        statements[0]["Action"].append(
            "cloudformation:DeleteStack"
        )

        errors = self.check_deployment("dev", statements)
        self.assert_rule(errors, "SEC005")

    def test_rejects_mixed_cloudformation_actions(self):
        statements = self.valid_statements()
        statements[0]["Action"].append("s3:DeleteBucket")

        errors = self.check_deployment("dev", statements)
        self.assert_rule(errors, "SEC005")

    def test_rejects_another_stack(self):
        statements = self.valid_statements()
        statements[0]["Resource"] = (
            "arn:aws:cloudformation:eu-north-1:"
            "123456789012:stack/AnotherProject/*"
        )

        errors = self.check_deployment("dev", statements)
        self.assert_rule(errors, "SEC005")

    def test_requires_cloudformation_permissions(self):
        statements = [self.valid_statements()[1]]

        errors = self.check_deployment("dev", statements)
        self.assert_rule(errors, "SEC005")

    def test_requires_passrole_permissions(self):
        statements = self.valid_statements()[:1]

        errors = self.check_deployment("dev", statements)
        self.assert_rule(errors, "SEC006")

    def test_rejects_wrong_passrole_role(self):
        statements = self.valid_statements()
        statements[1]["Resource"] = (
            "arn:aws:iam::123456789012:role/UnexpectedRole"
        )

        errors = self.check_deployment("dev", statements)
        self.assert_rule(errors, "SEC006")

    def test_rejects_missing_passrole_condition(self):
        statements = self.valid_statements()
        del statements[1]["Condition"]

        errors = self.check_deployment("dev", statements)
        self.assert_rule(errors, "SEC006")

    def test_rejects_passrole_to_ec2(self):
        statements = self.valid_statements()
        statements[1]["Condition"]["StringEquals"][
            "iam:PassedToService"
        ] = "ec2.amazonaws.com"

        errors = self.check_deployment("dev", statements)
        self.assert_rule(errors, "SEC006")

    def test_rejects_mixed_passrole_actions(self):
        statements = self.valid_statements()
        statements[1]["Action"] = [
            "iam:PassRole",
            "iam:CreateRole",
        ]

        errors = self.check_deployment("dev", statements)
        self.assert_rule(errors, "SEC006")


if __name__ == "__main__":
    unittest.main()
