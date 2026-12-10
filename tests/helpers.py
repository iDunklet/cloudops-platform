"""Shared YAML and subprocess fixtures for CloudOps tests."""

import os
import subprocess
import sys
from pathlib import Path

import yaml


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def load_workflow_yaml(path: Path):
    """Load YAML literally for GitHub workflow and IAM bootstrap tests."""
    with Path(path).open(encoding="utf-8") as file:
        return yaml.load(file, Loader=yaml.BaseLoader)


def run_python_module(module: str, *args: str, timeout: int = 15):
    """Execute a Python CLI with the repository script directory importable."""
    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(PROJECT_ROOT / "scripts")
    return subprocess.run(
        [sys.executable, "-m", module, *args],
        cwd=PROJECT_ROOT,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
        timeout=timeout,
    )
