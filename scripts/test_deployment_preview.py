
"""Tests for offline deployment preview generation."""

import copy
import unittest

import yaml

from deployment.preview import build_preview
from deployment.validate import CloudFormationLoader, TEMPLATE_PATH
from iam_checks.config import PROJECT_ROOT


class TestDeploymentPreview(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.template_bytes = (
            PROJECT_ROOT / TEMPLATE_PATH
        ).read_bytes()

        cls.template = yaml.load(
            cls.template_bytes.decode("utf-8"),
            Loader=CloudFormationLoader,
        )

    def test_valid_dev_preview(self):
        preview = build_preview(
            "dev",
            self.template,
            self.template_bytes,
        )

        self.assertEqual(preview["environment"], "dev")
        self.assertEqual(preview["region"], "eu-north-1")
        self.assertEqual(
            preview["stack_name"],
            "CloudOps-dev",
        )

    def test_prod_preview_is_rejected(self):
        with self.assertRaises(ValueError):
            build_preview(
                "prod",
                self.template,
                self.template_bytes,
            )

    def test_preview_does_not_claim_aws_execution(self):
        preview = build_preview(
            "dev",
            self.template,
            self.template_bytes,
        )

        self.assertEqual(
            preview["change_set_status"],
            "not_created",
        )
        self.assertFalse(preview["aws_api_calls_performed"])
        self.assertTrue(preview["requires_manual_approval"])

    def test_invalid_template_is_rejected(self):
        template = copy.deepcopy(self.template)

        template["Resources"]["TasksTable"][
            "Properties"
        ]["TableName"] = {"Sub": "WrongName"}

        with self.assertRaises(ValueError):
            build_preview(
                "dev",
                template,
                self.template_bytes,
            )

    def test_template_fingerprint_is_present(self):
        preview = build_preview(
            "dev",
            self.template,
            self.template_bytes,
        )

        self.assertEqual(
            len(preview["template_sha256"]),
            64,
        )


if __name__ == "__main__":
    unittest.main()
