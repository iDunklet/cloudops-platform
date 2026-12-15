"""Regression tests for malformed CloudFormation template sections."""

import copy
import unittest

from deployment.plan import build_deployment_plan
from deployment.preview import build_preview
from deployment.validate import validate_deployment_plan
from shared.cloudformation import read_cloudformation_template
from shared.config import APPLICATION_TEMPLATE, PROJECT_ROOT


SECTION_PATHS = (
    ("Parameters",),
    ("Parameters", "Environment"),
    ("Resources",),
    ("Resources", "TasksTable"),
    ("Resources", "TasksTable", "Properties"),
)


class TestValidationStructure(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.template, cls.template_bytes = read_cloudformation_template(
            PROJECT_ROOT / APPLICATION_TEMPLATE
        )

    def malformed_template(self, path, value):
        template = copy.deepcopy(self.template)
        parent = template
        for key in path[:-1]:
            parent = parent[key]
        parent[path[-1]] = value
        return template

    def test_non_mapping_sections_return_validation_errors(self):
        for path in SECTION_PATHS:
            for value in (None, [], "invalid", 42, False):
                with self.subTest(path=path, value=value):
                    errors = validate_deployment_plan(
                        build_deployment_plan("dev"),
                        self.malformed_template(path, value),
                    )
                    self.assertIn(
                        f"CloudFormation {'.'.join(path)} must be an object",
                        errors,
                    )

    def test_preview_rejects_malformed_sections_with_value_error(self):
        for path in SECTION_PATHS:
            with self.subTest(path=path):
                with self.assertRaisesRegex(
                    ValueError, "must be an object"
                ):
                    build_preview(
                        "dev",
                        self.malformed_template(path, None),
                        self.template_bytes,
                    )

    def test_missing_sections_still_fail_validation(self):
        for section in ("Parameters", "Resources"):
            with self.subTest(section=section):
                template = copy.deepcopy(self.template)
                del template[section]
                self.assertTrue(
                    validate_deployment_plan(
                        build_deployment_plan("dev"), template
                    )
                )


if __name__ == "__main__":
    unittest.main()
