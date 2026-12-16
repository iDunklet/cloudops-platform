# HUG-18 — Offline approval evidence comparison

**Status: synthetic prototype only. No live approval or AWS authorization.**
The [solo-maintainer proposal](adr/0003-solo-maintainer-dev-approval.md)
remains unaccepted. Existing workflows and IAM definitions are unchanged.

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

## Next: separately authorized, non-deploying gate experiment

The real GitHub [review-history endpoint](https://docs.github.com/en/rest/actions/workflow-runs#get-the-review-history-for-a-workflow-run)
documents review state, comments, environments and user. Run metadata comes
from a separate endpoint. Do not assume the history record contains a unique
event identifier, review timestamp or run attempt. Matching a separately
supplied run ID alone cannot prove that history was fetched for that run.

Before relying on the proposed binding, separately authorize and review a
GitHub-only experiment, with no AWS, OIDC, environment secrets or write-token
permissions:

- Publish a clearly synthetic review digest before the protected job can start.
- Observe pending status; manually approve with the exact synthetic digest.
- Confirm GitHub returns the expected history and the job starts only after
  review. Test rejection, incorrect digest and a fresh run; reruns must block.
- Verify the source, exact workflow identity, API endpoint/run correlation,
  environment rules, maintainer identity and read-only token permissions.
  Record results without publishing private information or credentials.

The experiment is not registered or authorized by this prototype. If the
ordering or provenance cannot be demonstrated, do not activate the live gate.
Live AWS deployment still requires the separate approval, IAM, cost,
provenance and recovery safeguards in the [approval-gate design](change-set-approval-gate.md).
