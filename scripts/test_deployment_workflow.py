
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

    def test_preview_precedes_artifact_upload(self):
        with WORKFLOW.open(encoding="utf-8") as file:
            workflow = yaml.load(
                file,
                Loader=yaml.BaseLoader,
            )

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


if __name__ == "__main__":
    unittest.main()
