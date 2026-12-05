
import json
import tempfile
import unittest
from pathlib import Path

from validate_iam import validate_policy


class TestIAMValidation(unittest.TestCase):

    def check_policy(self, filename, statement):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / filename
            path.write_text(
                json.dumps({
                    "Version": "2012-10-17",
                    "Statement": [statement],
                }),
                encoding="utf-8",
            )
            return validate_policy(path)

    def test_dev_cannot_mix_cloudformation_with_extra_actions(self):
        errors = self.check_policy(
            "github-dev-deployment-permissions.json",
            {
                "Effect": "Allow",
                "Action": [
                    "cloudformation:CreateStack",
                    "cloudformation:UpdateStack",
                    "cloudformation:DescribeStacks",
                    "s3:DeleteBucket",
                ],
                "Resource": (
                    "arn:aws:cloudformation:eu-north-1:"
                    "123456789012:stack/CloudOps-dev/*"
                ),
            },
        )

        self.assertTrue(
            any("SEC005" in error for error in errors)
        )

    def test_dev_requires_cloudformation_permissions(self):
        errors = self.check_policy(
            "github-dev-deployment-permissions.json",
            {
                "Effect": "Allow",
                "Action": "iam:PassRole",
                "Resource": (
                    "arn:aws:iam::123456789012:"
                    "role/CloudOps-CfnExecution-dev"
                ),
            },
        )

        self.assertTrue(
            any("SEC005" in error for error in errors)
        )

    def test_valid_dev_passrole(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "github-dev-deployment-permissions.json"

            policy = {
                "Version": "2012-10-17",
                "Statement": [
                    {
                        "Effect": "Allow",
                        "Action": [
                            "cloudformation:CreateStack",
                            "cloudformation:UpdateStack",
                            "cloudformation:DescribeStacks",
                        ],
                        "Resource": (
                            "arn:aws:cloudformation:eu-north-1:"
                            "123456789012:stack/CloudOps-dev/*"
                        ),
                    },
                    {
                        "Effect": "Allow",
                        "Action": "iam:PassRole",
                        "Resource": (
                            "arn:aws:iam::123456789012:"
                            "role/CloudOps-CfnExecution-dev"
                        ),
                    },
                ],
            }

            path.write_text(
                json.dumps(policy),
                encoding="utf-8",
            )

            errors = validate_policy(path)
            self.assertEqual(errors, [])

    def test_wildcard_actions(self):
        errors = self.check_policy(
            "github-dev-deployment-permissions.json",
            {
                "Effect": "Allow",
                "Action": "*",
                "Resource": "*",
            },
        )
        self.assertTrue(any("SEC001" in error for error in errors))
        self.assertTrue(any("SEC002" in error for error in errors))

    def test_wildcard_passrole(self):
        errors = self.check_policy(
            "github-dev-deployment-permissions.json",
            {
                "Effect": "Allow",
                "Action": "iam:PassRole",
                "Resource": "arn:aws:iam::123456789012:role/*",
            },
        )
        self.assertTrue(any("SEC003" in error for error in errors))

    def test_dev_cannot_reference_prod(self):
        errors = self.check_policy(
            "github-dev-deployment-permissions.json",
            {
                "Effect": "Allow",
                "Action": "iam:PassRole",
                "Resource": (
                    "arn:aws:iam::123456789012:"
                    "role/CloudOps-CfnExecution-prod"
                ),
            },
        )
        self.assertTrue(any("SEC004" in error for error in errors))

    def test_prod_cannot_reference_dev(self):
        errors = self.check_policy(
            "cloudformation-prod-execution-permissions.json",
            {
                "Effect": "Allow",
                "Action": "dynamodb:DescribeTable",
                "Resource": (
                    "arn:aws:dynamodb:eu-north-1:"
                    "123456789012:table/CloudOpsTasks-dev"
                ),
            },
        )
        self.assertTrue(any("SEC004" in error for error in errors))

    def test_valid_dev_cloudformation_stack(self):
        errors = self.check_policy(
            "github-dev-deployment-permissions.json",
            {
                "Effect": "Allow",
                "Action": [
                    "cloudformation:CreateStack",
                    "cloudformation:UpdateStack",
                    "cloudformation:DescribeStacks",
                ],
                "Resource": (
                    "arn:aws:cloudformation:eu-north-1:"
                    "123456789012:stack/CloudOps-dev/*"
                ),
            },
        )
        self.assertEqual(errors, [])

    def test_dev_cannot_manage_another_stack(self):
        errors = self.check_policy(
            "github-dev-deployment-permissions.json",
            {
                "Effect": "Allow",
                "Action": [
                    "cloudformation:CreateStack",
                    "cloudformation:UpdateStack",
                    "cloudformation:DescribeStacks",
                ],
                "Resource": (
                    "arn:aws:cloudformation:eu-north-1:"
                    "123456789012:stack/AnotherProject/*"
                ),
            },
        )
        self.assertTrue(any("SEC005" in error for error in errors))

    def test_dev_cannot_add_delete_stack(self):
        errors = self.check_policy(
            "github-dev-deployment-permissions.json",
            {
                "Effect": "Allow",
                "Action": [
                    "cloudformation:CreateStack",
                    "cloudformation:UpdateStack",
                    "cloudformation:DescribeStacks",
                    "cloudformation:DeleteStack",
                ],
                "Resource": (
                    "arn:aws:cloudformation:eu-north-1:"
                    "123456789012:stack/CloudOps-dev/*"
                ),
            },
        )
        self.assertTrue(any("SEC005" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
