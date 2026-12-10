
"""Tests for GitHub Actions security configuration."""

import re
import unittest


from tests.helpers import PROJECT_ROOT
WORKFLOW_DIR = PROJECT_ROOT / ".github" / "workflows"


class TestWorkflowSecurity(unittest.TestCase):

    def test_external_actions_are_pinned_to_shas(self):
        workflows = list(WORKFLOW_DIR.glob("*.yaml"))
        workflows += list(
            (PROJECT_ROOT / ".github" / "actions").glob("*/action.yml")
        )

        self.assertTrue(workflows, "No workflow files found")

        for workflow in workflows:
            content = workflow.read_text(encoding="utf-8")

            actions = re.findall(
                r"^\s*uses:\s*([^\s#]+)",
                content,
                re.MULTILINE,
            )

            for action in actions:
                if action.startswith("./"):
                    continue

                with self.subTest(
                    workflow=workflow.name,
                    action=action,
                ):
                    self.assertRegex(
                        action,
                        r"^[^@\s]+@[0-9a-f]{40}$",
                        "External actions must use a full commit SHA",
                    )


if __name__ == "__main__":
    unittest.main()
