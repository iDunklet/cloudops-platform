# Engineering handoff

**Checkpoint:** 2026-12-28. Reviewed `main` at
`d358d9af33fb5b718e7dca98cdabb259583d61d4`
([PR #54](https://github.com/iDunklet/cloudops-platform/pull/54) merged).
Not automatic chat memory; verify new work against GitHub.

## Confirmed progress

- [PR #44](https://github.com/iDunklet/cloudops-platform/pull/44):
  **merged**, dev change-set IAM preparation/execution separation defined
  offline, not provisioned.
- [PR #45](https://github.com/iDunklet/cloudops-platform/pull/45):
  **merged**, shared agent context and simulated LLM Council.
- [PR #46](https://github.com/iDunklet/cloudops-platform/pull/46):
  **merged**, offline synthetic review metadata contract.
- [PR #54](https://github.com/iDunklet/cloudops-platform/pull/54):
  **merged**, GitHub-only manual approval diagnostic. Both validation
  workflows passed on the reviewed main commit. The diagnostic has been
  exercised; see [observed outcomes](../approval-evidence.md#observed-outcomes)
  for attempt-specific limitations.
- Target region: `eu-north-1`. The owner reports Free Plan project reopening,
  legacy cleanup, no credit consumption at the checkpoint, successful
  read-only CloudFormation stack inventory and 25 allowed permission
  simulation evaluations. See the [AWS readiness record](../aws-readiness.md)
  for scope and evidence limitations.
- No verified live CloudOps IAM bootstrap, GitHub federation or application
  deployment; the [solo-maintainer option](../adr/0003-solo-maintainer-dev-approval.md)
  is still proposed. Live activation remains NO-GO.

## Next actions and approvals

1. Read [AGENTS.md](../../AGENTS.md), [AI context](README.md) and
   current PRs/CI.
2. Finish the AWS readiness review, including full legacy inventory, account
   eligibility, dependent permissions, cost controls and rollback.
3. Review [HUG-18 post-inspection approval design](../change-set-approval-gate.md).
   Obtain fresh synthetic positive evidence and resolve the independent-review
   decision, exact-change-set AWS provenance and private inspection safeguards.
4. Review the open [HUG-19 runbooks PR #48](https://github.com/iDunklet/cloudops-platform/pull/48)
   separately; real recovery remains untested. Reconcile overlapping handoff
   documentation if merging that PR later.
5. Prefer Python and the existing module/test structure for future reusable
   preflight automation; keep YAML for workflows and infrastructure. Do not
   activate a live AWS workflow as part of this documentation checkpoint.
6. Do not start HUG-10 live AWS activation until readiness and deployment
   approval safeguards are verified and the maintainer explicitly authorizes
   each sensitive action.

Do not store secrets, account numbers or private support correspondence.
