"""Tests for deployment plan generation."""

import unittest

from deployment.plan import build_deployment_plan


class TestDeploymentPlan(unittest.TestCase):

    def test_dev_plan(self):
        plan = build_deployment_plan("dev")

        self.assertEqual(plan["environment"], "dev")
        self.assertEqual(plan["stack_name"], "CloudOps-dev")
        self.assertEqual(plan["mode"], "simulation")

    def test_prod_plan(self):
        plan = build_deployment_plan("prod")

        self.assertEqual(plan["environment"], "prod")
        self.assertEqual(plan["stack_name"], "CloudOps-prod")
        self.assertEqual(plan["mode"], "simulation")

    def test_invalid_environment(self):
        with self.assertRaises(ValueError):
            build_deployment_plan("staging")

    def test_template_parameter_matches_environment(self):
        for environment in ("dev", "prod"):
            with self.subTest(environment=environment):
                plan = build_deployment_plan(environment)

                self.assertEqual(
                    plan["parameters"]["Environment"],
                    environment,
                )


if __name__ == "__main__":
    unittest.main()