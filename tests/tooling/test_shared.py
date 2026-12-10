"""Tests for reusable configuration and CloudFormation YAML parsing."""

import tempfile
import unittest
from pathlib import Path

from shared.cloudformation import read_cloudformation_template
from shared.config import (
    APPLICATION_TEMPLATE,
    PROJECT_ROOT,
    execution_role_name,
    stack_name,
)


class TestSharedModules(unittest.TestCase):

    def test_names_are_stable_across_environments(self):
        self.assertEqual(stack_name("dev"), "CloudOps-dev")
        self.assertEqual(stack_name("prod"), "CloudOps-prod")
        self.assertEqual(
            execution_role_name("dev"), "CloudOps-CfnExecution-dev"
        )

    def test_invalid_environment_fails_closed(self):
        for name in ("staging", "", "DEV"):
            with self.subTest(environment=name):
                with self.assertRaises(ValueError):
                    stack_name(name)
                with self.assertRaises(ValueError):
                    execution_role_name(name)

    def test_cloudformation_parser_preserves_intrinsics_and_bytes(self):
        path = PROJECT_ROOT / APPLICATION_TEMPLATE
        template, raw = read_cloudformation_template(path)
        self.assertEqual(raw, path.read_bytes())
        self.assertEqual(
            template["Resources"]["TasksTable"]["Properties"]["TableName"],
            {"Sub": "CloudOpsTasks-${Environment}"},
        )

    def test_cloudformation_parser_rejects_non_object(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.yaml"
            path.write_text("- not\n- a\n- mapping\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "must be an object"):
                read_cloudformation_template(path)


if __name__ == "__main__":
    unittest.main()
