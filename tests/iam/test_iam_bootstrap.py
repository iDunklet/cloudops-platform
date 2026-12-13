"""Offline regression tests for the dev IAM CloudFormation bootstrap."""

import unittest

from tests.helpers import PROJECT_ROOT, load_workflow_yaml


TEMPLATE = PROJECT_ROOT / "infrastructure" / "bootstrap" / "iam-dev.yaml"
STACK = (
    "arn:${AWS::Partition}:cloudformation:eu-north-1:"
    "${AWS::AccountId}:stack/CloudOps-dev/*"
)


class TestDevIAMBootstrap(unittest.TestCase):
    def setUp(self):
        self.resources = load_workflow_yaml(TEMPLATE)["Resources"]

    def role(self, name):
        return self.resources[name]["Properties"]

    def statements(self, name):
        return self.role(name)["Policies"][0]["PolicyDocument"]["Statement"]

    def test_only_expected_iam_resources(self):
        self.assertEqual(
            {key: value["Type"] for key, value in self.resources.items()},
            {
                "GitHubOIDCProvider": "AWS::IAM::OIDCProvider",
                "CloudFormationExecutionRole": "AWS::IAM::Role",
                "GitHubDeploymentRole": "AWS::IAM::Role",
                "GitHubChangeSetExecutionRole": "AWS::IAM::Role",
            },
        )

    def test_oidc_provider_and_restricted_preparer_trust(self):
        provider = self.resources["GitHubOIDCProvider"]["Properties"]
        self.assertEqual(
            provider["Url"], "https://token.actions.githubusercontent.com"
        )
        self.assertEqual(provider["ClientIdList"], ["sts.amazonaws.com"])

        github = self.role("GitHubDeploymentRole")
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
        execution = self.role("CloudFormationExecutionRole")
        self.assertEqual(execution["RoleName"], "CloudOps-CfnExecution-dev")
        self.assertEqual(
            execution["AssumeRolePolicyDocument"]["Statement"],
            [{
                "Effect": "Allow",
                "Principal": {"Service": "cloudformation.amazonaws.com"},
                "Action": "sts:AssumeRole",
            }],
        )
        statements = self.statements("CloudFormationExecutionRole")
        self.assertEqual(len(statements), 1)
        self.assertEqual(statements[0]["Effect"], "Allow")
        self.assertEqual(
            set(statements[0]["Action"]),
            {
                "dynamodb:CreateTable",
                "dynamodb:DescribeTable",
                "dynamodb:UpdateTable",
                "dynamodb:DeleteTable",
            },
        )
        self.assertEqual(
            statements[0]["Resource"],
            "arn:${AWS::Partition}:dynamodb:eu-north-1:"
            "${AWS::AccountId}:table/CloudOpsTasks-dev",
        )

    def test_preparer_can_create_and_inspect_only(self):
        statements = self.statements("GitHubDeploymentRole")
        self.assertEqual(len(statements), 3)
        create, pass_role, inspect = statements
        self.assertEqual(create["Action"], ["cloudformation:CreateChangeSet"])
        self.assertEqual(create["Resource"], STACK)
        self.assertEqual(
            create["Condition"],
            {
                "StringEquals": {
                    "cloudformation:RoleArn": "CloudFormationExecutionRole.Arn"
                },
                "StringLike": {
                    "cloudformation:ChangeSetName": "cloudops-dev-*"
                },
            },
        )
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
        self.assertEqual(
            set(inspect["Action"]),
            {
                "cloudformation:DescribeChangeSet",
                "cloudformation:DescribeStacks",
            },
        )
        self.assertEqual(inspect["Resource"], STACK)

    def test_executor_has_distinct_approval_environment(self):
        role = self.role("GitHubChangeSetExecutionRole")
        self.assertEqual(role["RoleName"], "CloudOps-GitHubExecute-dev")
        trust = role["AssumeRolePolicyDocument"]["Statement"]
        self.assertEqual(len(trust), 1)
        self.assertEqual(
            trust[0]["Principal"], {"Federated": "GitHubOIDCProvider"}
        )
        self.assertEqual(trust[0]["Action"], "sts:AssumeRoleWithWebIdentity")
        self.assertEqual(
            trust[0]["Condition"]["StringEquals"],
            {
                "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
                "token.actions.githubusercontent.com:sub": (
                    "repo:iDunklet/cloudops-platform:"
                    "environment:dev-change-set-approval"
                ),
            },
        )

    def test_executor_is_scoped_to_named_dev_change_sets(self):
        execute, inspect = self.statements("GitHubChangeSetExecutionRole")
        self.assertEqual(execute["Action"], "cloudformation:ExecuteChangeSet")
        self.assertEqual(execute["Resource"], STACK)
        self.assertEqual(
            execute["Condition"],
            {"StringLike": {
                "cloudformation:ChangeSetName": "cloudops-dev-*"
            }},
        )
        self.assertEqual(
            set(inspect["Action"]),
            {
                "cloudformation:DescribeChangeSet",
                "cloudformation:DescribeStacks",
            },
        )
        self.assertEqual(inspect["Resource"], STACK)

    def test_roles_cannot_bypass_separation(self):
        prep = self.statements("GitHubDeploymentRole")
        execute = self.statements("GitHubChangeSetExecutionRole")
        preparer_actions = set()
        executor_actions = set()
        for statement in prep:
            action = statement["Action"]
            preparer_actions.update(action if isinstance(action, list) else [action])
        for statement in execute:
            action = statement["Action"]
            executor_actions.update(action if isinstance(action, list) else [action])
        self.assertNotIn("cloudformation:ExecuteChangeSet", preparer_actions)
        self.assertNotIn("cloudformation:CreateChangeSet", executor_actions)
        self.assertNotIn("iam:PassRole", executor_actions)
        for action_set in (preparer_actions, executor_actions):
            self.assertFalse(action_set.intersection({
                "cloudformation:CreateStack",
                "cloudformation:UpdateStack",
                "cloudformation:DeleteStack",
            }))


if __name__ == "__main__":
    unittest.main()
