
"""Regression tests for GitHub Actions OIDC trust policies."""

import copy
import unittest

from iam_checks.config import OIDC_PROVIDER
from iam_checks.oidc import load_policy, validate_oidc_trust


class TestGitHubOIDCTrust(unittest.TestCase):

    def check_mutation(self, environment, mutate):
        """Confirm that a modified trust policy is rejected."""
        policy = copy.deepcopy(load_policy(environment))
        mutate(policy)

        errors = validate_oidc_trust(policy, environment)
        self.assertTrue(errors, "Expected OIDC validation to fail")

    def test_valid_dev_policy(self):
        self.assertEqual(
            validate_oidc_trust(load_policy("dev"), "dev"),
            [],
        )

    def test_valid_prod_policy(self):
        self.assertEqual(
            validate_oidc_trust(load_policy("prod"), "prod"),
            [],
        )

    def test_rejects_cross_environment(self):
        errors = validate_oidc_trust(
            load_policy("dev"), "prod"
        )
        self.assertTrue(errors)

    def test_rejects_wildcard_subject(self):
        def mutate(policy):
            policy["Statement"][0]["Condition"]["StringEquals"][
                f"{OIDC_PROVIDER}:sub"
            ] = "repo:iDunklet/cloudops-platform:*"

        self.check_mutation("dev", mutate)

    def test_rejects_wrong_audience(self):
        def mutate(policy):
            policy["Statement"][0]["Condition"]["StringEquals"][
                f"{OIDC_PROVIDER}:aud"
            ] = "unexpected-audience"

        self.check_mutation("dev", mutate)

    def test_rejects_broad_sts_action(self):
        def mutate(policy):
            policy["Statement"][0]["Action"] = "sts:*"

        self.check_mutation("dev", mutate)

    def test_rejects_unexpected_provider(self):
        def mutate(policy):
            policy["Statement"][0]["Principal"]["Federated"] = "*"

        self.check_mutation("dev", mutate)

    def test_rejects_extra_statement(self):
        def mutate(policy):
            policy["Statement"].append({
                "Effect": "Allow",
                "Principal": "*",
                "Action": "sts:*",
            })

        self.check_mutation("dev", mutate)


if __name__ == "__main__":
    unittest.main()
