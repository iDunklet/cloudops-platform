"""Regression checks for pinned, safe GitHub Actions artifact delivery."""

import unittest

from tests.helpers import PROJECT_ROOT, load_workflow_yaml


WORKFLOW = (
    PROJECT_ROOT
    / ".github"
    / "workflows"
    / "deploy-infrastructure.yaml"
)
VERIFIED_UPLOAD_SHA = "cf430e030ddbb5b0abf93d22962f4752f3646cd9"


class TestArtifactDelivery(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        workflow = load_workflow_yaml(WORKFLOW)
        cls.steps = workflow["jobs"]["deploy"]["steps"]

    def upload(self):
        return next(
            step for step in self.steps
            if step.get("id") == "artifact_upload"
        )

    def test_artifact_upload_is_sha_pinned_to_verified_v7(self):
        upload = self.upload()
        self.assertEqual(
            upload["uses"],
            f"actions/upload-artifact@{VERIFIED_UPLOAD_SHA}",
        )
        self.assertEqual(upload["with"]["archive"], "true")

    def test_archive_preserves_existing_dev_and_prod_bundle_contract(self):
        upload = self.upload()
        self.assertEqual(
            set(upload["with"]["path"].split()),
            {"deployment-plan.json", "deployment-preview.json"},
        )
        self.assertEqual(
            upload["with"]["name"],
            "cloudops-deployment-plan-${{ inputs.environment }}",
        )
        self.assertEqual(upload["with"]["if-no-files-found"], "error")
        self.assertEqual(upload["with"]["retention-days"], "7")

    def test_upload_rejects_overwrite_and_hidden_files(self):
        inputs = self.upload()["with"]
        self.assertEqual(inputs["overwrite"], "false")
        self.assertEqual(inputs["include-hidden-files"], "false")

    def test_artifact_summary_links_action_output_and_sha256(self):
        upload = self.upload()
        summary = next(
            step for step in self.steps
            if step["name"] == "Generate deployment summary"
        )
        self.assertLess(self.steps.index(upload), self.steps.index(summary))
        env = summary["env"]
        self.assertEqual(
            env["ARTIFACT_URL"],
            "${{ steps.artifact_upload.outputs.artifact-url }}",
        )
        self.assertEqual(
            env["ARTIFACT_DIGEST"],
            "${{ steps.artifact_upload.outputs.artifact-digest }}",
        )
        self.assertEqual(
            env["ARTIFACT_RESULT"],
            "${{ steps.artifact_upload.outcome }}",
        )
        self.assertIn("if [[ -n \"$ARTIFACT_URL\" ]]; then", summary["run"])
        self.assertIn("Artifact archive SHA-256:", summary["run"])
        self.assertIn("No artifact uploaded.", summary["run"])


if __name__ == "__main__":
    unittest.main()
