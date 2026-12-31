# Near-term priorities — 2026-12-31

See the [current state](CURRENT_STATE.md) for evidence and the
[root roadmap](../../README.md#roadmap) for long-term goals.

1. Review the [bootstrap service role](../aws-readiness.md), access to
   stack operations, and GitHub workflow and environment protections.
   Propose a least-privilege remediation with a recovery path.
2. Verify the immutable subject and isolated role for the [dev OIDC identity check](../oidc-security-design.md#5-manual-dev-identity-diagnostic) before activation.
   Require review and explicit authorization. Restrict the session and log no credentials
   or account identifiers. Exclude change-set and application operations.
3. **HUG-18** — resolve [post-inspection approval](../change-set-approval-gate.md),
   including reviewer independence, private inspection and binding to the
   exact AWS change set. Authentication alone cannot satisfy this gate.
4. **HUG-19** — review [runbooks PR #48](https://github.com/iDunklet/cloudops-platform/pull/48)
   separately, including DynamoDB retention and recovery risks.
5. **HUG-16 / HUG-10** — recheck account eligibility, costs, dependent
   permissions and recovery before any application changes. Require separate
   authorization for preparation and execution. Keep production out of scope.
