"""Prevent policy drift between JSON fixtures and dev bootstrap YAML."""

import json
import unittest

from iam_checks.config import AWS_ACCOUNT_ID, IAM_DIRECTORY
from tests.helpers import PROJECT_ROOT, load_workflow_yaml


BOOTSTRAP = PROJECT_ROOT / "infrastructure" / "bootstrap" / "iam-dev.yaml"


def policy_file(relative_path):
    return json.loads(
        (IAM_DIRECTORY / relative_path).read_text(encoding="utf-8")
    )


def resolve_arn(value):
    """Expand offline pseudo-parameters without contacting AWS."""
    return (
        value.replace("${AWS::Partition}", "aws")
        .replace("${AWS::AccountId}", AWS_ACCOUNT_ID)
    )


class TestDevIAMPolicyParity(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.resources = load_workflow_yaml(BOOTSTRAP)["Resources"]
        cls.github = cls.resources["GitHubDeploymentRole"]["Properties"]
        cls.executor = cls.resources["GitHubChangeSetExecutionRole"]["Properties"]
        cls.execution = cls.resources["CloudFormationExecutionRole"]["Properties"]

    def test_execution_role_trust_matches_json(self):
        expected = policy_file(
            "cloudformation-execution/cloudformation-execution-trust-policy.json"
        )
        self.assertEqual(
            self.execution["AssumeRolePolicyDocument"]["Statement"],
            expected["Statement"],
        )

    def test_execution_role_permissions_match_json(self):
        expected = policy_file(
            "cloudformation-execution/cloudformation-dev-execution-permissions.json"
        )["Statement"][0]
        statements = self.execution["Policies"][0]["PolicyDocument"]["Statement"]
        self.assertEqual(len(statements), 1)
        actual = statements[0]
        self.assertEqual(actual["Effect"], expected["Effect"])
        self.assertEqual(set(actual["Action"]), set(expected["Action"]))
        self.assertEqual(resolve_arn(actual["Resource"]), expected["Resource"])

    def test_preparer_oidc_conditions_match_json(self):
        expected = policy_file(
            "github-deployment/github-dev-trust-policy.json"
        )["Statement"][0]
        actual_statements = self.github["AssumeRolePolicyDocument"]["Statement"]
        self.assertEqual(len(actual_statements), 1)
        actual = actual_statements[0]
        self.assertEqual(actual["Effect"], expected["Effect"])
        self.assertEqual(actual["Action"], expected["Action"])
        self.assertEqual(actual["Condition"], expected["Condition"])
        self.assertEqual(
            actual["Principal"]["Federated"], "GitHubOIDCProvider"
        )
        provider = self.resources["GitHubOIDCProvider"]["Properties"]
        self.assertEqual(
            provider["Url"], "https://token.actions.githubusercontent.com"
        )
        self.assertEqual(provider["ClientIdList"], ["sts.amazonaws.com"])

    def test_preparer_permissions_match_json(self):
        expected = policy_file(
            "github-deployment/github-dev-deployment-permissions.json"
        )["Statement"]
        actual = self.github["Policies"][0]["PolicyDocument"]["Statement"]
        self.assertEqual(len(actual), len(expected))
        for index in (0, 1, 2):
            self.assertEqual(actual[index]["Sid"], expected[index]["Sid"])
            self.assertEqual(actual[index]["Action"], expected[index]["Action"])
            self.assertEqual(actual[index]["Effect"], expected[index]["Effect"])
            if index != 1:
                self.assertEqual(
                    resolve_arn(actual[index]["Resource"]),
                    expected[index]["Resource"],
                )
        self.assertEqual(actual[0]["Resource"], actual[2]["Resource"])
        self.assertEqual(
            actual[0]["Condition"]["StringEquals"]["cloudformation:RoleArn"],
            "CloudFormationExecutionRole.Arn",
        )
        self.assertEqual(
            expected[0]["Condition"]["StringEquals"]["cloudformation:RoleArn"],
            expected[1]["Resource"],
        )
        # YAML and JSON must enforce the same preparer name namespace.
        self.assertEqual(
            actual[0]["Condition"]["StringLike"],
            expected[0]["Condition"]["StringLike"],
        )
        self.assertEqual(
            expected[0]["Condition"]["StringLike"],
            {"cloudformation:ChangeSetName": "cloudops-dev-*"},
        )
        self.assertEqual(
            actual[1]["Resource"], "CloudFormationExecutionRole.Arn"
        )
        self.assertEqual(
            expected[1]["Resource"],
            f"arn:aws:iam::{AWS_ACCOUNT_ID}:role/"
            + self.execution["RoleName"],
        )
        self.assertEqual(actual[1]["Condition"], expected[1]["Condition"])

    def test_executor_oidc_conditions_match_json(self):
        expected = policy_file(
            "github-deployment/github-dev-execute-trust-policy.json"
        )["Statement"][0]
        actual = self.executor["AssumeRolePolicyDocument"]["Statement"][0]
        self.assertEqual(actual["Effect"], expected["Effect"])
        self.assertEqual(actual["Sid"], expected["Sid"])
        self.assertEqual(actual["Action"], expected["Action"])
        self.assertEqual(actual["Condition"], expected["Condition"])
        self.assertEqual(
            actual["Principal"]["Federated"], "GitHubOIDCProvider"
        )

    def test_executor_permissions_match_json(self):
        expected = policy_file(
            "github-deployment/github-dev-execute-permissions.json"
        )["Statement"]
        actual = self.executor["Policies"][0]["PolicyDocument"]["Statement"]
        self.assertEqual(len(actual), 2)
        for found, wanted in zip(actual, expected):
            self.assertEqual(found["Sid"], wanted["Sid"])
            self.assertEqual(found["Effect"], wanted["Effect"])
            self.assertEqual(found["Action"], wanted["Action"])
            self.assertEqual(resolve_arn(found["Resource"]), wanted["Resource"])
            self.assertEqual(found.get("Condition"), wanted.get("Condition"))


if __name__ == "__main__":
    unittest.main()
