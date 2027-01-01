"""Protect the deployment simulation and the sole identity-only OIDC exception.

This regression suite does not prove future AWS/approval security.
"""

import unittest

from tests.helpers import PROJECT_ROOT, load_workflow_yaml


WORKFLOW_DIR = PROJECT_ROOT / ".github" / "workflows"
IDENTITY = WORKFLOW_DIR / "dev-oidc-identity.yaml"
EXPERIMENT = WORKFLOW_DIR / "approval-gate-experiment.yaml"
BLUEPRINT = PROJECT_ROOT / "docs" / "blueprints" / "dev-change-set-workflow.yaml"


class TestLiveDeploymentBoundary(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.workflows = sorted(WORKFLOW_DIR.glob("*.yaml"))
        cls.workflows += sorted(WORKFLOW_DIR.glob("*.yml"))

    def test_only_identity_job_can_request_oidc_tokens(self):
        self.assertIn(IDENTITY, self.workflows)
        for path in self.workflows:
            workflow = load_workflow_yaml(path)
            with self.subTest(workflow=path.name):
                expected = {} if path == IDENTITY else {"contents": "read"}
                self.assertEqual(workflow.get("permissions"), expected)
                for job_name, job in workflow.get("jobs", {}).items():
                    with self.subTest(job=job_name):
                        permissions = job.get("permissions", {})
                        self.assertIsInstance(permissions, dict)
                        if path == IDENTITY and job_name == "identity":
                            self.assertEqual(permissions, {"id-token": "write"})
                            continue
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
                        (IDENTITY.name, "identity"): "dev-identity",
                        (EXPERIMENT.name, "verify"): "dev-change-set-approval",
                    }
                    self.assertEqual(job.get("environment"), allowed.get((path.name, name)))
                    for index, step in enumerate(job.get("steps", [])):
                        # The full inputs and both shell bodies are pinned in test_dev_oidc_identity.
                        if path == IDENTITY and name == "identity":
                            if index == 1:
                                self.assertRegex(step["uses"], r"^aws-actions/configure-aws-credentials@[a-f0-9]{40}$")
                                self.assertNotIn("run", step)
                                continue
                            if index == 2:
                                self.assertIn("aws sts get-caller-identity", step["run"])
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
