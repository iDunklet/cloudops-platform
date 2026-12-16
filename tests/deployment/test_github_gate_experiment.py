"""Mocked GitHub API tests; no actual network or environment changes."""

import json
import unittest
from unittest.mock import Mock, patch
from dataclasses import replace
from urllib.error import URLError

from deployment.github_gate_experiment import (
    APPROVAL_ENVIRONMENT, REPOSITORY, WORKFLOW, WORKFLOW_REF,
    ExperimentError, ReadAPI, RunContext, acknowledgement,
    prepare, synthetic_digest, verify,
)


class TestGitHubGateExperiment(unittest.TestCase):

    def setUp(self):
        self.context = RunContext(101, 202, 303, "a" * 40)
        self.environment = {
            "GITHUB_REPOSITORY": REPOSITORY,
            "GITHUB_REPOSITORY_ID": "101",
            "GITHUB_REPOSITORY_OWNER_ID": "202",
            "GITHUB_RUN_ID": "303",
            "GITHUB_RUN_ATTEMPT": "1",
            "GITHUB_EVENT_NAME": "workflow_dispatch",
            "GITHUB_REF": "refs/heads/main",
            "GITHUB_WORKFLOW_REF": WORKFLOW_REF,
            "GITHUB_WORKFLOW_SHA": "a" * 40,
            "GITHUB_SHA": "a" * 40,
        }
        self.api = Mock()
        repo = {"id": 101, "full_name": REPOSITORY}
        self.api.run.return_value = {
            "id": 303, "run_attempt": 1, "head_sha": "a" * 40,
            "head_branch": "main", "event": "workflow_dispatch",
            "path": WORKFLOW, "repository": repo, "head_repository": repo,
        }
        self.api.environment.return_value = {
            "id": 404, "name": APPROVAL_ENVIRONMENT,
            "deployment_branch_policy": {
                "protected_branches": False, "custom_branch_policies": True,
            },
            "protection_rules": [{
                "type": "required_reviewers",
                "prevent_self_review": False,
                "reviewers": [{"type": "User", "reviewer": {"id": 202}}],
            }],
        }
        self.api.branches.return_value = {
            "total_count": 1, "branch_policies": [{"name": "main", "type": "branch"}],
        }
        self.api.history.return_value = []
        self.digest = synthetic_digest(self.context, 404)
        self.record = {
            "state": "approved", "comment": acknowledgement(self.digest),
            "environments": [{"id": 404, "name": APPROVAL_ENVIRONMENT}],
            "user": {"id": 202, "type": "User"},
        }

    def test_expected_context(self):
        self.assertEqual(RunContext.from_environment(self.environment), self.context)

    def test_rejects_rerun_wrong_branch_workflow_or_event(self):
        for key, value in (
            ("GITHUB_RUN_ATTEMPT", "2"), ("GITHUB_REF", "refs/tags/main"),
            ("GITHUB_WORKFLOW_REF", WORKFLOW_REF + "-other"),
            ("GITHUB_EVENT_NAME", "pull_request"), ("GITHUB_WORKFLOW_SHA", "b"*40),
            ("GITHUB_RUN_ID", "0"), ("GITHUB_REPOSITORY", "example/fork"),
        ):
            with self.subTest(key=key):
                with self.assertRaises(ExperimentError):
                    RunContext.from_environment({**self.environment, key: value})

    def test_prepare_and_verify_valid_history(self):
        self.assertEqual(prepare(self.api, self.context), self.digest)
        self.api.history.return_value = [self.record]
        self.assertIsNone(verify(self.api, self.context, self.digest))

    def test_prepare_requires_empty_review_history(self):
        for history in ([self.record], None, {}):
            with self.subTest(history=history):
                self.api.history.return_value = history
                with self.assertRaises(ExperimentError):
                    prepare(self.api, self.context)

    def test_digest_changes_with_new_run_or_changed_environment(self):
        self.assertNotEqual(self.digest, synthetic_digest(replace(self.context, run_id=304), 404))
        self.assertNotEqual(self.digest, synthetic_digest(self.context, 405))

    def test_rejects_wrong_expected_digest(self):
        self.api.history.return_value = [self.record]
        with self.assertRaises(ExperimentError):
            verify(self.api, self.context, "b" * 64)

    def test_rejects_missing_or_ambiguous_history(self):
        for history in ([], [self.record, self.record], None):
            with self.subTest(history=history):
                self.api.history.return_value = history
                with self.assertRaises(ExperimentError):
                    verify(self.api, self.context, self.digest)

    def test_rejects_wrong_review_digest_state_actor_or_environment(self):
        for key, value in (
            ("comment", "wrong"), ("state", "rejected"),
            ("user", {"id": 203, "type": "User"}),
            ("user", {"id": 202, "type": "Bot"}),
            ("environments", [{"id": 405, "name": APPROVAL_ENVIRONMENT}]),
        ):
            with self.subTest(key=key):
                self.api.history.return_value = [{**self.record, key: value}]
                with self.assertRaises(ExperimentError):
                    verify(self.api, self.context, self.digest)

    def test_rejects_wrong_run_metadata(self):
        original = self.api.run.return_value
        for key, value in (
            ("id", 304), ("run_attempt", 2), ("path", "other.yml"),
            ("head_sha", "b" * 40), ("head_repository", {"id": 999}),
        ):
            with self.subTest(key=key):
                self.api.run.return_value = {**original, key: value}
                with self.assertRaises(ExperimentError):
                    prepare(self.api, self.context)

    def test_rejects_missing_owner_reviewer_or_branch_policy(self):
        rules = self.api.environment.return_value["protection_rules"]
        self.api.environment.return_value["protection_rules"] = []
        with self.assertRaises(ExperimentError):
            prepare(self.api, self.context)
        self.api.environment.return_value["protection_rules"] = rules
        self.api.branches.return_value["total_count"] = 2
        with self.assertRaises(ExperimentError):
            prepare(self.api, self.context)

    def test_rejects_self_review_prevention_for_solo_experiment(self):
        self.api.environment.return_value["protection_rules"][0]["prevent_self_review"] = True
        with self.assertRaises(ExperimentError):
            prepare(self.api, self.context)

    @patch("deployment.github_gate_experiment.build_opener")
    def test_api_uses_only_exact_get_endpoints(self, opener):
        response = opener.return_value.open.return_value.__enter__.return_value
        response.read.return_value = json.dumps([]).encode()
        api = ReadAPI("synthetic-token", self.context)
        api.run()
        api.history()
        api.environment()
        api.branches()
        requests = [c.args[0] for c in opener.return_value.open.call_args_list]
        root = f"https://api.github.com/repos/{REPOSITORY}/"
        self.assertEqual([r.full_url for r in requests], [
            root + "actions/runs/303",
            root + "actions/runs/303/approvals",
            root + f"environments/{APPROVAL_ENVIRONMENT}",
            root + f"environments/{APPROVAL_ENVIRONMENT}/deployment-branch-policies",
        ])
        self.assertEqual([r.get_method() for r in requests], ["GET"] * 4)

    @patch("deployment.github_gate_experiment.build_opener")
    def test_api_failure_is_blocking(self, opener):
        opener.return_value.open.side_effect = URLError("synthetic failure")
        with self.assertRaises(ExperimentError):
            ReadAPI("synthetic-token", self.context).history()
