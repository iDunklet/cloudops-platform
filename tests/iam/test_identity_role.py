"""Lock down the standalone diagnostic role independently of deployment IAM."""

import unittest

from tests.helpers import PROJECT_ROOT, load_workflow_yaml


class TestIdentityRole(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.template = load_workflow_yaml(
            PROJECT_ROOT / "infrastructure/bootstrap/identity-dev.yaml"
        )
        cls.role = cls.template["Resources"]["GitHubIdentityRole"]

    def test_only_diagnostic_role_with_unconditional_deny(self):
        self.assertEqual(set(self.template), {"AWSTemplateFormatVersion", "Description", "Resources"})
        self.assertEqual(list(self.template["Resources"]), ["GitHubIdentityRole"])
        self.assertEqual(set(self.role), {"Type", "Properties"})
        self.assertEqual(self.role["Type"], "AWS::IAM::Role")
        props = self.role["Properties"]
        self.assertEqual(set(props), {"RoleName", "AssumeRolePolicyDocument", "Policies"})
        self.assertEqual(props["RoleName"], "CloudOps-GitHubIdentity-dev")
        self.assertEqual(props["Policies"], [{
            "PolicyName": "DenyAllDiagnosticActions",
            "PolicyDocument": {
                "Version": "2012-10-17",
                "Statement": [{"Effect": "Deny", "Action": "*", "Resource": "*"}],
            },
        }])

    def test_exact_provider_audience_and_immutable_environment_subject(self):
        trust = self.role["Properties"]["AssumeRolePolicyDocument"]
        self.assertEqual(trust, {
            "Version": "2012-10-17",
            "Statement": [{
                "Effect": "Allow",
                "Action": "sts:AssumeRoleWithWebIdentity",
                "Principal": {"Federated": {"Fn::Sub": (
                    "arn:${AWS::Partition}:iam::${AWS::AccountId}:"
                    "oidc-provider/token.actions.githubusercontent.com"
                )}},
                "Condition": {"StringEquals": {
                    "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
                    "token.actions.githubusercontent.com:sub": (
                        "repo:iDunklet@152725396/cloudops-platform@1469290612:"
                        "environment:dev-identity"
                    ),
                }},
            }],
        })
