"""Offline regression tests for the dev IAM CloudFormation bootstrap."""

import unittest
from pathlib import Path

import yaml


TEMPLATE = (
    Path(__file__).resolve().parents[1]
    / "infrastructure"
    / "bootstrap"
    / "iam-dev.yaml"
)


class TestDevIAMBootstrap(unittest.TestCase):

    def setUp(self):
        with TEMPLATE.open(encoding="utf-8") as file:
            self.resources = yaml.load(
                file, Loader=yaml.BaseLoader
            )["Resources"]

    def test_only_expected_iam_resources(self):
        self.assertEqual(
            {key: value["Type"] for key, value in self.resources.items()},
            {
                "GitHubOIDCProvider": "AWS::IAM::OIDCProvider",
                "CloudFormationExecutionRole": "AWS::IAM::Role",
                "GitHubDeploymentRole": "AWS::IAM::Role",
            },
        )

    def test_oidc_provider_and_restricted_github_trust(self):
        provider = self.resources["GitHubOIDCProvider"]["Properties"]
        self.assertEqual(
            provider["Url"], "https://token.actions.githubusercontent.com"
        )
        self.assertEqual(provider["ClientIdList"], ["sts.amazonaws.com"])

        github = self.resources["GitHubDeploymentRole"]["Properties"]
        self.assertEqual(github["RoleName"], "CloudOps-GitHubDeploy-dev")
        statements = github["AssumeRolePolicyDocument"]["Statement"]
        self.assertEqual(len(statements), 1)
        trust = statements[0]
        self.assertEqual(trust["Effect"], "Allow")
        self.assertEqual(
            trust["Principal"], {"Federated": "GitHubOIDCProvider"}
        )
        self.assertEqual(trust["Action"], "sts:AssumeRoleWithWebIdentity")
        self.assertEqual(
            trust["Condition"],
            {"StringEquals": {
                "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
                "token.actions.githubusercontent.com:sub": (
                    "repo:iDunklet/cloudops-platform:environment:dev"
                ),
            }},
        )

    def test_execution_role_only_manages_dev_table(self):
        execution = self.resources["CloudFormationExecutionRole"]["Properties"]
        self.assertEqual(
            execution["RoleName"], "CloudOps-CfnExecution-dev"
        )
        trust = execution["AssumeRolePolicyDocument"]["Statement"]
        self.assertEqual(
            trust,
            [{
                "Effect": "Allow",
                "Principal": {"Service": "cloudformation.amazonaws.com"},
                "Action": "sts:AssumeRole",
            }],
        )
        policies = execution["Policies"]
        self.assertEqual(len(policies), 1)
        statements = policies[0]["PolicyDocument"]["Statement"]
        self.assertEqual(len(statements), 1)
        statement = statements[0]
        self.assertEqual(statement["Effect"], "Allow")
        self.assertEqual(
            set(statement["Action"]),
            {
                "dynamodb:CreateTable",
                "dynamodb:DescribeTable",
                "dynamodb:UpdateTable",
                "dynamodb:DeleteTable",
            },
        )
        self.assertEqual(
            statement["Resource"],
            "arn:${AWS::Partition}:dynamodb:eu-north-1:"
            "${AWS::AccountId}:table/CloudOpsTasks-dev",
        )

    def test_github_deployment_permissions_are_scoped(self):
        github = self.resources["GitHubDeploymentRole"]["Properties"]
        policies = github["Policies"]
        self.assertEqual(len(policies), 1)
        statements = policies[0]["PolicyDocument"]["Statement"]
        self.assertEqual(len(statements), 2)
        stack, pass_role = statements
        self.assertEqual(stack["Effect"], "Allow")
        self.assertEqual(
            set(stack["Action"]),
            {
                "cloudformation:CreateStack",
                "cloudformation:UpdateStack",
                "cloudformation:DescribeStacks",
            },
        )
        self.assertEqual(
            stack["Resource"],
            "arn:${AWS::Partition}:cloudformation:eu-north-1:"
            "${AWS::AccountId}:stack/CloudOps-dev/*",
        )
        self.assertEqual(pass_role["Effect"], "Allow")
        self.assertEqual(pass_role["Action"], "iam:PassRole")
        self.assertEqual(
            pass_role["Resource"], "CloudFormationExecutionRole.Arn"
        )
        self.assertEqual(
            pass_role["Condition"],
            {"StringEquals": {
                "iam:PassedToService": "cloudformation.amazonaws.com"
            }},
        )


if __name__ == "__main__":
    unittest.main()
