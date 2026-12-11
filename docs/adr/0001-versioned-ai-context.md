# ADR 0001: GitHub-owned AI context with ChatGPT project instructions

**Date:** 2026-12-11
**Status:** Proposed (pending PR review and merge)

## Context

Chat history can be incomplete or inaccessible across sessions. A reusable repository context must be auditable, tool-agnostic and independently verifiable. Project-specific interaction preferences belong to the ChatGPT project rather than public, generic coding-agent instructions.

## Alternatives considered

1. **Chat history or ChatGPT project only:** convenient conversations, but weaker versioning and portability; attachments can become stale.
2. **GitHub repository only:** strong source control and agent portability, but cannot ensure ChatGPT starts with project-specific behavior or retains private interaction preferences.
3. **Hybrid (selected):** version technical context and decisions in GitHub; keep brief ChatGPT project instructions as a pointer, with optional manually refreshed source attachments.

## Decision

Propose a root `AGENTS.md`, focused context files under `docs/ai-context/`, and architecture decisions under `docs/adr/`. Treat live code, PRs and verification outcomes as authoritative over snapshots. Document the separate [ChatGPT setup](../ai-context/CHATGPT_PROJECT_SETUP.md).

## Consequences and safeguards

- Engineering context is portable, reviewable and useful to other agents.
- Maintainers must keep milestone snapshots accurate; do not duplicate large implementation docs.
- Public context excludes secrets, account identity and personal chat contents.
- ChatGPT project files are not assumed to synchronize automatically with GitHub.
- The LLM Council is a simulated review framework, not independent model consensus or a production approval gate.
- No AWS resources or new deployment permissions are introduced by this decision.
