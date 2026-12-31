
"""Run all CloudOps Platform local validation checks."""

import os
import shutil
import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    """Run infrastructure, IAM, and Python tests."""
    cfn_lint = shutil.which("cfn-lint")

    if cfn_lint is None:
        print(
            "Missing cfn-lint. Install dependencies with: "
            "python -m pip install -r requirements-dev.txt",
            flush=True,
        )
        return 1

    checks = [
        (
            "CloudFormation lint",
            [
                cfn_lint,
                "infrastructure/template.yaml",
                "infrastructure/bootstrap/iam-dev.yaml",
                "infrastructure/bootstrap/identity-dev.yaml",
            ],
        ),
        (
            "IAM security validation",
            [sys.executable, "scripts/validate_iam.py"],
        ),
        (
            "Python unit and integration tests",
            [
                sys.executable,
                "-m",
                "unittest",
                "discover",
                "-s",
                "tests",
                "-t",
                ".",
                "-p",
                "test_*.py",
                "-v",
            ],
        ),
    ]

    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(PROJECT_ROOT / "scripts")

    failed = []

    for name, command in checks:
        print(f"\n{'=' * 50}", flush=True)
        print(f"Running: {name}", flush=True)
        print("=" * 50, flush=True)

        try:
            result = subprocess.run(
                command,
                cwd=PROJECT_ROOT,
                env=environment,
                check=False,
            )
        except OSError as error:
            print(f"ERROR: Could not start {name}: {error}", flush=True)
            failed.append(name)
            continue

        if result.returncode != 0:
            failed.append(name)

    print("\nCloudOps validation summary", flush=True)

    if failed:
        for name in failed:
            print(f"FAIL: {name}")
        return 1

    print("PASS: All validation checks succeeded")
    return 0


if __name__ == "__main__":
    sys.exit(main())
