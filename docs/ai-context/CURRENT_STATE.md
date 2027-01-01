# Current state — 2026-12-31

Reviewed `main` at `3bb57fb96c6abf9649f1c760596476125cb48c4e`.
Recheck GitHub and account evidence before acting.

- [PR #59](https://github.com/iDunklet/cloudops-platform/pull/59) merged.
  Infrastructure and IAM checks passed on its PR head. Inventory previews
  offline by default. Explicit discovery checks three roles, the provider
  and the application stack. It does not check the bootstrap stack or table.
- The owner reports [manual dev IAM bootstrap](../aws-readiness.md) in
  `eu-north-1` and supplied role and provider readbacks. The separate
  bootstrap service role has broad permissions and requires review.
- [PR #62](https://github.com/iDunklet/cloudops-platform/pull/62) merged.
  Both main checks passed. The owner supplied diagnostic stack and role
  evidence. The [manual identity job](../oidc-security-design.md) is the
  sole OIDC exception. Environment enforcement still needs verification.
- GitHub Actions still simulates deployment. The GitHub-only diagnostic
  has [limited approval evidence](../approval-evidence.md#observed-outcomes).
  No live GitHub authentication, application deployment or recovery test
  has been demonstrated.
- [Independent approval](../change-set-approval-gate.md) remains unresolved.
  The [solo-maintainer option](../adr/0003-solo-maintainer-dev-approval.md)
  remains proposed. See the [roadmap](ROADMAP.md) before further work.
