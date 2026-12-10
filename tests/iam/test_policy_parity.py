"""Guard the dev IAM CloudFormation bootstrap against JSON policy drift."""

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
    """Expand CloudFormation pseudo parameters to existing offline IAM fixtures."""
    return (
        value.replace("${AWS::Partition}", "aws")
        .replace("${AWS::AccountId}", AWS_ACCOUNT_ID)
    )


class TestDevIAMPolicyParity(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.resources = load_workflow_yaml(BOOTSTRAP)["Resources"]
        cls.github = cls.resources["GitHubDeploymentRole"]["Properties"]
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

    def test_github_oidc_conditions_match_json(self):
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

    def test_github_deployment_permissions_match_json(self):
        expected = policy_file(
            "github-deployment/github-dev-deployment-permissions.json"
        )["Statement"]
        actual = self.github["Policies"][0]["PolicyDocument"]["Statement"]
        self.assertEqual(len(actual), 2)
        self.assertEqual(set(actual[0]["Action"]), set(expected[0]["Action"]))
        self.assertEqual(resolve_arn(actual[0]["Resource"]), expected[0]["Resource"])
        self.assertEqual(actual[1]["Action"], expected[1]["Action"])
        self.assertEqual(actual[1]["Condition"], expected[1]["Condition"])
        self.assertEqual(
            actual[1]["Resource"], "CloudFormationExecutionRole.Arn"
        )
        self.assertEqual(
            expected[1]["Resource"],
            f"arn:aws:iam::{AWS_ACCOUNT_ID}:role/"
            + self.execution["RoleName"],
        )


if __name__ == "__main__":
    unittest.main()
