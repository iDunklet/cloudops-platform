# Contributing to CloudOps Platform

We develop this project using focused branches, reviewed PRs and automated
validation. Current deployment workflows are **simulation-only** and must not
access AWS or broaden IAM permissions without separate authorization and review.

## Setup

Use Python **3.13**, Git, and the versions in `requirements-dev.txt`.
The GitHub workflows share a local composite action for consistent setup.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m scripts.check
```

The check runner lints all three CloudFormation templates, validates IAM JSON
policies and discovers tests recursively under `tests/`.

For a focused test run:

```powershell
$env:PYTHONPATH = "scripts"
python -m unittest discover -s tests -t . -p "test_*.py" -v
```

If Windows Application Control blocks `cfn-lint.exe`, **do not disable
security protections**. The local checker reports the failure and continues
other checks, while still returning a nonzero exit code. GitHub CI runs lint
on its hosted environment.

## AI-assisted contributions

Agent contributors should read [AGENTS.md](AGENTS.md) and the [context index](docs/ai-context/README.md), verify current repository facts, and preserve the documented deployment-simulation boundary. Documentation changes should be checked for link validity, stale status statements and accidental disclosure of secrets or personal information. Update milestone context only when something meaningful changes; the [ChatGPT setup](docs/ai-context/CHATGPT_PROJECT_SETUP.md) is a separate, optional user-interface configuration.

## Change workflow

1. Branch from the latest `main`.
2. Keep shared application configuration in `scripts/shared/`, separate
   from offline IAM policy fixtures in `scripts/iam_checks/config.py`.
3. Place new tests in `tests/deployment/`, `tests/iam/`,
   `tests/workflows/`, or `tests/tooling/`.
4. Run relevant tests and `python -m scripts.check`.
5. Open a PR using the standard template and wait for both CI checks.
6. Review security, cost, documentation and rollback impact before merging.

Do not commit passwords, tokens or access keys. Do not assume IAM roles or
CloudFormation resources in this repository have actually been deployed.

See [Architecture](docs/architecture.md) and
[Change-set pipeline](docs/change-set-pipeline.md).
