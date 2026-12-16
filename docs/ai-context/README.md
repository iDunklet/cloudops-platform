# AI context: start here

This directory stores portable **engineering context**, not automatic or guaranteed chat memory. [`AGENTS.md`](../../AGENTS.md) is the repository-wide entry point.

## Read order

1. [Project context](PROJECT_CONTEXT.md) — stable purpose, technology and source links.
2. [Engineering rules](ENGINEERING_RULES.md) — safety, code and validation standards.
3. [Current state](CURRENT_STATE.md) — **dated snapshot only**; independently verify its claims.
4. [Roadmap](ROADMAP.md) — near-term priorities; use the [root roadmap](../../README.md#roadmap) for the broad plan.
5. [Handoff](HANDOFF.md) — last checkpoint and a reusable handoff format.
6. [LLM Council](LLM_COUNCIL.md) — optional structured multi-perspective review.
7. [Architecture decisions](../adr/README.md) — reasons for consequential design choices.

For the first real AWS session, also read the current dated
[AWS readiness checklist](../aws-readiness.md) and proposed
[solo-maintainer approval ADR](../adr/0003-solo-maintainer-dev-approval.md).
These supplement the historical snapshots; neither proves live deployment
or authorizes AWS changes.

## Source-of-truth hierarchy

For implementation and deployment claims: **live repository source, PR state and observed CI/AWS evidence** > dated documentation snapshots > conversational history or model recollection. A passing test proves only what it covers; passing CI is not proof of deployment. When sources disagree, state the conflict and investigate before recommending changes.

## Maintenance protocol

- **At task start:** check default branch, selected working branch, open relevant PRs, CI and exact implementation. Avoid treating this folder as proof that a feature is merged.
- **During review:** classify changes as *proposed*, *merged*, *validated*, *configured* or *deployed*; do not collapse these into one status.
- **With significant PRs:** update only affected files and ADRs, including verified evidence and blockers. Do not edit every Markdown file just to record a session.
- **On handoff:** update [HANDOFF.md](HANDOFF.md) for milestones/ownership changes; keep per-chat scratch notes outside Git.
- **Before merge:** ensure links resolve, no secrets or personal details are present, and no documentation describes a proposed feature as live.

## ChatGPT integration

Use [ChatGPT project setup](CHATGPT_PROJECT_SETUP.md) for a minimal project-specific instruction. The repository is canonical; attached/project files may be stale, so do **not** rely on an uploaded snapshot in place of checking GitHub. No automatic synchronization is assumed.
