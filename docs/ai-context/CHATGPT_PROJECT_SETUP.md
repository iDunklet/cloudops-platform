# Connect this repository to a ChatGPT project

Use a **hybrid setup**: GitHub contains reviewable engineering rules and live technical evidence; ChatGPT project instructions govern how the assistant interacts with the maintainer. A project attachment is a **snapshot**, not automatic GitHub synchronization.

## Configure

1. Open the **CloudOps Platform** project in ChatGPT, choose the project menu (`•••`) and open **Project settings**.
2. In **Instructions**, use a short pointer such as:

   > Act as an AWS DevOps mentor for `iDunklet/cloudops-platform` (`eu-north-1`). Before substantial engineering work, read the current repository `AGENTS.md` and `docs/ai-context/README.md`, inspect relevant source and PR/CI state, and follow the council protocol on request. Do not rely on outdated chat or attached snapshots. Ask for explicit approval before deploying, merging or changing cloud/account settings. Follow the communication preferences configured in this project.

3. When available, add a **GitHub app link** or a project source pointing to the repository. Alternatively upload only stable reference files (for example `AGENTS.md` and `LLM_COUNCIL.md`); manually refresh them after changes.
4. Keep language preferences, response style and any personal/private project context in the **ChatGPT project**, not in this public repository.
5. In a new conversation, ask: **"Read the latest CloudOps AGENTS.md and AI context; verify open PRs and summarize the next step."**

## Failure mode to avoid

An uploaded `CURRENT_STATE.md` or `HANDOFF.md` can become stale as soon as a PR merges. The assistant must fetch current GitHub information whenever access exists and clearly say when it cannot. Uploaded context must never be treated as permission to perform external actions.
