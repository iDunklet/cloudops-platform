## Summary

Describe the change and its engineering value.

## Why this change?

Explain the maintainability, reliability, security or user impact.

## Changes

Describe the modules and workflows affected.

## Verification

- [ ] `python -m scripts.check` passed (or explain the local limitation).
- [ ] GitHub `validate` and `validate-iam` checks passed.
- [ ] Existing CLI behavior and output formats remain compatible, or changes are documented.

## Security impact

Describe IAM trust, permissions, GitHub token, or credentials changes. State **None** if unchanged.

## AWS cost and deployment impact

State explicitly whether this PR contacts AWS, creates AWS resources, or activates a deployment.

## Rollback

Describe how the change can be reverted safely.
