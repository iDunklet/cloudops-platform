"""Offline dev inventory checks with a restricted SDK surface."""

import io
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import Mock, call, patch

from scripts import inventory

ACCOUNT = "0" * 12


class ClientError(Exception):
    def __init__(self, code, message=ACCOUNT):
        super().__init__(message)
        self.response = {"Error": {"Code": code, "Message": message}}


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.sts = Mock(spec=["get_caller_identity"])
        self.sts.get_caller_identity.return_value = {"Account": ACCOUNT}
        self.iam = Mock(spec=["get_role", "get_open_id_connect_provider"])
        self.cfn = Mock(spec=["describe_stacks"])
        self.iam.get_role.side_effect = ClientError("NoSuchEntity")
        self.provider = self.iam.get_open_id_connect_provider
        self.provider.side_effect = ClientError("NoSuchEntity")
        self.stack = self.cfn.describe_stacks
        self.stack.side_effect = ClientError("ValidationError", "Stack with id CloudOps-dev does not exist")
        self.sdk = Mock()
        self.client = self.sdk.Session.return_value.client
        self.client.side_effect = [self.sts, self.iam, self.cfn]

    def invoke(self, *args):
        errors = Mock(BotoCoreError=RuntimeError, ClientError=ClientError)
        output = io.StringIO()
        with patch.dict(sys.modules, {"boto3": self.sdk, "botocore.exceptions": errors}):
            with redirect_stdout(output), redirect_stderr(output):
                code = inventory.main(list(args))
        self.assertNotIn(ACCOUNT, output.getvalue())
        return code, output.getvalue()

    def test_preview_without_session(self):
        code, output = self.invoke()
        self.assertEqual(code, 0)
        self.assertIn("Offline preview", output)
        self.sdk.Session.assert_not_called()

    def test_missing_sdk(self):
        with patch.dict(sys.modules, {"boto3": None}), redirect_stderr(io.StringIO()):
            self.assertEqual(inventory.main(["--discover"]), 2)

    def test_all_absent_and_scoped(self):
        code, output = self.invoke("--discover")
        self.assertEqual(code, 0)
        self.assertEqual(output.count(": absent"), 5)
        self.assertEqual(self.client.call_args_list, [
            call("sts", region_name="eu-north-1"), call("iam", region_name="us-east-1"),
            call("cloudformation", region_name="eu-north-1"),
        ])
        self.assertEqual(self.iam.get_role.call_args_list,
                         [call(RoleName=name) for name in inventory.DEV_ROLE_NAMES])
        self.provider.assert_called_once_with(
            OpenIDConnectProviderArn=f"arn:aws:iam::{ACCOUNT}:oidc-provider/token.actions.githubusercontent.com")
        self.stack.assert_called_once_with(StackName="CloudOps-dev")

    def test_existing_targets(self):
        self.iam.get_role.side_effect = lambda RoleName: {"Role": {"RoleName": RoleName.lower()}}
        self.provider.side_effect = None
        self.provider.return_value = {"Url": "https://token.actions.githubusercontent.com"}
        self.stack.side_effect = None
        self.stack.return_value = {"Stacks": [{"StackName": "CloudOps-dev", "StackId": ACCOUNT}]}
        code, output = self.invoke("--discover")
        self.assertEqual(code, 1)
        self.assertEqual(output.count(": exists"), 5)

    def test_denial_overrides_collision(self):
        self.iam.get_role.side_effect = ClientError("AccessDenied")
        self.provider.side_effect = None
        self.provider.return_value = {"Url": inventory.GITHUB_ISSUER}
        code, output = self.invoke("--discover")
        self.assertEqual(code, 2)
        self.assertIn(": exists", output)
        self.assertEqual(output.count(": inconclusive"), 3)

    def test_unrelated_validation_error(self):
        self.stack.side_effect = ClientError("ValidationError", "Stack with id other does not exist")
        self.assertEqual(self.invoke("--discover")[0], 2)

    def test_malformed_or_partial_responses(self):
        self.iam.get_role.side_effect = [RuntimeError(ACCOUNT), {}, {"Role": {"RoleName": ACCOUNT}}]
        self.provider.side_effect = None
        self.provider.return_value = {"Url": ACCOUNT}
        self.stack.side_effect = None
        self.stack.return_value = {"Stacks": [{"StackName": inventory.STACK}], "NextToken": ACCOUNT}
        code, output = self.invoke("--discover")
        self.assertEqual(code, 2)
        self.assertEqual(output.count(": inconclusive"), 5)

    def test_invalid_identity_stops_lookups(self):
        self.sts.get_caller_identity.return_value = {"Account": "invalid"}
        self.assertEqual(self.invoke("--discover")[0], 2)
        self.assertEqual(self.client.call_count, 1)

    def test_session_error_is_redacted(self):
        self.sdk.Session.side_effect = RuntimeError(ACCOUNT)
        self.assertEqual(self.invoke("--discover")[0], 2)
