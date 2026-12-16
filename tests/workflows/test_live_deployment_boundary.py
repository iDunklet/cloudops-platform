"""Protect the current simulation-only GitHub Actions boundary.

This regression suite does not prove future AWS/approval security.
"""

import unittest

from tests.helpers import PROJECT_ROOT, load_workflow_yaml


WORKFLOW_DIR = PROJECT_ROOT / ".github" / "workflows"
EXPERIMENT = WORKFLOW_DIR / "approval-gate-experiment.yaml"
BLUEPRINT = PROJECT_ROOT / "docs" / "blueprints" / "dev-change-set-workflow.yaml"


class TestLiveDeploymentBoundary(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.workflows = sorted(WORKFLOW_DIR.glob("*.yaml"))
        cls.workflows += sorted(WORKFLOW_DIR.glob("*.yml"))

    def test_registered_workflows_cannot_request_oidc_tokens(self):
        self.assertTrue(self.workflows)
        for path in self.workflows:
            workflow = load_workflow_yaml(path)
            with self.subTest(workflow=path.name):
                self.assertEqual(workflow.get("permissions"), {"contents": "read"})
                for job_name, job in workflow.get("jobs", {}).items():
                    with self.subTest(job=job_name):
                        permissions = job.get("permissions", {})
                        self.assertIsInstance(permissions, dict)
                        self.assertNotIn("id-token", permissions)
                        self.assertTrue(all(v == "read" for v in permissions.values()))
                        if path != EXPERIMENT:
                            self.assertNotIn("actions", permissions)

    def test_no_active_aws_deployment_steps_or_unexpected_environment(self):
        for path in self.workflows:
            workflow = load_workflow_yaml(path)
            for name, job in workflow.get("jobs", {}).items():
                with self.subTest(workflow=path.name, job=name):
                    allowed = {
                        ("deploy-infrastructure.yaml", "deploy"): "${{ inputs.environment }}",
                        (EXPERIMENT.name, "verify"): "dev-change-set-approval",
                    }
                    self.assertEqual(job.get("environment"), allowed.get((path.name, name)))
                    for step in job.get("steps", []):
                        action = step.get("uses", "").lower()
                        self.assertNotIn("configure-aws-credentials", action)
                        self.assertFalse(action.startswith("aws-actions/"))
                        self.assertNotRegex(
                            step.get("run", ""),
                            r"(?m)^\s*(?:aws|sam|cdk|terraform)\s+",
                        )

    def test_change_set_blueprint_remains_unregistered_and_disabled(self):
        self.assertTrue(BLUEPRINT.is_file())
        self.assertFalse((WORKFLOW_DIR / BLUEPRINT.name).exists())
        jobs = load_workflow_yaml(BLUEPRINT)["jobs"]
        self.assertEqual(
            jobs["approve_and_execute"]["needs"], "prepare_change_set"
        )
        self.assertEqual(
            jobs["approve_and_execute"]["environment"],
            "dev-change-set-approval",
        )
        for name, job in jobs.items():
            with self.subTest(job=name):
                self.assertEqual(job["if"], "${{ false }}")
                self.assertIn("exit 1", job["steps"][-1]["run"])


if __name__ == "__main__":
    unittest.main()
