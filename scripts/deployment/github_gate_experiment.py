"""GitHub-only diagnostic: actual review history for a synthetic request.

No AWS client, OIDC token, approval submission or execution authorization.
The API client only reads fixed endpoints for this repository.
"""

from dataclasses import dataclass
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from urllib.error import URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from deployment.approval_evidence import APPROVAL_ENVIRONMENT, REPOSITORY


WORKFLOW = ".github/workflows/approval-gate-experiment.yaml"
WORKFLOW_REF = f"{REPOSITORY}/{WORKFLOW}@refs/heads/main"
MAX_RESPONSE_BYTES = 1024 * 1024


class ExperimentError(ValueError):
    """Incomplete or inconsistent diagnostic evidence."""


def require(condition, message):
    if not condition:
        raise ExperimentError(message)


def matching_fields(record, fields):
    return isinstance(record, dict) and all(
        type(record.get(key)) is type(value) and record[key] == value
        for key, value in fields.items()
    )


@dataclass(frozen=True)
class RunContext:
    repository_id: int
    owner_id: int
    run_id: int
    commit: str

    @classmethod
    def from_environment(cls, env):
        require(env.get("GITHUB_REPOSITORY") == REPOSITORY
                and env.get("GITHUB_REF") == "refs/heads/main"
                and env.get("GITHUB_EVENT_NAME") == "workflow_dispatch"
                and env.get("GITHUB_RUN_ATTEMPT") == "1"
                and env.get("GITHUB_WORKFLOW_REF") == WORKFLOW_REF,
                "Only a fresh manual run of this workflow on main is supported")
        commit = env.get("GITHUB_SHA", "")
        require(re.fullmatch(r"[a-f0-9]{40}", commit) is not None
                and env.get("GITHUB_WORKFLOW_SHA") == commit,
                "Source/workflow revision mismatch")
        ids = []
        for key in ("GITHUB_REPOSITORY_ID", "GITHUB_REPOSITORY_OWNER_ID",
                    "GITHUB_RUN_ID"):
            value = env.get(key, "")
            require(re.fullmatch(r"[1-9][0-9]{0,19}", value) is not None,
                    "Missing or malformed GitHub context identifier")
            ids.append(int(value))
        return cls(*ids, commit)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ExperimentError("Unexpected GitHub API redirect")


class ReadAPI:
    """Fixed-host, bounded GET requests; never print tokens or response bodies."""

    def __init__(self, token, context):
        require(bool(token), "Missing read-only GitHub job token")
        self.token = token
        self.run_id = context.run_id

    def _get(self, suffix):
        url = f"https://api.github.com/repos/{REPOSITORY}/{suffix}"
        request = Request(url, method="GET", headers={
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        })
        try:
            with build_opener(NoRedirect()).open(request, timeout=15) as response:
                raw = response.read(MAX_RESPONSE_BYTES + 1)
            require(len(raw) <= MAX_RESPONSE_BYTES, "GitHub API response too large")
            return json.loads(raw)
        except (URLError, OSError, UnicodeError, json.JSONDecodeError):
            raise ExperimentError("GitHub read API request failed") from None

    def run(self):
        return self._get(f"actions/runs/{self.run_id}")

    def history(self):
        return self._get(f"actions/runs/{self.run_id}/approvals")

    def environment(self):
        return self._get(f"environments/{APPROVAL_ENVIRONMENT}")

    def branches(self):
        return self._get(
            f"environments/{APPROVAL_ENVIRONMENT}/deployment-branch-policies"
        )


def check_run(record, context):
    expected_repo = {"id": context.repository_id, "full_name": REPOSITORY}
    require(matching_fields(record, {
        "id": context.run_id, "run_attempt": 1, "head_sha": context.commit,
        "head_branch": "main", "event": "workflow_dispatch",
    }), "Unexpected GitHub run metadata")
    # GitHub run path may include the ref suffix; require this exact workflow.
    require(record.get("path") in (WORKFLOW, f"{WORKFLOW}@refs/heads/main"),
            "Unexpected API workflow path")
    require(all(matching_fields(record.get(key), expected_repo)
                for key in ("repository", "head_repository")),
            "Repository mismatch")


