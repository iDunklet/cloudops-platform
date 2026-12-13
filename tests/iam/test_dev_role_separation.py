"""Offline regression tests for separation of dev change-set IAM duties."""

import json
import tempfile
import unittest
from pathlib import Path

from iam_checks.config import IAM_DIRECTORY
from iam_checks.oidc import validate_oidc_trust
from validate_iam import validate_policy


POLICIES = IAM_DIRECTORY / "github-deployment"
PREPARER = "github-dev-deployment-permissions.json"
EXECUTOR = "github-dev-execute-permissions.json"
EXECUTOR_TRUST = "github-dev-execute-trust-policy.json"


def load(name):
    return json.loads((POLICIES / name).read_text(encoding="utf-8"))


def check_policy(policy, name):
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / name
        path.write_text(json.dumps(policy), encoding="utf-8")
        return validate_policy(path)


class TestDevRoleSeparation(unittest.TestCase):

    def assert_rejected(self, policy, filename, rule="SEC008"):
        errors = check_policy(policy, filename)
        self.assertTrue(
            any(rule in message for message in errors),
            f"Expected {rule} for {filename}, got {errors}",
        )

    def test_preparer_policy_passes(self):
        self.assertEqual(validate_policy(POLICIES / PREPARER), [])

    def test_executor_policy_passes(self):
        self.assertEqual(validate_policy(POLICIES / EXECUTOR), [])

    def test_executor_trust_passes(self):
        self.assertEqual(validate_policy(POLICIES / EXECUTOR_TRUST), [])

    def test_executor_trust_cannot_assume_preparer_environment(self):
        trust = load(EXECUTOR_TRUST)
        self.assertTrue(validate_oidc_trust(trust, "dev"))

    def test_preparer_rejects_direct_create_stack(self):
        policy = load(PREPARER)
        policy["Statement"][0]["Action"].append("cloudformation:CreateStack")
        self.assert_rejected(policy, PREPARER, "SEC005")

    def test_preparer_rejects_direct_update_stack(self):
        policy = load(PREPARER)
        policy["Statement"][0]["Action"].append("cloudformation:UpdateStack")
        self.assert_rejected(policy, PREPARER, "SEC005")

    def test_preparer_cannot_execute_change_sets(self):
        policy = load(PREPARER)
        policy["Statement"][0]["Action"].append("cloudformation:ExecuteChangeSet")
        self.assert_rejected(policy, PREPARER, "SEC005")

    def test_preparer_rejects_missing_change_set_name_condition(self):
        policy = load(PREPARER)
        del policy["Statement"][0]["Condition"]["StringLike"]
        self.assert_rejected(policy, PREPARER)

    def test_preparer_rejects_broader_change_set_prefix(self):
        policy = load(PREPARER)
        policy["Statement"][0]["Condition"]["StringLike"][
            "cloudformation:ChangeSetName"
        ] = "*"
        self.assert_rejected(policy, PREPARER)

    def test_preparer_rejects_prod_change_set_prefix(self):
        policy = load(PREPARER)
        policy["Statement"][0]["Condition"]["StringLike"][
            "cloudformation:ChangeSetName"
        ] = "cloudops-prod-*"
        self.assert_rejected(policy, PREPARER)

    def test_preparer_requires_specific_cloudformation_role(self):
        policy = load(PREPARER)
        del policy["Statement"][0]["Condition"]
        self.assert_rejected(policy, PREPARER)

    def test_preparer_rejects_any_extra_statement(self):
        policy = load(PREPARER)
        policy["Statement"].append({
            "Sid": "Extra",
            "Effect": "Allow",
            "Action": "dynamodb:DescribeTable",
            "Resource": (
                "arn:aws:dynamodb:eu-north-1:"
                "123456789012:table/CloudOpsTasks-dev"
            ),
        })
        self.assert_rejected(policy, PREPARER)

    def test_executor_cannot_create_change_sets(self):
        policy = load(EXECUTOR)
        policy["Statement"][0]["Action"] = "cloudformation:CreateChangeSet"
        self.assert_rejected(policy, EXECUTOR, "SEC005")

    def test_executor_cannot_pass_roles(self):
        policy = load(EXECUTOR)
        policy["Statement"].append({
            "Sid": "PassAny",
            "Effect": "Allow",
            "Action": "iam:PassRole",
            "Resource": "arn:aws:iam::123456789012:role/CloudOps-CfnExecution-dev",
        })
        self.assert_rejected(policy, EXECUTOR)

    def test_executor_cannot_update_stack_directly(self):
        policy = load(EXECUTOR)
        policy["Statement"][0]["Action"] = "cloudformation:UpdateStack"
        self.assert_rejected(policy, EXECUTOR, "SEC005")

    def test_executor_rejects_broader_change_set_prefix(self):
        policy = load(EXECUTOR)
        policy["Statement"][0]["Condition"]["StringLike"][
            "cloudformation:ChangeSetName"
        ] = "*"
        self.assert_rejected(policy, EXECUTOR)

    def test_executor_cannot_run_without_name_condition(self):
        policy = load(EXECUTOR)
        del policy["Statement"][0]["Condition"]
        self.assert_rejected(policy, EXECUTOR)

    def test_executor_cannot_access_prod_stack(self):
        policy = load(EXECUTOR)
        policy["Statement"][0]["Resource"] = (
            "arn:aws:cloudformation:eu-north-1:"
            "123456789012:stack/CloudOps-prod/*"
        )
        self.assert_rejected(policy, EXECUTOR, "SEC005")

    def test_executor_trust_rejects_wildcard_subject(self):
        trust = load(EXECUTOR_TRUST)
        trust["Statement"][0]["Condition"]["StringEquals"][
            "token.actions.githubusercontent.com:sub"
        ] = "repo:iDunklet/cloudops-platform:*"
        self.assert_rejected(trust, EXECUTOR_TRUST, "restricted")

    def test_executor_trust_rejects_extra_statement(self):
        trust = load(EXECUTOR_TRUST)
        trust["Statement"].append({
            "Effect": "Allow",
            "Principal": {"AWS": "*"},
            "Action": "sts:AssumeRole",
        })
        self.assert_rejected(trust, EXECUTOR_TRUST, "exactly one")


if __name__ == "__main__":
    unittest.main()
