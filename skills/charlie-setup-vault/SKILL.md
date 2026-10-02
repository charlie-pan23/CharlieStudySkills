---
name: charlie-setup-vault
description: Initialize a new Charlie Study Markdown/Obsidian knowledge base after the user confirms its path. Ask schoolwork or others; schoolwork is implemented. Use for a new vault, not adding a module or importing course files.
---

# Set up a Charlie Study vault

Read [vault-contract.md](references/vault-contract.md) for the stored format and bundled helper.

1. Establish whether the user wants `schoolwork` or `others`; reuse an explicit choice in the current request/session. Keep this choice visible even though only schoolwork is implemented. For others, explain that it is not supported yet and stop without creating a vault.
2. Obtain the intended vault directory. Resolve it to an absolute path and show the exact path and the two entry notes (`CONTENT.md`, `Todo.md`). **Wait for the user to confirm that final path before writing.** An already explicit confirmation of this exact path in the session is sufficient; ordinary mention of a desired path alone is not confirmation. Do not confuse the skill source-code repository with the user's learning vault.
3. Inspect the confirmed destination. Use a new or empty directory. If it contains user files, preserve them and explain that v1 initialization cannot merge an existing vault; ask for another destination. Never empty a directory to make initialization succeed.
4. Run `init-vault` with the confirmed path. The `--confirmed-path` argument records the prior human confirmation; it does not create that confirmation.
5. Run `check`. Deliver a link to `CONTENT.md` and the next action: `$charlie-setup-module` with a module code or name. The initialized vault contains no lessons and makes no claim of subject coverage.

Use English-first notes with Chinese explanations of important concepts. Keep the interaction in the user's preferred language. No Obsidian community plugin is required.
