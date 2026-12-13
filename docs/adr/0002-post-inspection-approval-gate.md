# ADR 0002: Require verifiable approval after real change-set inspection

**Date:** 2026-12-13  
**Status:** Proposed (pending review/merge, not permission to deploy)

## Context

Merged [PR #44](https://github.com/iDunklet/cloudops-platform/pull/44)
defines distinct **offline** preparer/executor IAM roles. Merged
[PR #46](https://github.com/iDunklet/cloudops-platform/pull/46)
tests a synthetic metadata contract. Neither supplies AWS provenance or
independent reviewer enforcement. The existing blueprint is inactive.
Repository visibility is public, but its actual environment approval
configuration cannot be verified with the current connector.

## Options

1. **Environment name only:** insufficient; a job `environment:`
   reference does not prove a protected approval.
2. **One manual workflow or `approved: true` flag:** rejected; approval
   may precede inspection or be forged by an artifact producer.
3. **Two-stage prepare/inspect → independently protected execute job:**
   selected for **future** activation, subject to verified independent
   environment reviewers and trustworthy exact-manifest binding.
4. **External independent approval service:** fallback if GitHub
   cannot enforce genuine separation; deferred to avoid cost/complexity.

## Proposed decision

Do not activate AWS execution until the controls in
[HUG-18 design](../change-set-approval-gate.md) are verified:
exact AWS ChangeSetId and complete resource changes, stable source commit
and template digest, independent post-inspection human approval tied to
a canonical manifest, fresh AWS revalidation and fail-closed handling.

## Consequences

- Clear blocker if an independent reviewer cannot be configured.
- Extra review and audit work before any CloudFormation mutations.
- No AWS resources, IAM changes, registered workflows or GitHub
  environment changes in this ADR or its PR.