def check_environment(record, branches, context):
    require(isinstance(record, dict) and record.get("name") == APPROVAL_ENVIRONMENT,
            "Unexpected environment")
    env_id = record.get("id")
    require(type(env_id) is int and env_id > 0, "Invalid environment identifier")
    rules = record.get("protection_rules")
    require(isinstance(rules, list) and all(isinstance(r, dict) for r in rules),
            "Missing environment protection rules")
    reviewers = [r for r in rules if r.get("type") == "required_reviewers"]
    require(len(reviewers) == 1 and reviewers[0].get("prevent_self_review") is False,
            "Unexpected required reviewer rule or self-review configuration")
    users = reviewers[0].get("reviewers")
    require(isinstance(users, list) and len(users) == 1
            and matching_fields(users[0], {"type": "User"})
            and matching_fields(users[0].get("reviewer"), {"id": context.owner_id}),
            "Expected only the repository owner as required reviewer")
    require(matching_fields(record.get("deployment_branch_policy"), {
        "protected_branches": False, "custom_branch_policies": True,
    }), "Expected selected branch policy")
    require(matching_fields(branches, {"total_count": 1}),
            "Expected one selected branch policy")
    policies = branches.get("branch_policies")
    require(isinstance(policies, list) and len(policies) == 1
            and matching_fields(policies[0], {"name": "main"})
            and policies[0].get("type", "branch") == "branch",
            "Expected only the selected main branch policy")
    # Older documented responses omit policy type and admin bypass; the
    # maintainer must separately confirm both in the GitHub Settings UI.
    return env_id


def synthetic_digest(context, env_id):
    manifest = {
        "schema": 1,
        "purpose": "github-only-synthetic-approval-experiment",
        "change": "fictional metadata-only test; no resource exists",
        "repository": REPOSITORY,
        "repository_id": context.repository_id,
        "workflow_ref": WORKFLOW_REF,
        "run_id": context.run_id,
        "run_attempt": 1,
        "commit": context.commit,
        "environment": APPROVAL_ENVIRONMENT,
        "environment_id": env_id,
        "reviewer_id": context.owner_id,
    }
    encoded = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def acknowledgement(digest):
    return f"reviewed-manifest-sha256: {digest}"


def check_history(history, context, env_id, digest):
    require(isinstance(history, list) and len(history) == 1,
            "Missing or ambiguous GitHub review history")
    record = history[0]
    require(matching_fields(record, {
        "state": "approved", "comment": acknowledgement(digest),
    }), "Review state or digest comment mismatch")
    environments = record.get("environments")
    require(isinstance(environments, list) and len(environments) == 1
            and matching_fields(environments[0], {
                "id": env_id, "name": APPROVAL_ENVIRONMENT,
            }), "Approval environment mismatch")
    require(matching_fields(record.get("user"), {
        "id": context.owner_id, "type": "User",
    }), "Review actor mismatch")


def prepare(api, context):
    check_run(api.run(), context)
    env_id = check_environment(api.environment(), api.branches(), context)
    history = api.history()
    require(isinstance(history, list) and not history,
            "Unexpected existing review before synthetic request publication")
    return synthetic_digest(context, env_id)


def verify(api, context, expected_digest):
    check_run(api.run(), context)
    env_id = check_environment(api.environment(), api.branches(), context)
    digest = synthetic_digest(context, env_id)
    require(expected_digest == digest, "Prepared synthetic digest mismatch")
    check_history(api.history(), context, env_id, digest)


def append(path, text):
    with Path(path).open("a", encoding="utf-8") as file:
        file.write(text + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("prepare", "verify"))
    args = parser.parse_args()
    try:
        context = RunContext.from_environment(os.environ)
        api = ReadAPI(os.environ.get("GH_TOKEN"), context)
        if args.phase == "prepare":
            digest = prepare(api, context)
            message = (
                "GitHub-only synthetic review. No AWS resource exists.\n\n"
                "Proposed change: fictional metadata-only test.\n\n"
                "After confirming the verify job is waiting, paste this exact "
                "line into the GitHub environment approval comment:\n\n"
                f"`{acknowledgement(digest)}`\n"
            )
            append(os.environ["GITHUB_STEP_SUMMARY"], message)
            append(os.environ["GITHUB_OUTPUT"], f"digest={digest}")
            print("Synthetic review request published; no existing review found.")
        else:
            verify(api, context, os.environ.get("EXPECTED_DIGEST"))
            message = ("PASS: GitHub review history matched this synthetic "
                       "request. NOT authorization to deploy; no AWS calls.")
            append(os.environ["GITHUB_STEP_SUMMARY"], message)
            print(message)
        return 0
    except (ExperimentError, OSError, KeyError) as error:
        # Never output unexpected raw API values or response bodies.
        message = str(error) if isinstance(error, ExperimentError) else "Diagnostic IO failure"
        print(f"BLOCKED: {message}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
