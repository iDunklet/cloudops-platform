
"""Regression tests for deployment plan validation."""

import copy
import unittest

import yaml

from deployment.plan import build_deployment_plan
from deployment.validate import (
    CloudFormationLoader,
    TEMPLATE_PATH,
    validate_deployment_plan,
)
from iam_checks.config import PROJECT_ROOT


class TestDeploymentValidation(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        with (PROJECT_ROOT / TEMPLATE_PATH).open(
            encoding="utf-8"
        ) as file:
            cls.template = yaml.load(
                file, Loader=CloudFormationLoader
            )

    def test_valid_dev_plan(self):
        plan = build_deployment_plan("dev")
        self.assertEqual(
            validate_deployment_plan(plan, self.template), []
        )

    def test_valid_prod_plan(self):
        plan = build_deployment_plan("prod")
        self.assertEqual(
            validate_deployment_plan(plan, self.template), []
        )

    def test_rejects_wrong_region(self):
        plan = build_deployment_plan("dev")
        plan["region"] = "us-east-1"

        self.assertIn(
            "Unexpected AWS region",
            validate_deployment_plan(plan, self.template),
        )

    def test_rejects_non_simulation_mode(self):
        plan = build_deployment_plan("dev")
        plan["mode"] = "deploy"

        self.assertIn(
            "Deployment mode must be simulation",
            validate_deployment_plan(plan, self.template),
        )

    def test_rejects_wrong_execution_role(self):
        plan = build_deployment_plan("dev")
        plan["execution_role_name"] = "CloudOps-CfnExecution-prod"

        self.assertIn(
            "Execution role does not match environment",
            validate_deployment_plan(plan, self.template),
        )

    def test_rejects_environment_not_allowed_by_template(self):
        plan = build_deployment_plan("prod")
        template = copy.deepcopy(self.template)

        template["Parameters"]["Environment"]["AllowedValues"] = [
            "dev"
        ]

        self.assertIn(
            "Environment is not allowed by CloudFormation",
            validate_deployment_plan(plan, template),
        )

    def test_rejects_wrong_table_name(self):
        plan = build_deployment_plan("dev")
        template = copy.deepcopy(self.template)

        template["Resources"]["TasksTable"]["Properties"][
            "TableName"
        ] = {"Sub": "WrongName-${Environment}"}

        self.assertIn(
            "DynamoDB table naming is inconsistent",
            validate_deployment_plan(plan, template),
        )


if __name__ == "__main__":
    unittest.main()
