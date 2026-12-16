"""Constrain the single authorized GitHub-only diagnostic workflow."""

import unittest
from tests.helpers import PROJECT_ROOT, load_workflow_yaml


class TestApprovalGateExperiment(unittest.TestCase):

    def test_exact_manual_read_only_workflow_boundary(self):
        workflow = load_workflow_yaml(
            PROJECT_ROOT / ".github/workflows/approval-gate-experiment.yaml"
        )
        checkout = {
            "name": "Checkout exact revision",
            "uses": "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1",
            "with": {
                "ref": "${{ github.sha }}", "persist-credentials": "false",
            },
        }
        job_defaults = {
            "runs-on": "ubuntu-latest", "timeout-minutes": "5",
            "permissions": {"contents": "read", "actions": "read"},
        }
        read_env = {"GH_TOKEN": "${{ github.token }}", "PYTHONPATH": "scripts"}
        # Exact shape: no extra trigger, secrets, write scope, OIDC, or job/step.
        self.assertEqual(workflow, {
            "name": "Approval gate experiment (no AWS)",
            "on": {"workflow_dispatch": ""},
            "permissions": {"contents": "read"},
            "concurrency": {
                "group": "approval-gate-experiment", "cancel-in-progress": "false",
            },
            "jobs": {
                "prepare": {
                    **job_defaults,
                    "outputs": {"digest": "${{ steps.manifest.outputs.digest }}"},
                    "steps": [checkout, {
                        "name": "Publish synthetic review request",
                        "id": "manifest",
                        "env": read_env,
                        "run": "python3 -m deployment.github_gate_experiment prepare",
                    }],
                },
                "verify": {
                    **job_defaults,
                    "needs": "prepare",
                    "if": "${{ github.ref == 'refs/heads/main' && github.run_attempt == 1 }}",
                    "environment": "dev-change-set-approval",
                    "steps": [checkout, {
                        "name": "Verify actual GitHub review of synthetic request",
                        "env": {
                            **read_env,
                            "EXPECTED_DIGEST": "${{ needs.prepare.outputs.digest }}",
                        },
                        "run": "python3 -m deployment.github_gate_experiment verify",
                    }],
                },
            },
        })
