"""Offline dev preflight tests. No credentials or installed SDK needed."""

import io
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import Mock, patch

from scripts import preflight
from tests.helpers import PROJECT_ROOT, load_workflow_yaml

ACCOUNT = "0" * 12
SOURCE = f"arn:aws:iam::{ACCOUNT}:role/managed/AccountFullAccessRole"


def pages(**request):
    rows = [
        {
            "EvalActionName": action,
            "EvalDecision": "allowed",
            "OrganizationsDecisionDetail": {"AllowedByOrganizations": True},
            "ResourceSpecificResults": [{
                "EvalResourceName": request["ResourceArns"][0],
                "EvalResourceDecision": "allowed",
            }],
        }
        for action in request["ActionNames"]
    ]
    return [{"EvaluationResults": rows[:1]}, {"EvaluationResults": rows[1:]}]


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.sts = Mock(spec=["get_caller_identity"])
        self.sts.get_caller_identity.return_value = {"Account": ACCOUNT}
        self.iam = Mock(spec=["get_role", "get_paginator"])
        self.iam.get_role.return_value = {"Role": {"Arn": SOURCE}}
        self.paginate = self.iam.get_paginator.return_value.paginate
        self.paginate.side_effect = pages
        self.sdk = Mock()
        self.sdk.Session.return_value.client.side_effect = [self.sts, self.iam]

    def invoke(self, *args):
        errors = Mock(BotoCoreError=RuntimeError, ClientError=PermissionError)
        output = io.StringIO()
        with patch.dict(sys.modules, {"boto3": self.sdk, "botocore.exceptions": errors}):
            with redirect_stdout(output), redirect_stderr(output):
                code = preflight.main(list(args))
        self.assertNotIn(ACCOUNT, output.getvalue())
        return code, output.getvalue()

    def test_preview_avoids_session(self):
        code, output = self.invoke()
        self.assertEqual(code, 0)
        self.assertIn("Offline preview", output)
        self.sdk.Session.assert_not_called()

    def test_plan_matches_template_and_regions(self):
        template = load_workflow_yaml(PROJECT_ROOT / "infrastructure/bootstrap/iam-dev.yaml")
        resources = template["Resources"]
        names = {r["Properties"]["RoleName"] for r in resources.values()
                 if r["Type"] == "AWS::IAM::Role"}
        issuer = resources["GitHubOIDCProvider"]["Properties"]["Url"].removeprefix("https://")
        groups = preflight.plan(ACCOUNT)
        self.assertEqual({g.label for g in groups[1:4]}, names)
        self.assertEqual(groups[-1].resource, f"arn:aws:iam::{ACCOUNT}:oidc-provider/{issuer}")
        self.assertEqual([g.region for g in groups], ["eu-north-1"] + ["us-east-1"] * 4)

    def test_all_groups_and_pages(self):
        code, output = self.invoke("--simulate")
        self.assertEqual(code, 0)
        self.assertIn("25/25 allowed", output)
        self.assertEqual(self.paginate.call_count, 5)
        for call, group in zip(self.paginate.call_args_list, preflight.plan(ACCOUNT)):
            self.assertEqual(call.kwargs["PolicySourceArn"], SOURCE)
            self.assertEqual(call.kwargs["ResourceArns"], [group.resource])
            self.assertEqual(call.kwargs["ContextEntries"][0]["ContextKeyValues"], [group.region])
        self.iam.get_paginator.assert_called_with("simulate_principal_policy")

    def test_denial_changes_exit_status(self):
        def denied(**request):
            result = pages(**request)
            result[0]["EvaluationResults"][0]["EvalDecision"] = "explicitDeny"
            return result
        self.paginate.side_effect = denied
        code, output = self.invoke("--simulate")
        self.assertEqual(code, 1)
        self.assertIn("20/25 allowed", output)
        self.assertIn("explicitDeny", output)

    def test_no_false_allow(self):
        row = dict(EvalResourceName="*", EvalDecision="allowed",
                   OrganizationsDecisionDetail={"AllowedByOrganizations": True})
        self.assertEqual(preflight.assess(row, "*"), "allowed")
        for change in (
            {"EvalDecision": "implicitDeny"}, {"EvalDecision": "unknown"},
            {"MissingContextValues": ["key"]}, {"EvalResourceName": "other"},
            {"OrganizationsDecisionDetail": {}},
            {"OrganizationsDecisionDetail": {"AllowedByOrganizations": False}},
            {"ResourceSpecificResults": [{"EvalResourceName": "other"}]},
            {"ResourceSpecificResults": [{"EvalResourceName": "*",
                                          "EvalResourceDecision": "implicitDeny"}]},
            {"ResourceSpecificResults": [{"EvalResourceName": "*",
                                          "EvalResourceDecision": "allowed",
                                          "MissingContextValues": ["key"]}]},
        ):
            with self.subTest(change=change):
                self.assertNotEqual(preflight.assess(row | change, "*"), "allowed")

    def test_incomplete_duplicate_or_unexpected_results(self):
        group = preflight.plan(ACCOUNT)[0]
        rows = pages(ActionNames=group.actions, ResourceArns=["*"])[0]["EvaluationResults"]
        for invalid in (rows, rows * 2, [{"EvalActionName": "unexpected"}]):
            self.paginate.side_effect = None
            self.paginate.return_value = [{"EvaluationResults": invalid}]
            with self.assertRaises(ValueError):
                preflight.simulate(self.iam, SOURCE, group)

    def test_cross_account_role_stops_before_simulation(self):
        self.iam.get_role.return_value = {"Role": {"Arn": SOURCE.replace(ACCOUNT, "1" * 12)}}
        self.assertEqual(self.invoke("--simulate")[0], 2)
        self.paginate.assert_not_called()

    def test_sdk_errors_are_redacted(self):
        self.paginate.side_effect = PermissionError(SOURCE)
        self.assertEqual(self.invoke("--simulate")[0], 2)
