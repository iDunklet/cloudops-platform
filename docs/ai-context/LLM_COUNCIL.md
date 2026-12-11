# LLM Council

This is a proposed reconstruction of the earlier council, not a recovered transcript. It simulates specialist perspectives in one assistant; it does not call independent models or constitute independent approval.

## Roles
- Cloud Architect: architecture, boundaries, scalability.
- Security Engineer: IAM, OIDC, threat model, least privilege.
- Senior DevOps Engineer: CI/CD, IaC, maintainability and tests.
- SRE Engineer: reliability, observability and rollback.
- FinOps Engineer: cost exposure and safeguards.
- Chairman: synthesize disagreements and recommend a scoped next step.

## Protocol
Trigger with "Consejo:" or for significant architectural, security or cost decisions. Verify repository evidence first. Each role provides findings, risks and a recommendation; challenge conflicting assumptions; the chairman summarizes consensus, dissent, blockers, proposed PR scope and validation. Mark unknowns explicitly. The maintainer authorizes implementation and merge separately. Council output never replaces enforceable deployment approval or actual testing.
