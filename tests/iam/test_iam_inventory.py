"""Fail-closed inventory and JSON tests for offline IAM validation."""

import io
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from iam_checks.config import IAM_DIRECTORY
from iam_checks.inventory import check_policy_inventory
from validate_iam import main, validate_policy


class TestIAMInventory(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "iam"
        shutil.copytree(IAM_DIRECTORY, self.root)

    def errors(self):
        return check_policy_inventory(self.root, self.root.rglob("*.json"))

    def run_validator(self):
        with patch("validate_iam.IAM_DIRECTORY", self.root):
            with redirect_stdout(io.StringIO()) as output:
                status = main()
        return status, output.getvalue()

    def test_existing_inventory_and_validator_pass(self):
        self.assertEqual(self.errors(), [])
        self.assertEqual(self.run_validator()[0], 0)

    def test_missing_policy_fails_cli(self):
        path = self.root / "github-deployment/github-dev-execute-trust-policy.json"
        path.unlink()
        status, output = self.run_validator()
        self.assertEqual(status, 1)
        self.assertIn("Missing IAM policy fixture", output)

    def test_unreviewed_policy_fails_cli(self):
        path = self.root / "github-deployment/unreviewed.json"
        path.write_text("{}", encoding="utf-8")
        status, output = self.run_validator()
        self.assertEqual(status, 1)
        self.assertIn("Unexpected IAM policy fixture", output)

    def test_renamed_policy_is_missing_and_unexpected(self):
        old = self.root / "github-deployment/github-dev-execute-permissions.json"
        old.rename(old.with_name("renamed.json"))
        errors = self.errors()
        self.assertEqual(len(errors), 2)
        self.assertTrue(any("Missing" in error for error in errors))
        self.assertTrue(any("Unexpected" in error for error in errors))

    def test_same_basename_in_other_directory_is_rejected(self):
        source = self.root / "github-deployment/github-dev-trust-policy.json"
        shutil.copy(source, self.root / source.name)
        self.assertTrue(any("Unexpected" in error for error in self.errors()))


class TestStrictIAMJSON(unittest.TestCase):

    def check_raw(self, content):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "cloudformation-dev-execution-permissions.json"
            path.write_text(content, encoding="utf-8")
            return validate_policy(path)

    def test_duplicate_top_level_key_rejected(self):
        errors = self.check_raw(
            '{"Version":"2012-10-17","Statement":[],"Statement":[]}'
        )
        self.assertTrue(any("Duplicate JSON field: Statement" in e for e in errors))

    def test_duplicate_nested_key_rejected(self):
        errors = self.check_raw(
            '{"Version":"2012-10-17","Statement":[{"Effect":"Deny","Effect":"Allow"}]}'
        )
        self.assertTrue(any("Duplicate JSON field: Effect" in e for e in errors))

    def test_nonstandard_json_rejected(self):
        for value in ("NaN", "Infinity", "-Infinity"):
            with self.subTest(value=value):
                errors = self.check_raw('{"Version":"2012-10-17","Statement":' + value + '}')
                self.assertTrue(any("Non-standard JSON constant" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
