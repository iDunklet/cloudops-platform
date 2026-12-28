"""Preview or simulate the selected dev bootstrap permissions."""

import argparse
import re
import sys
from dataclasses import dataclass

from scripts.shared.config import AWS_REGION, execution_role_name

SOURCE_ROLE = "AccountFullAccessRole"
IAM_REGION = "us-east-1"
ROLE_ACTIONS = (
    "iam:CreateRole", "iam:PutRolePolicy", "iam:GetRole",
    "iam:TagRole", "iam:DeleteRolePolicy", "iam:DeleteRole",
)


@dataclass(frozen=True)
class CheckGroup:
    label: str
    region: str
    resource: str
    actions: tuple[str, ...]


def plan(account: str) -> list[CheckGroup]:
    """Keep each simulation scoped to one resource."""
    prefix = f"arn:aws:iam::{account}:"
    groups = [CheckGroup("CloudFormation", AWS_REGION, "*", (
        "cloudformation:CreateStack",
        "cloudformation:DescribeStacks",
        "cloudformation:DescribeStackEvents",
    ))]
    for name in (execution_role_name("dev"), "CloudOps-GitHubDeploy-dev",
                 "CloudOps-GitHubExecute-dev"):
        groups.append(CheckGroup(name, IAM_REGION, prefix + "role/" + name, ROLE_ACTIONS))
    groups.append(CheckGroup(
        "GitHub OIDC", IAM_REGION, prefix + "oidc-provider/token.actions.githubusercontent.com",
        ("iam:CreateOpenIDConnectProvider", "iam:GetOpenIDConnectProvider",
         "iam:TagOpenIDConnectProvider", "iam:DeleteOpenIDConnectProvider"),
    ))
    return groups


def assess(row: dict, resource: str) -> str:
    """Return only fixed messages. Never print raw AWS data."""
    decision = row["EvalDecision"]
    if decision in ("implicitDeny", "explicitDeny"):
        return decision
    if decision != "allowed":
        return "unknown decision"
    if row.get("OrganizationsDecisionDetail", {}).get("AllowedByOrganizations") is not True:
        return "Organizations allowance unconfirmed"
    if row.get("MissingContextValues", []) != []:
        return "missing context"
    details = row.get("ResourceSpecificResults", [])
    if details == []:
        # Legacy responses can identify the single target at the top level.
        return "allowed" if row.get("EvalResourceName") == resource else "target unconfirmed"
    if len(details) != 1 or details[0]["EvalResourceName"] != resource:
        return "unexpected target"
    if details[0]["EvalResourceDecision"] != "allowed":
        return "resource allowance unconfirmed"
    if details[0].get("MissingContextValues", []) != []:
        return "missing resource context"
    return "allowed"


def simulate(iam, source: str, group: CheckGroup) -> dict[str, str]:
    pages = iam.get_paginator("simulate_principal_policy").paginate(
        PolicySourceArn=source,
        ActionNames=list(group.actions),
        ResourceArns=[group.resource],
        ContextEntries=[{
            "ContextKeyName": "aws:RequestedRegion",
            "ContextKeyValues": [group.region],
            "ContextKeyType": "string",
        }],
    )
    results = {}
    for page in pages:
        for row in page["EvaluationResults"]:
            action = row["EvalActionName"]
            if action not in group.actions or action in results:
                raise ValueError("Unexpected or duplicate action")
            results[action] = assess(row, group.resource)
    if results.keys() != set(group.actions):
        raise ValueError("Incomplete simulation")
    return results


def run(session) -> int:
    account = session.client("sts", region_name=AWS_REGION).get_caller_identity()["Account"]
    if not re.fullmatch(r"[0-9]{12}", account):
        raise ValueError("Invalid account")
    iam = session.client("iam", region_name=IAM_REGION)
    source = iam.get_role(RoleName=SOURCE_ROLE)["Role"]["Arn"]
    if not (source.startswith(f"arn:aws:iam::{account}:role/")
            and source.endswith("/" + SOURCE_ROLE)):
        raise ValueError("Unexpected role")
    groups = plan(account)
    total = sum(len(group.actions) for group in groups)
    passed = 0
    for group in groups:
        results = simulate(iam, source, group)
        count = sum(value == "allowed" for value in results.values())
        print(f"{group.label}: {count}/{len(group.actions)} allowed")
        for action, result in results.items():
            if result != "allowed":
                print(f"  {action}: {result}")
        passed += count
    print(f"Simulation: {passed}/{total} allowed. Deployment remains unauthorized.")
    return 0 if passed == total else 1


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--simulate", action="store_true",
                        help="Contact AWS using the current SDK session for read-only checks")
    args = parser.parse_args(argv)
    if not args.simulate:
        print(f"Offline preview for {SOURCE_ROLE}. No AWS requests or permission results.")
        for group in plan("<account>"):
            print(f"{group.label} ({group.region}): {', '.join(group.actions)}")
        return 0

    try:
        import boto3
        from botocore.exceptions import BotoCoreError, ClientError
    except ImportError:
        print("Simulation requires boto3. See docs/aws-readiness.md.", file=sys.stderr)
        return 2
    try:
        return run(boto3.Session())
    except (BotoCoreError, ClientError, OSError):
        print("AWS request failed. Check credentials, network and API access.", file=sys.stderr)
    except (KeyError, TypeError, ValueError, AttributeError, IndexError):
        print("Incomplete or unexpected AWS response. Check the target and results.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
