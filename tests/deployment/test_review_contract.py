"""Security regression tests for the synthetic, offline review contract."""

import copy
import hashlib
import json
import unittest

from deployment.review_contract import (
    load_review_contract,
    validate_review_contract,
)
from shared.config import APPLICATION_TEMPLATE, PROJECT_ROOT


FIXTURE = PROJECT_ROOT / "tests" / "fixtures" / "change-set-review-dev.json"


class TestReviewContract(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.fixture = load_review_contract(FIXTURE)
        cls.expected_template_sha = hashlib.sha256(
            (PROJECT_ROOT / APPLICATION_TEMPLATE).read_bytes()
        ).hexdigest()

    def check(self, contract, **overrides):
        expected = {
            "expected_account_id": self.fixture["account_id"],
            "expected_change_set_arn": self.fixture["change_set_arn"],
            "expected_commit_sha": self.fixture["commit_sha"],
            "expected_template_sha256": self.expected_template_sha,
        }
        expected.update(overrides)
        return validate_review_contract(contract, **expected)

    def test_synthetic_fixture_consistency(self):
        self.assertEqual(self.check(self.fixture), [])
        self.assertEqual(
            self.fixture["template_sha256"],
            self.expected_template_sha,
        )

    def test_incomplete_or_extra_fields_are_rejected(self):
        for changed in (
            {key: value for key, value in self.fixture.items() if key != "source"},
            {**self.fixture, "approved": True},
        ):
            with self.subTest(fields=set(changed)):
                self.assertTrue(self.check(changed))

    def test_non_object_is_rejected(self):
        for value in ([], "{}", None, 123):
            with self.subTest(value=value):
                self.assertTrue(self.check(value))

    def test_simulation_and_approval_invariants_are_strict(self):
        alterations = {
            "schema_version": [True, 2, "1"],
            "mode": ["live", False],
            "source": ["aws", "synthetic"],
            "approval_status": ["approved", True],
            "change_set_status": ["CREATE_COMPLETE", "EXECUTE_COMPLETE"],
            "aws_api_calls_performed": [True, "false"],
            "environment": ["prod", None],
            "region": ["us-east-1", "EU-NORTH-1"],
            "stack_name": ["CloudOps-prod", "CloudOps-dev-other"],
        }
        for key, values in alterations.items():
            for value in values:
                with self.subTest(key=key, value=value):
                    changed = copy.deepcopy(self.fixture)
                    changed[key] = value
                    self.assertTrue(self.check(changed))

    def test_identity_and_fingerprint_tampering_is_rejected(self):
        alterations = {
            "account_id": ["123456789013", "x" * 12],
            "commit_sha": ["f" * 40, "a" * 39, "g" * 40],
            "template_sha256": ["f" * 64, "x" * 64, ""],
            "change_set_arn": [
                self.fixture["change_set_arn"].replace(
                    "eu-north-1", "us-east-1"
                ),
                self.fixture["change_set_arn"].replace(
                    "cloudops-dev-example", "cloudops-prod-example"
                ),
                self.fixture["change_set_arn"].replace(
                    "123456789012", "123456789013"
                ),
                "cloudops-dev-example",
            ],
        }
        for key, values in alterations.items():
            for value in values:
                with self.subTest(key=key, value=value):
                    changed = copy.deepcopy(self.fixture)
                    changed[key] = value
                    self.assertTrue(self.check(changed))

    def test_expectations_must_be_independent_and_well_formed(self):
        altered = {
            "expected_account_id": ["123456789013", "bad"],
            "expected_commit_sha": ["f" * 40, "bad"],
            "expected_template_sha256": ["f" * 64, "bad"],
            "expected_change_set_arn": [
                self.fixture["change_set_arn"].replace(
                    "cloudops-dev-example", "cloudops-dev-other"
                ),
                "bad",
            ],
        }
        for key, values in altered.items():
            for value in values:
                with self.subTest(key=key, value=value):
                    self.assertTrue(self.check(self.fixture, **{key: value}))

    def test_json_duplicate_keys_are_rejected(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as directory:
            path = Path(directory) / "duplicate.json"
            path.write_text('{"source":"synthetic-fixture","source":"aws"}')
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                load_review_contract(path)

    def test_json_nonfinite_constants_are_rejected(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as directory:
            path = Path(directory) / "nan.json"
            path.write_text('{"x": NaN}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Non-standard"):
                load_review_contract(path)

    def test_oversized_contract_is_rejected(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as directory:
            path = Path(directory) / "large.json"
            path.write_text("x" * 20000, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "exceeds"):
                load_review_contract(path)


if __name__ == "__main__":
    unittest.main()
