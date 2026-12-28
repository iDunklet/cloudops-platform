# HUG-18 — Offline approval evidence comparison

**Status: synthetic prototype only. No live approval or AWS authorization.**
The [solo-maintainer proposal](adr/0003-solo-maintainer-dev-approval.md)
remains unaccepted. The original offline module does not contact GitHub; the
separate GitHub-only diagnostic below reads real review history for fictional
changes. No AWS integration or IAM changes are introduced.

## Why compare evidence?

A review of a change set should not be reusable for another run, source
commit, environment, reviewer, or set of changes. This prototype compares
invented records shaped like GitHub's documented responses against
independently supplied synthetic expectations.

| Check | Expected synthetic value |
| --- | --- |
| Source | Explicit synthetic fixture envelope, never a live API response |
| Run | Expected numeric run ID, attempt 1, exact commit, main, workflow_dispatch |
| Repository | Both source and head repository name and numeric ID match |
| Review | Exactly one record; state is approved |
| Environment | Exactly one environment; expected approval environment name and ID |
| Reviewer | Expected numeric user ID and User type |
| Comment | Exactly `reviewed-manifest-sha256: <64 lowercase hex characters>` |

The distinct [offline change-set contract](change-set-review-contract.md)
continues to require `not_approved`. Neither module can grant permission.
The manifest hash here is a supplied synthetic value: actual manifest
serialization, trusted digest derivation, immutable handoff and AWS provenance
are not implemented. A matching numeric user ID is not independent review.

## Test locally

The [unit tests](../tests/deployment/test_approval_evidence.py) exercise the
[comparison module](../scripts/deployment/approval_evidence.py), including
missing or conflicting records, modified digests, wrong identities,
unexpected source or reruns, malformed types and different expected run IDs.

In PowerShell, from the repository root:

```powershell
$env:PYTHONPATH = "scripts"
python -m unittest tests.deployment.test_approval_evidence -v
```

An empty error list means only that supplied synthetic fields agree. A caller
that fabricates both expected values and evidence could make them match.
No runtime integration, credential access, network call or approval submission
is implemented.

## GitHub-only gate experiment (manual, no AWS)

The real GitHub [review-history endpoint](https://docs.github.com/en/rest/actions/workflow-runs#get-the-review-history-for-a-workflow-run)
documents review state, comments, environments and user. Run metadata comes
from a separate endpoint. Do not assume the history record contains a unique
event identifier, review timestamp or run attempt. Matching a separately
supplied run ID alone cannot prove that history was fetched for that run.

The [manual diagnostic workflow](../.github/workflows/approval-gate-experiment.yaml)
is scoped to a fresh `workflow_dispatch` run on `main`. Its two jobs use only
`contents: read` and `actions: read`, the built-in short-lived GitHub job
token, immutable checkout and fixed read-only API requests. It uses no
environment secrets, AWS credentials, OIDC, AWS calls or approval submissions.
GitHub may create a deployment **record** for the referenced environment;
this does not represent a cloud deployment.

The [experiment script](../scripts/deployment/github_gate_experiment.py)
checks actual run metadata, the sole owner reviewer and selected main policy,
and requires empty review history before publishing a canonical synthetic
digest. The protected verification job re-fetches those details and compares
the digest with both the preparation output and the exact review comment.
It reports a diagnostic result only. No raw API records, credentials or
private AWS details are published. The REST response may omit administrator
bypass and branch-versus-tag details, so verify those in Settings separately.

### Run the experiment (merged in PR #54)

1. In **Settings → Environments → dev-change-set-approval**, confirm:
   owner is the only required reviewer, Prevent self-review is off,
   administrator bypass is off, only the main **branch** is allowed, and
   no environment secrets are required or stored for this test. If settings
   differ, stop rather than weakening them.
2. Open **Actions → Approval gate experiment (no AWS) → Run workflow**.
   Select **main**, then start a new run (do not re-run a previous run).
3. Confirm **prepare** succeeds and **verify** is *Waiting* for review.
   Read the synthetic change and exact digest line on the run Summary.
   If verification starts before manual review, cancel and investigate.
4. Select **Review deployments**, choose only `dev-change-set-approval`,
   paste the exact `reviewed-manifest-sha256: ...` line from the Summary
   into the approval comment, then manually approve.
5. Check the verification job's summary. Only the explicit diagnostic PASS
   and observed waiting-to-review transition count as evidence; an overall
   green run with skipped verification does not count.

### Negative cases (use separate fresh runs)

| Scenario | Expected observation |
| --- | --- |
| Reject the deployment review | Verification job never executes successfully |
| Approve with the wrong synthetic digest comment | Verification runs but reports BLOCKED |
| Fresh request | Different digest because run ID changes |
| Re-run a completed run | Preparation rejects attempts other than 1; verification conditional skips on reruns, including when only failed jobs are retried |

### Observed outcomes

**Checkpoint:** 2026-12-28.

The workflow was merged in [PR #54](https://github.com/iDunklet/cloudops-platform/pull/54).
The latest available job results and, where available, diagnostic logs were
reviewed for the following runs on the merged revision. These tests are
GitHub-only and use fictional review requests.

| Run | Evidence and observed result |
| --- | --- |
| [#1](https://github.com/iDunklet/cloudops-platform/actions/runs/49914362704) | Latest preparation job failed with the fresh-manual-main-run guard; verification skipped. The exact underlying settings or request condition responsible is unconfirmed. |
| [#2](https://github.com/iDunklet/cloudops-platform/actions/runs/49915616195) | Preparation succeeded; verification failed with the diagnostic review-state-or-digest mismatch. The maintainer reported approving the request without the required matching comment. |
| [#3](https://github.com/iDunklet/cloudops-platform/actions/runs/49916434801) | The earlier session recorded a positive first-attempt diagnostic result. This review could only retrieve the latest attempt, whose preparation failed with the fresh-run guard and verification skipped. The historical positive outcome is not independently reverified here; the latest failure must not be reported as a successful run. |
| [#4](https://github.com/iDunklet/cloudops-platform/actions/runs/50009496672) | Preparation succeeded; verification was unsuccessful with no verification steps recorded. The maintainer supplied a screenshot of a rejected review; verification logs were unavailable during this review. |

The observed negative results are consistent with the fail-closed synthetic
design. Before any activation, obtain fresh positive evidence and verify
the actual pause, reviewer, exact comment and run identity. A prior
successful diagnostic, even if reverified, would not prove independent
review or approval of real AWS changes.

The separate [approval-gate design](change-set-approval-gate.md) still requires
trusted AWS provenance, private inspection and cost/recovery safeguards; the
[dev-only risk exception](adr/0003-solo-maintainer-dev-approval.md) remains
proposed. If reliable evidence cannot be obtained, remain blocked. No flow
here authorizes an AWS action.
