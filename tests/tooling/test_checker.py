"""Verify the local checker fails safely when Windows blocks a tool."""

import io
import subprocess
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from scripts import check


class TestValidationRunner(unittest.TestCase):

    @patch("scripts.check.shutil.which", return_value="cfn-lint")
    def test_blocked_linter_is_reported_without_hiding_failure(self, _which):
        outcomes = [
            OSError("WinError 4551: blocked by application control"),
            subprocess.CompletedProcess([], 0),
            subprocess.CompletedProcess([], 0),
        ]
        output = io.StringIO()
        with patch("scripts.check.subprocess.run", side_effect=outcomes) as run:
            with redirect_stdout(output):
                status = check.main()

        self.assertEqual(status, 1)
        self.assertEqual(run.call_count, 3)
        self.assertIn("Could not start CloudFormation lint", output.getvalue())
        self.assertIn("FAIL: CloudFormation lint", output.getvalue())

    @patch("scripts.check.shutil.which", return_value="cfn-lint")
    def test_successful_checks_still_return_zero(self, _which):
        outcome = subprocess.CompletedProcess([], 0)
        output = io.StringIO()
        with patch("scripts.check.subprocess.run", return_value=outcome) as run:
            with redirect_stdout(output):
                status = check.main()

        self.assertEqual(status, 0)
        self.assertEqual(run.call_count, 3)
        self.assertIn("PASS: All validation checks succeeded", output.getvalue())


if __name__ == "__main__":
    unittest.main()
