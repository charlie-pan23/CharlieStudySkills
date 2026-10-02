# Charlie Study development

The product requirements are summarized in `docs/architecture.md`; use task-specific requirements supplied by the user for changes beyond that scope.
Read `docs/architecture.md` before changing stored vault data or command boundaries.

Edit the canonical helpers in `shared/`, then run `python scripts/build_skills.py`.
Bundled copies inside each skill are generated; `python scripts/build_skills.py --check` detects drift.
Keep each installed skill self-contained. No runtime path may depend on this checkout or the reference repository.

Reference projects supplied for comparison are read-only unless the user explicitly asks to modify them.
Retain upstream notices for adapted/copied material. Run meaningful tests against temporary vaults.
The teaching and mastery-interview skills are implemented as standalone conversational bundles; keep their interaction rules in their own references.

