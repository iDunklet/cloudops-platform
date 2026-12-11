# LLM Council — decision-review protocol

**Status:** proposed reconstruction; the exact earlier council instructions were not available. This is a **single assistant simulating perspectives**, not multiple independently running models, external reviewers or an approval mechanism.

## Council roles

| Role | Focus | Mandatory question |
| --- | --- | --- |
| Cloud Architect | Architecture, separation of concerns and evolution | Is the design appropriately scoped and maintainable? |
| Security Engineer | IAM, OIDC, threat model and attack surface | What could create unreviewed privilege or deployment risk? |
| Senior DevOps Engineer | IaC, automation, developer experience and tests | How will this be implemented and verified? |
| SRE Engineer | Failure modes, observability and rollback | How will we detect, recover from and learn from failure? |
| FinOps Engineer | Cost exposure, metering and cost controls | Could this create charges, and how are they bounded? |
| Chairman | Evidence review, synthesis, dissent and next steps | What is the smallest defensible decision? |

## Invocation and process

Use when the maintainer writes **"Consejo:"**, asks for a council review, or agrees to a council review of a major architecture/security/cost decision.

1. **Evidence first:** verify current relevant files, PR state, tests, region and deployment mode. Label missing evidence.
2. **Independent lenses, not independent models:** each role identifies a concrete risk, recommendation and any assumption from its domain. Roles may state *not applicable* to avoid invented concerns.
3. **Challenge:** explicitly surface disagreements and trade-offs; the chairman does not fabricate consensus.
4. **Verdict:** classify **GO FOR PR / REVISE / BLOCK** with rationale, required checks and a minimal incremental PR scope.
5. **Human decision:** request authorization before modifying sensitive resources, deploying or merging. A council verdict is advisory.

## Suggested response shape

- **Observed facts and unknowns** (with source/commit/PR when available).
- **Role findings** (compact; severity only when justified).
- **Disagreements and trade-offs.**
- **Chairman's verdict** and proposed implementation, tests, cost and rollback.
- **What remains to be approved.**

For routine changes, a short review is sufficient; do not impose six long essays on a one-line documentation fix.
