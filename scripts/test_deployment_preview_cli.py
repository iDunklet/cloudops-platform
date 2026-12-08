
"""CLI integration tests for the offline deployment preview."""

import hashlib
import json
import os
import subprocess
import sys
import unittest

from deployment.validate import TEMPLATE_PATH
from iam_checks.config import PROJECT_ROOT


class TestDeploymentPreviewCLI(unittest.TestCase):
    """Test the preview CLI in a separate Python process."""

    def run_preview(self, environment):
        env = os.environ.copy()
        env["PYTHONPATH"] = str(PROJECT_ROOT / "scripts")

        return subprocess.run(
            [
                sys.executable,
                "-m",
                "deployment.preview",
                "--environment",
                environment,
            ],
            cwd=PROJECT_ROOT,
            env=env,
            capture_output=True,
            text=True,
            check=False,
            timeout=15,
        )

    def test_dev_cli_generates_valid_preview(self):
        result = self.run_preview("dev")

        self.assertEqual(result.returncode, 0, result.stderr)

        preview = json.loads(result.stdout)

        expected_hash = hashlib.sha256(
            (PROJECT_ROOT / TEMPLATE_PATH).read_bytes()
        ).hexdigest()

        self.assertEqual(preview["environment"], "dev")
        self.assertEqual(preview["mode"], "offline-preview")
        self.assertEqual(preview["template_sha256"], expected_hash)
        self.assertEqual(preview["change_set_status"], "not_created")
        self.assertFalse(preview["aws_api_calls_performed"])
        self.assertTrue(preview["requires_manual_approval"])

    def test_prod_cli_is_rejected(self):
        result = self.run_preview("prod")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("invalid choice", result.stderr)


if __name__ == "__main__":
    unittest.main()
