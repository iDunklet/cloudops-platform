
"""Integration tests for the deployment validation CLI."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from deployment.plan import build_deployment_plan
from iam_checks.config import PROJECT_ROOT


class TestDeploymentCLI(unittest.TestCase):
    """Test the validator as a separate Python process."""

    def run_validator(self, plan):
        """Write a temporary plan and execute the real CLI."""
        with tempfile.TemporaryDirectory() as directory:
            plan_path = Path(directory) / "deployment-plan.json"
            plan_path.write_text(
                json.dumps(plan),
                encoding="utf-8",
            )

            environment = os.environ.copy()
            environment["PYTHONPATH"] = str(PROJECT_ROOT / "scripts")

            return subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "deployment.validate",
                    "--plan",
                    str(plan_path),
                ],
                cwd=PROJECT_ROOT,
                env=environment,
                capture_output=True,
                text=True,
                check=False,
                timeout=15,
            )

    def test_valid_dev_plan_passes(self):
        result = self.run_validator(build_deployment_plan("dev"))

        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn(
            "Deployment plan validation PASSED",
            result.stdout,
        )

    def test_valid_prod_plan_passes(self):
        result = self.run_validator(build_deployment_plan("prod"))

        self.assertEqual(result.returncode, 0, result.stdout)

    def test_wrong_region_is_rejected(self):
        plan = build_deployment_plan("dev")
        plan["region"] = "us-east-1"

        result = self.run_validator(plan)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Unexpected AWS region", result.stdout)

    def test_wrong_environment_is_rejected(self):
        plan = build_deployment_plan("dev")
        plan["environment"] = "staging"

        result = self.run_validator(plan)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn(
            "Unsupported deployment environment",
            result.stdout,
        )

    def test_real_deployment_mode_is_rejected(self):
        plan = build_deployment_plan("prod")
        plan["mode"] = "deploy"

        result = self.run_validator(plan)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn(
            "Deployment mode must be simulation",
            result.stdout,
        )

    def test_wrong_execution_role_is_rejected(self):
        plan = build_deployment_plan("dev")
        plan["execution_role_name"] = "CloudOps-CfnExecution-prod"

        result = self.run_validator(plan)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn(
            "Execution role does not match environment",
            result.stdout,
        )

    def test_missing_template_is_rejected(self):
        plan = build_deployment_plan("dev")
        plan["template"] = "infrastructure/missing.yaml"

        result = self.run_validator(plan)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn(
            "Unexpected CloudFormation template path",
            result.stdout,
        )


if __name__ == "__main__":
    unittest.main()
