# ADR 0001: Versioned AI context

Date: 2026-12-11
Status: Proposed (pending PR review)

## Context
Chat history may be incomplete across sessions. Engineering decisions and current state need portable, reviewable context.

## Options
Rely on chat history; maintain external prompt copies only; or version concise context alongside source code.

## Decision
Propose repository-owned Markdown context, a root AGENTS.md entrypoint and ADRs. ChatGPT attachments may mirror these files manually. Keep code and verified CI authoritative.

## Consequences
Improves portability and reviewability without AWS changes. Requires maintenance and freshness checks. Public files must exclude secrets and private information. The council remains simulated and cannot authorize deployment.
