
import copy
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
IAM_DIR = ROOT / "infrastructure" / "iam"

ACCOUNT_ID = "123456789012"
REPOSITORY = "iDunklet/cloudops-platform"
PROVIDER = "token.actions.githubusercontent.com"


def load_policy(environment):
    path = IAM_DIR / f"github-{environment}-trust-policy.json"

    with path.open(encoding="utf-8") as file:
        return json.load(file)


def validate_oidc_trust(policy, environment):
    errors = []

    expected_principal = (
        f"arn:aws:iam::{ACCOUNT_ID}:oidc-provider/{PROVIDER}"
    )
    expected_subject = (
        f"repo:{REPOSITORY}:environment:{environment}"
    )

    statements = policy.get("Statement")

    if not isinstance(statements, list) or len(statements) != 1:
        return ["Expected exactly one trust statement"]

    statement = statements[0]

    if statement.get("Effect") != "Allow":
        errors.append("Unexpected statement effect")

    if statement.get("Principal") != {
        "Federated": expected_principal
    }:
        errors.append("Unexpected OIDC provider")

    if statement.get("Action") != "sts:AssumeRoleWithWebIdentity":
        errors.append("Unexpected STS action")

    expected_condition = {
        "StringEquals": {
            f"{PROVIDER}:aud": "sts.amazonaws.com",
            f"{PROVIDER}:sub": expected_subject
        }
    }

    if statement.get("Condition") != expected_condition:
        errors.append("OIDC audience or subject is not restricted correctly")

    return errors


class TestOIDCTrustPolicies(unittest.TestCase):

    def test_dev_policy(self):
        self.assertEqual(
            validate_oidc_trust(load_policy("dev"), "dev"),
            []
        )

    def test_prod_policy(self):
        self.assertEqual(
            validate_oidc_trust(load_policy("prod"), "prod"),
            []
        )

    def test_rejects_cross_environment(self):
        policy = load_policy("dev")
        self.assertTrue(validate_oidc_trust(policy, "prod"))

    def test_rejects_wildcard_subject(self):
        policy = copy.deepcopy(load_policy("dev"))
        policy["Statement"][0]["Condition"]["StringEquals"][
            f"{PROVIDER}:sub"
        ] = "repo:iDunklet/cloudops-platform:*"

        self.assertTrue(validate_oidc_trust(policy, "dev"))

    def test_rejects_wrong_audience(self):
        policy = copy.deepcopy(load_policy("dev"))
        policy["Statement"][0]["Condition"]["StringEquals"][
            f"{PROVIDER}:aud"
        ] = "unexpected-audience"

        self.assertTrue(validate_oidc_trust(policy, "dev"))

    def test_rejects_broad_sts_action(self):
        policy = copy.deepcopy(load_policy("dev"))
        policy["Statement"][0]["Action"] = "sts:*"

        self.assertTrue(validate_oidc_trust(policy, "dev"))

    def test_rejects_unexpected_provider(self):
        policy = copy.deepcopy(load_policy("dev"))
        policy["Statement"][0]["Principal"]["Federated"] = "*"

        self.assertTrue(validate_oidc_trust(policy, "dev"))

    def test_rejects_extra_statement(self):
        policy = copy.deepcopy(load_policy("dev"))
        policy["Statement"].append(
            {"Effect": "Allow", "Principal": "*", "Action": "sts:*"}
        )

        self.assertTrue(validate_oidc_trust(policy, "dev"))


if __name__ == "__main__":
    unittest.main()
