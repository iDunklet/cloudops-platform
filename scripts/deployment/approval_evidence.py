"""OFFLINE comparison of synthetic GitHub deployment review evidence.

No API, credentials, workflow activation or authorization. Matching synthetic
inputs does not prove that a real approval followed inspection.
"""

from dataclasses import dataclass
import re


REPOSITORY = "iDunklet/cloudops-platform"
APPROVAL_ENVIRONMENT = "dev-change-set-approval"
COMMIT_RE = re.compile(r"[a-f0-9]{40}", re.ASCII)
DIGEST_RE = re.compile(r"[a-f0-9]{64}", re.ASCII)


@dataclass(frozen=True)
class ExpectedReview:
    """Separately supplied synthetic expectations, never from review history."""

    repository_id: int
    run_id: int
    commit_sha: str
    environment_id: int
    reviewer_id: int
    manifest_sha256: str


def _positive_id(value):
    return type(value) is int and value > 0


def _matches(pattern, value):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def _same_object_fields(record, expected):
    """Require exact values and types for selected fields; allow API metadata."""
    return isinstance(record, dict) and all(
        type(record.get(key)) is type(value) and record[key] == value
        for key, value in expected.items()
    )


def compare_synthetic_review(evidence, *, expected):
    """Return consistency errors, not an approval or execution verdict.

    The test envelope deliberately labels its inputs synthetic. Run metadata
    and review history are separate GitHub-shaped fixtures; the real history
    response does not itself identify a run attempt or approval event time.
    """
    if not isinstance(expected, ExpectedReview):
        return ["Missing separately supplied synthetic expectations"]
    if not all(_positive_id(value) for value in (
        expected.repository_id, expected.run_id,
        expected.environment_id, expected.reviewer_id,
    )):
        return ["Malformed expected identifier"]
    if not _matches(COMMIT_RE, expected.commit_sha):
        return ["Malformed expected commit SHA"]
    if not _matches(DIGEST_RE, expected.manifest_sha256):
        return ["Malformed expected manifest SHA-256"]

    if not isinstance(evidence, dict) or set(evidence) != {
        "source", "run", "history"
    } or evidence.get("source") != "synthetic-fixture":
        return ["Only the synthetic test envelope is supported"]

    run = evidence["run"]
    if not _same_object_fields(run, {
        "id": expected.run_id,
        "run_attempt": 1,
        "head_sha": expected.commit_sha,
        "head_branch": "main",
        "event": "workflow_dispatch",
    }):
        return ["Run identity, source or fresh-attempt check failed"]

    repository = {"id": expected.repository_id, "full_name": REPOSITORY}
    if not all(_same_object_fields(run.get(key), repository)
               for key in ("repository", "head_repository")):
        return ["Repository or head repository mismatch"]

    history = evidence["history"]
    if not isinstance(history, list) or len(history) != 1:
        return ["Expected exactly one review record in the synthetic history"]
    review = history[0]
    if not _same_object_fields(review, {
        "state": "approved",
        "comment": f"reviewed-manifest-sha256: {expected.manifest_sha256}",
    }):
        return ["Review state or exact digest acknowledgement mismatch"]

    environments = review.get("environments")
    if not isinstance(environments, list) or len(environments) != 1:
        return ["Expected exactly one reviewed environment"]
    if not _same_object_fields(environments[0], {
        "name": APPROVAL_ENVIRONMENT,
        "id": expected.environment_id,
    }):
        return ["Reviewed environment identity mismatch"]

    if not _same_object_fields(review.get("user"), {
        "id": expected.reviewer_id,
        "type": "User",
    }):
        return ["Reviewer identity or type mismatch"]

    return []
