
"""Tests for deployment workflow structure and ordering."""

import unittest
from pathlib import Path

import yaml


WORKFLOW = (
    Path(__file__).resolve().parents[1]
    / ".github"
    / "workflows"
    / "deploy-infrastructure.yaml"
)


class TestDeploymentWorkflow(unittest.TestCase):

    def load_workflow(self):
        """Load the GitHub Actions workflow safely as YAML."""
        with WORKFLOW.open(encoding="utf-8") as file:
            return yaml.load(
                file,
                Loader=yaml.BaseLoader,
            )

    def test_preview_precedes_artifact_upload(self):
        workflow = self.load_workflow()
        steps = workflow["jobs"]["deploy"]["steps"]

        names = [step["name"] for step in steps]

        self.assertLess(
            names.index("Generate offline dev deployment preview"),
            names.index("Upload deployment plan artifact"),
        )

        preview = next(
            step for step in steps
            if step["name"] == "Generate offline dev deployment preview"
        )

        self.assertEqual(preview["id"], "offline_preview")
        self.assertEqual(
            preview["if"],
            "${{ inputs.environment == 'dev' }}",
        )

    def test_manual_trigger_and_read_only_permissions(self):
        workflow = self.load_workflow()

        self.assertIn(
            "workflow_dispatch",
            workflow["on"],
        )

        self.assertEqual(
            workflow["permissions"],
            {"contents": "read"},
        )

        self.assertEqual(
            workflow["jobs"]["deploy"]["environment"],
            "${{ inputs.environment }}",
        )

    def test_artifact_is_gated_on_all_checks(self):
        workflow = self.load_workflow()
        steps = workflow["jobs"]["deploy"]["steps"]

        upload = next(
            step for step in steps
            if step["name"] == "Upload deployment plan artifact"
        )

        condition = upload["if"]

        for step_id in (
            "config",
            "cloudformation",
            "plan_validation",
            "iam",
            "tests",
        ):
            with self.subTest(step=step_id):
                self.assertIn(
                    f"steps.{step_id}.outcome == 'success'",
                    condition,
                )

        self.assertIn(
            "steps.offline_preview.outcome == 'success'",
            condition,
        )

        self.assertIn(
            "inputs.environment != 'dev'",
            condition,
        )

        self.assertEqual(
            set(upload["with"]["path"].split()),
            {
                "deployment-plan.json",
                "deployment-preview.json",
            },
        )

        self.assertEqual(
            upload["with"]["if-no-files-found"],
            "error",
        )

    def test_preview_step_is_dev_only(self):
        workflow = self.load_workflow()
        steps = workflow["jobs"]["deploy"]["steps"]

        # Not every GitHub Actions step defines an id.
        preview = next(
            step for step in steps
            if step.get("id") == "offline_preview"
        )

        self.assertEqual(
            preview["if"],
            "${{ inputs.environment == 'dev' }}",
        )

        self.assertIn(
            "python -m deployment.preview",
            preview["run"],
        )

        self.assertIn(
            "--environment dev",
            preview["run"],
        )

        self.assertIn(
            "> deployment-preview.json",
            preview["run"],
        )

    def test_simulation_has_no_aws_auth_or_deploy_commands(self):
        workflow = self.load_workflow()
        steps = workflow["jobs"]["deploy"]["steps"]

        self.assertNotIn(
            "id-token",
            workflow["permissions"],
        )

        for step in steps:
            with self.subTest(step=step["name"]):
                action = step.get("uses", "")

                self.assertNotIn(
                    "configure-aws-credentials",
                    action.lower(),
                )

                run = step.get("run", "")

                self.assertNotRegex(
                    run,
                    r"(?m)^\s*(?:aws|sam|cdk|terraform)\s+",
                )


if __name__ == "__main__":
    unittest.main()
