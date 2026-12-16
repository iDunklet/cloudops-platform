"""Synthetic approval comparison; no GitHub or AWS access."""

from dataclasses import replace
import unittest

from deployment.approval_evidence import ExpectedReview, compare_synthetic_review


class TestSyntheticApprovalEvidence(unittest.TestCase):

    def setUp(self):
        # Deliberately invented identifiers and digests, not live API data.
        self.expected = ExpectedReview(
            repository_id=101,
            run_id=202,
            commit_sha="a" * 40,
            environment_id=303,
            reviewer_id=404,
            manifest_sha256="b" * 64,
        )
        self.evidence = {
            "source": "synthetic-fixture",
            "run": {
                "id": 202,
                "run_attempt": 1,
                "head_sha": "a" * 40,
                "head_branch": "main",
                "event": "workflow_dispatch",
                "repository": {
                    "id": 101, "full_name": "iDunklet/cloudops-platform",
                },
                "head_repository": {
                    "id": 101, "full_name": "iDunklet/cloudops-platform",
                },
            },
            "history": [{
                "state": "approved",
                "comment": "reviewed-manifest-sha256: " + "b" * 64,
                "environments": [{"id": 303, "name": "dev-change-set-approval"}],
                "user": {"id": 404, "type": "User", "login": "synthetic-user"},
            }],
        }

    def compare(self):
        return compare_synthetic_review(self.evidence, expected=self.expected)

    def test_exact_synthetic_match(self):
        self.assertEqual(self.compare(), [])

    def test_api_metadata_does_not_change_selected_field_comparison(self):
        self.evidence["history"][0]["user"]["login"] = "renamed-synthetic-user"
        self.evidence["run"]["repository"]["node_id"] = "synthetic-node"
        self.assertEqual(self.compare(), [])

    def test_rejects_non_synthetic_envelope(self):
        self.evidence["source"] = "live-api"
        self.assertTrue(self.compare())

    def test_rejects_missing_or_extra_envelope_fields(self):
        self.evidence["unexpected"] = True
        self.assertTrue(self.compare())
        self.evidence.pop("unexpected")
        self.evidence.pop("history")
        self.assertTrue(self.compare())

    def test_rejects_invalid_expected_identifiers(self):
        for field in ("repository_id", "run_id", "environment_id", "reviewer_id"):
            for value in (True, 0, -1, "101", None, 1.0):
                with self.subTest(field=field, value=value):
                    self.assertTrue(compare_synthetic_review(
                        self.evidence, expected=replace(self.expected, **{field: value})
                    ))

    def test_rejects_invalid_expected_digests(self):
        for field in ("commit_sha", "manifest_sha256"):
            for value in ("", "G" * 64, None, True):
                with self.subTest(field=field, value=value):
                    self.assertTrue(compare_synthetic_review(
                        self.evidence, expected=replace(self.expected, **{field: value})
                    ))

    def test_rejects_missing_expectations(self):
        self.assertTrue(compare_synthetic_review(self.evidence, expected=None))

    def test_rejects_wrong_run_metadata(self):
        for field, value in (
            ("id", 203), ("run_attempt", 2), ("run_attempt", True),
            ("run_attempt", 1.0), ("head_sha", "c" * 40),
            ("head_branch", "feature/test"), ("event", "pull_request"),
        ):
            with self.subTest(field=field, value=value):
                original = self.evidence["run"][field]
                self.evidence["run"][field] = value
                self.assertTrue(self.compare())
                self.evidence["run"][field] = original

    def test_rejects_unexpected_repository_or_fork(self):
        for key in ("repository", "head_repository"):
            with self.subTest(key=key):
                original = self.evidence["run"][key]
                self.evidence["run"][key] = {
                    "id": 999, "full_name": original["full_name"]
                }
                self.assertTrue(self.compare())
                self.evidence["run"][key] = {
                    "id": original["id"], "full_name": "example/fork"
                }
                self.assertTrue(self.compare())
                self.evidence["run"][key] = original

    def test_rejects_malformed_or_ambiguous_history(self):
        review = self.evidence["history"][0]
        for history in (None, {}, [], [None], [review, review]):
            with self.subTest(history_type=type(history).__name__):
                self.evidence["history"] = history
                self.assertTrue(self.compare())

    def test_rejects_rejected_pending_or_missing_state(self):
        for state in ("rejected", "pending", "Approved", None):
            with self.subTest(state=state):
                self.evidence["history"][0]["state"] = state
                self.assertTrue(self.compare())

    def test_rejects_missing_or_modified_acknowledgement(self):
        for comment in (
            "", None, "approved", "reviewed-manifest-sha256: " + "c" * 64,
            "reviewed-manifest-sha256: " + "B" * 64,
            "reviewed-manifest-sha256: " + "b" * 64 + "\n",
        ):
            with self.subTest(comment=comment):
                self.evidence["history"][0]["comment"] = comment
                self.assertTrue(self.compare())

    def test_rejects_wrong_or_ambiguous_environment(self):
        correct = {"id": 303, "name": "dev-change-set-approval"}
        for environments in (
            None, [], {}, [None], [correct, correct],
            [{"id": 303, "name": "prod"}],
            [{"id": 304, "name": "dev-change-set-approval"}],
            [{"id": 303.0, "name": "dev-change-set-approval"}],
        ):
            with self.subTest(environments=environments):
                self.evidence["history"][0]["environments"] = environments
                self.assertTrue(self.compare())

    def test_rejects_unexpected_reviewer_or_bot(self):
        for user in (
            None, {}, {"id": 405, "type": "User"},
            {"id": 404, "type": "Bot"}, {"id": "404", "type": "User"},
            {"id": 404.0, "type": "User"},
        ):
            with self.subTest(user=user):
                self.evidence["history"][0]["user"] = user
                self.assertTrue(self.compare())

    def test_rejects_history_replayed_into_different_expected_run(self):
        self.expected = replace(self.expected, run_id=203)
        self.assertTrue(self.compare())

    def test_rejects_history_for_different_expected_digest(self):
        self.expected = replace(self.expected, manifest_sha256="c" * 64)
        self.assertTrue(self.compare())


if __name__ == "__main__":
    unittest.main()
