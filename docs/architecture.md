# First-stage implementation decisions

Product requirements and implementation boundaries are summarized in this document and the skill references under `skills/`.

The repository contains three standalone skill bundles. `shared/charlie_tools.py` is the canonical implementation; `scripts/build_skills.py` places identical copies, the source helper/license and vault contract inside each skill. This avoids an installed skill depending on an uninstalled sibling or an absolute development path. Generated bundles are checked for drift.

Stored study content is Markdown. `CONTENT.md` holds canonical identity in a readable managed table. A lowercase full code is the stable module folder; duplicate codes in one vault are refused (a second academic year can use another vault). Alias lookup only considers processing modules. Exact full codes and full English names can select finished modules; new material causes a warning and no import.

Root `Todo.md` owns dates/completion. Each assessment and task has a stable block ID; Course holds links to the event. Changing a date preserves checkbox completion and custom task text. Source authority is an evidenced original; date-only and unknown notices remain date-only/unknown. Timed dates require an offset. No guessed calendar or autonomous scheduler is introduced.

`Maintenance/source-registry.json` is auxiliary tool state, with a generated Markdown Sources view. Identity is stable across revisions and byte-identical renames in a material group. Originals are immutable after registration; revised copies get a version suffix. Registering a new file already in the canonical original group is supported, while an overwritten registered original is reported instead of pretending its old bytes are recoverable.

Mutation helpers use a per-vault lock and atomic replacement of generated individual files. Import collisions are checked before copying; multiple-file operations are not a database transaction. An interrupted import may leave unregistered original copies, which an identical retry can adopt. Do not run simultaneous writers or delete another process's lock. Personal preservation is an agent workflow with scoped hash snapshots, not backup recovery.

Creation helpers produce navigation and metadata. The update skill performs substantive reading/teaching and records source coverage. `complete-review` stores an agent attestation, not an automatic semantic check. Optional PDF/PPTX readers are not installed automatically. User supplied programs are copied/read and never executed.

The five named skills now include two standalone conversational bundles: `teach-me-charlie` builds understanding through small goals, explanation, active attempts and feedback; `grill-me-charlie` gathers independent evidence through adaptive questioning. They do not require a vault and do not write files by default. Explicit save requests produce dated Markdown records in a user-selected destination, separating teaching notes, learner evidence and check evidence. Grill evidence is scoped to the current check and never silently changes module status or creates a timeless mastery claim. A hint or revealed answer is preserved as part of the evidence state. `others` remains a visible choice and returns unsupported without creating a vault.



## Shared lecture groups and import preview

Lecture imports may declare a primary unit and additional shared units, such as `L2` + `L3`. The primary unit remains the canonical storage directory, while `Maintenance/source-registry.json` stores the shared membership and `Maintenance/Sources.md` renders it. Re-importing the same official file from another member of the declared group reuses the existing source identity.

`preview-import` runs the same source collection, hash, identity, path-collision and version planning as `import-files` without writing originals, extracted files, registry state, derived notes or assignment overviews. This makes the planned destination and warnings reviewable before mutation.

Assessments store dates and provenance in the root Todo event block. Official assessment sources must exist under `Sources/Original/`; an assignment without such a file is intentionally minimal and cannot receive inferred requirements or steps.

Teach and Grill accept a Charlie module context. They announce the module, topic boundary and source scope, preserve that context across handoff, and keep learning evidence separate from reusable notes and official originals.
