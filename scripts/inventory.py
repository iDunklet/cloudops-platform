"""Preview or check dev resource names for collisions before bootstrap."""

import argparse
import re
import sys

from scripts.shared.config import (
    AWS_REGION, DEV_ROLE_NAMES, GITHUB_ISSUER, IAM_REGION, stack_name,
)

STACK = stack_name("dev")
TARGETS = (*DEV_ROLE_NAMES, GITHUB_ISSUER, STACK)
ABSENT = "absent"
EXISTS = "exists (review ownership)"
UNKNOWN = "inconclusive"


def lookup(target, iam, cfn, account):
    """Use one named lookup per target. Never return AWS response data."""
    if target == STACK:
        response = cfn.describe_stacks(StackName=STACK)
        stacks = response["Stacks"]
        if response.get("NextToken") or not isinstance(stacks, list) or len(stacks) != 1:
            return UNKNOWN
        matches = stacks[0]["StackName"] == STACK
    elif target == GITHUB_ISSUER:
        arn = f"arn:aws:iam::{account}:oidc-provider/{GITHUB_ISSUER}"
        provider = iam.get_open_id_connect_provider(OpenIDConnectProviderArn=arn)
        matches = provider["Url"].removeprefix("https://") == GITHUB_ISSUER
    else:
        role = iam.get_role(RoleName=target)["Role"]
        matches = role["RoleName"].casefold() == target.casefold()
    return EXISTS if matches else UNKNOWN


def is_missing(target, error):
    """A generic CloudFormation ValidationError can have other causes."""
    if target == STACK:
        return (error.get("Code") == "ValidationError"
                and error.get("Message") == f"Stack with id {STACK} does not exist")
    return error.get("Code") == "NoSuchEntity"


def discover(session):
    from botocore.exceptions import BotoCoreError, ClientError

    sts = session.client("sts", region_name=AWS_REGION)
    account = sts.get_caller_identity()["Account"]
    if not re.fullmatch(r"[0-9]{12}", account):
        raise ValueError("Invalid account")
    iam = session.client("iam", region_name=IAM_REGION)
    cfn = session.client("cloudformation", region_name=AWS_REGION)
    results = {}
    for target in TARGETS:
        try:
            status = lookup(target, iam, cfn, account)
        except ClientError as exc:
            error = exc.response.get("Error", {})
            status = ABSENT if is_missing(target, error) else UNKNOWN
        except (BotoCoreError, OSError, KeyError, TypeError, AttributeError):
            status = UNKNOWN
        results[target] = status
    return results


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--discover", action="store_true",
                        help="Use the current AWS SDK session for read-only lookups")
    args = parser.parse_args(argv)
    if not args.discover:
        print("Offline preview. No AWS requests or inventory results.")
        for target in TARGETS:
            print(f"{target} ({AWS_REGION if target == STACK else 'global IAM'})")
        return 0

    try:
        import boto3
        from botocore.exceptions import BotoCoreError, ClientError
    except ImportError:
        print("Discovery requires boto3. See docs/aws-readiness.md.", file=sys.stderr)
        return 2
    try:
        results = discover(boto3.Session())
    except (BotoCoreError, ClientError, OSError, KeyError, TypeError, ValueError, AttributeError):
        print("Inventory inconclusive. Check AWS session and responses privately.", file=sys.stderr)
        return 2

    for target, status in results.items():
        print(f"{target}: {status}")
    print("Deployment remains unauthorized.")
    if UNKNOWN in results.values():
        return 2
    return 1 if EXISTS in results.values() else 0


if __name__ == "__main__":
    sys.exit(main())
