"""CLI integration tests: no AWS calls, no deployment, no approval."""

import json
import tempfile
import unittest
from pathlib import Path

from shared.config import PROJECT_ROOT
from tests.helpers import run_python_module


FIXTURE = PROJECT_ROOT / "tests" / "fixtures" / "change-set-review-dev.json"


class TestReviewContractCLI(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def run_cli(self, path, *, expected_commit=None):
        data = self.fixture
        return run_python_module(
            "deployment.review_contract",
            "--contract", str(path),
            "--expected-account-id", data["account_id"],
            "--expected-change-set-arn", data["change_set_arn"],
            "--expected-commit-sha", expected_commit or data["commit_sha"],
        )

    def test_offline_fixture_passes_with_explicit_non_approval(self):
        result = self.run_cli(FIXTURE)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("OFFLINE ONLY", result.stdout)
        self.assertIn("NOT approved", result.stdout)

    def test_different_commit_fails_closed(self):
        result = self.run_cli(FIXTURE, expected_commit="f" * 40)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Commit SHA does not match", result.stderr)

    def test_mutated_file_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            record = dict(self.fixture)
            record["template_sha256"] = "f" * 64
            path = Path(directory) / "mutated.json"
            path.write_text(json.dumps(record), encoding="utf-8")
            result = self.run_cli(path)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Template SHA-256", result.stderr)

    def test_malformed_json_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "malformed.json"
            path.write_text('{"schema_version": ', encoding="utf-8")
            result = self.run_cli(path)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Cannot load", result.stderr)


if __name__ == "__main__":
    unittest.main()
