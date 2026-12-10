"""Security regression checks for the inactive change-set blueprint."""

import unittest
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
BLUEPRINT = ROOT / "docs" / "blueprints" / "dev-change-set-workflow.yaml"
ACTIVE_WORKFLOWS = ROOT / ".github" / "workflows"


class TestChangeSetBlueprint(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        with BLUEPRINT.open(encoding="utf-8") as file:
            cls.workflow = yaml.load(file, Loader=yaml.BaseLoader)

    def test_is_not_a_registered_github_workflow(self):
        self.assertTrue(BLUEPRINT.is_file())
        self.assertFalse(BLUEPRINT.is_relative_to(ACTIVE_WORKFLOWS))
        self.assertFalse(
            (ACTIVE_WORKFLOWS / BLUEPRINT.name).exists()
        )

    def test_only_manual_dev_trigger(self):
        triggers = self.workflow["on"]
        self.assertEqual(list(triggers), ["workflow_dispatch"])
        choices = triggers["workflow_dispatch"]["inputs"]["environment"]
        self.assertEqual(choices["options"], ["dev"])
        self.assertEqual(choices["required"], "true")

    def test_jobs_are_always_disabled(self):
        self.assertEqual(
            set(self.workflow["jobs"]),
            {"prepare_change_set", "approve_and_execute"},
        )
        for name, job in self.workflow["jobs"].items():
            with self.subTest(job=name):
                self.assertEqual(job["if"], "${{ false }}")
                self.assertIn("exit 1", job["steps"][-1]["run"])

    def test_review_gate_is_after_preparation(self):
        jobs = self.workflow["jobs"]
        self.assertEqual(
            jobs["approve_and_execute"]["needs"], "prepare_change_set"
        )
        self.assertEqual(jobs["prepare_change_set"]["environment"], "dev")
        self.assertEqual(
            jobs["approve_and_execute"]["environment"],
            "dev-change-set-approval",
        )

    def test_oidc_tokens_are_job_scoped(self):
        self.assertEqual(
            self.workflow["permissions"], {"contents": "read"}
        )
        for name, job in self.workflow["jobs"].items():
            with self.subTest(job=name):
                self.assertEqual(
                    job["permissions"],
                    {"contents": "read", "id-token": "write"},
                )
        self.assertEqual(
            self.workflow["concurrency"]["cancel-in-progress"], "false"
        )

    def test_no_live_aws_credentials_or_deployment_commands(self):
        for name, job in self.workflow["jobs"].items():
            for step in job["steps"]:
                with self.subTest(job=name, step=step["name"]):
                    self.assertNotIn(
                        "configure-aws-credentials",
                        step.get("uses", "").lower(),
                    )
                    commands = step.get("run", "")
                    self.assertNotIn("aws cloudformation", commands)
                    self.assertNotIn("aws sts", commands)


if __name__ == "__main__":
    unittest.main()
