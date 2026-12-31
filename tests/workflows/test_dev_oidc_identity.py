"""Exercise the manual diagnostic without GitHub credentials or AWS access."""

import json
import shutil
import subprocess
import unittest

from tests.helpers import PROJECT_ROOT, load_workflow_yaml


WORKFLOW = PROJECT_ROOT / ".github/workflows/dev-oidc-identity.yaml"
ACCOUNT = "123456789012"
ARN = f"arn:aws:sts::{ACCOUNT}:assumed-role/CloudOps-GitHubIdentity-dev/identity-42"
SECRET = "${{ secrets.DEV_AWS_ACCOUNT_ID }}"
BASH = shutil.which("bash")


class TestDevIdentity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workflow = load_workflow_yaml(WORKFLOW)
        cls.job = cls.workflow["jobs"]["identity"]
        cls.validate, cls.auth, cls.verify = cls.job["steps"]

    def test_isolated_manual_job(self):
        self.assertFalse((PROJECT_ROOT / "docs/blueprints" / WORKFLOW.name).exists())
        self.assertEqual(set(self.workflow), {"name", "on", "permissions", "jobs"})
        self.assertEqual(self.workflow["on"], {"workflow_dispatch": ""})
        self.assertEqual(self.workflow["permissions"], {})
        self.assertEqual(list(self.workflow["jobs"]), ["identity"])
        self.assertEqual(set(self.job), {
            "if", "runs-on", "timeout-minutes", "environment", "permissions", "steps"
        })
        self.assertEqual(self.job["if"], (
            "github.repository == 'iDunklet/cloudops-platform' && "
            "github.ref == 'refs/heads/main' && github.run_attempt == '1'"
        ))
        self.assertEqual(self.job["environment"], "dev-identity")
        self.assertEqual(self.job["timeout-minutes"], "5")
        self.assertEqual(self.job["runs-on"], "ubuntu-latest")
        self.assertEqual(self.job["permissions"], {"id-token": "write"})
        for step in (self.validate, self.verify):
            self.assertEqual(set(step), {"name", "shell", "env", "run"})
            self.assertEqual(step["shell"], "bash")
            self.assertEqual(step["env"], {"ACCOUNT": SECRET})

    def test_only_reviewed_shell_commands_run_with_token_access(self):
        self.assertEqual(self.validate["run"], """\
[[ "$ACCOUNT" =~ ^[0-9]{12}$ ]] || {
  echo "Invalid dev account configuration."
  exit 1
}
""")
        self.assertEqual(self.verify["run"], """\
expected="arn:aws:sts::${ACCOUNT}:assumed-role/CloudOps-GitHubIdentity-dev/identity-${GITHUB_RUN_ID}"
if ! actual=$(aws sts get-caller-identity --query Arn --output text --no-cli-pager 2>/dev/null) ||
   [[ "$actual" != "$expected" ]]; then
  echo "Dev identity verification failed."
  exit 1
fi
echo "Dev identity verified."
""")

    def test_restricted_session(self):
        self.assertEqual(set(self.auth), {"name", "uses", "with"})
        self.assertEqual(self.auth["uses"], (
            "aws-actions/configure-aws-credentials@789683517d297d8e6dae7a179e3ab5483a61a739"
        ))
        inputs = self.auth["with"].copy()
        self.assertEqual(json.loads(inputs.pop("inline-session-policy")), {
            "Version": "2012-10-17",
            "Statement": [{"Effect": "Deny", "Action": "*", "Resource": "*"}],
        })
        self.assertEqual(inputs, {
            "aws-region": "eu-north-1",
            "audience": "sts.amazonaws.com",
            "allowed-account-ids": SECRET,
            "mask-aws-account-id": "true",
            "unset-current-credentials": "true",
            "role-to-assume": f"arn:aws:iam::{SECRET}:role/CloudOps-GitHubIdentity-dev",
            "role-session-name": "identity-${{ github.run_id }}",
            "role-duration-seconds": "900",
        })

    def run_step(self, step, **env):
        if not BASH:
            self.skipTest("Shell checks require Bash on the Linux CI runner")
        stub = """
        aws() {
            [[ "$*" == "sts get-caller-identity --query Arn --output text --no-cli-pager" ]] || exit 2
            echo "$RESULT"
            echo "private diagnostic" >&2
            return "$STATUS"
        }
        """
        return subprocess.run(
            [BASH, "--noprofile", "--norc", "-eo", "pipefail", "-c", stub + step["run"]],
            env={"PATH": "", "GITHUB_RUN_ID": "42", "ACCOUNT": ACCOUNT, **env},
            capture_output=True, text=True, timeout=5,
        )

    def test_account_required_before_authentication(self):
        for value in ("", "123", ACCOUNT + "0", ACCOUNT + "\n", "x" + ACCOUNT[1:], ACCOUNT):
            with self.subTest(value=value):
                result = self.run_step(self.validate, ACCOUNT=value)
                self.assertEqual(result.returncode, 0 if value == ACCOUNT else 1)
                self.assertNotIn(ACCOUNT, result.stdout + result.stderr)

    def test_exact_identity_and_private_failures(self):
        for arn, status in (
            (ARN, "0"), ("", "0"), (ARN, "1"), (ARN.replace(ACCOUNT, "0" * 12), "0"),
            (ARN.replace("Identity", "Execute"), "0"), (ARN + "0", "0"),
            (ARN.replace("Identity", "Deploy"), "0"),
        ):
            with self.subTest(arn=arn, status=status):
                result = self.run_step(self.verify, RESULT=arn, STATUS=status)
                ok = arn == ARN and status == "0"
                self.assertEqual(result.returncode, 0 if ok else 1)
                self.assertEqual(result.stderr, "")
                self.assertEqual(result.stdout.strip(), (
                    "Dev identity verified." if ok else "Dev identity verification failed."
                ))
