# Charlie Study development

The product specification is `D:/AgentNotes/StudySkillsDev/.scratch/charlie-study/skill-design/spec.md`.
Read `docs/architecture.md` before changing stored vault data or command boundaries.

Edit the canonical helpers in `shared/`, then run `python scripts/build_skills.py`.
Bundled copies inside each skill are generated; `python scripts/build_skills.py --check` detects drift.
Keep each installed skill self-contained. No runtime path may depend on this checkout or the reference repository.

The reference repository at `D:/ProgramProject_Hub/stem-study-vault` is read-only for this work.
Retain upstream notices for adapted/copied material. Run meaningful tests against temporary vaults.
The teaching and mastery-interview skills are implemented as standalone conversational bundles; keep their interaction rules in their own references.

