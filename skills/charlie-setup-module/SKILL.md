---
name: charlie-setup-module
description: Add a schoolwork module to an existing Charlie Study vault, collecting its code, English full name and Chinese aliases. Use for setting up a course; resolve existing modules instead of duplicating them.
---

# Set up a module

Read [vault-contract.md](references/vault-contract.md). Establish the target vault from context or ask when several could fit. Read its `CONTENT.md` and existing module instructions/preferences before acting.

1. Obtain the complete module code, English full name and at least one Chinese name/abbreviation. If the request is only `ELEC221`, ask for the full English name and Chinese abbreviation together. Reuse supplied values. Codes are uppercase letters plus digits; capitalize the first letter of each English name word while preserving acronyms and Roman numerals.
2. Resolve the requested identity against existing modules. Full code/name can identify any lifecycle state; all aliases, including numeric suffixes and Chinese abbreviations, match only processing modules. If several fit, ask which complete code the user means. If the module already exists, show its Course entry and offer the update-files action; do not initialize it again. Another academic year using the same code requires a different vault in v1.
3. Run `add-module`. It creates the module shell and registers it as processing with an unassessed summary. Numbered lecture/assignment source folders are created when material is imported, not to invent a syllabus or unreleased assignments.
4. Record any known learner goals/prerequisites in `Learning profile.md` without fabricating proficiency. Explain the initial next action in `Course.md`; preserve user-authored notes.
5. Run `check`, return the module Course link and ask for materials only if they are not already available. If materials were supplied in the same request, continue with the update-files workflow rather than requiring another user command.

Do not infer status=finished from a completed page. Lifecycle changes require a user request; `set-status` updates the central registry. Teaching interactions and mastery interviews are separate later capabilities.
