# Charlie Study

Five Codex skills for building, updating, teaching from, and checking English-first, Chinese-assisted Markdown/Obsidian study material.

| Skill | Purpose |
| --- | --- |
| `$charlie-setup-vault` | Confirm a target path, then initialize a schoolwork vault |
| `$charlie-setup-module` | Register a module, English full name and Chinese aliases |
| `$charlie-update-module-files` | Import school originals, then update sourced teaching, assignment records and dates |
| `$teach-me-charlie` | Teach any topic in adaptive, step-by-step conversation |
| `$grill-me-charlie` | Check independent recall, reasoning, application and transfer |

Copy each complete folder under `skills/` to your Codex skill directory, for example `%USERPROFILE%\.agents\skills\`. Each bundle includes its own helpers/references; the development checkout is not needed at runtime. This project has not installed itself or modified user-level skills.

Example requests:

```text
Use $charlie-setup-vault to create a schoolwork vault at `./Study/Year3`.
Use $charlie-setup-module for ELEC362, Digital Electronics I, aliases 数字电路1 and 数电.
Use $charlie-update-module-files for ELEC362. Preview the import first; my Lecture 1a/1b files and shared examples are in `./Downloads/Lecture1`. If the same deck serves L2 and L3, declare L2 as primary and L3 as shared.
Use $teach-me-charlie to learn Karnaugh maps one step at a time.
Use $grill-me-charlie to test whether I can apply the same method under changed conditions.
```

The paths above are examples relative to the current working directory; replace them with paths appropriate for your setup.

The setup skill asks for confirmation of the actual vault path before writing. Your study vault is a separate directory from this skill repository. `CONTENT.md` is the entry; the single root `Todo.md` tracks tasks and assessments. School originals remain below `Sources/Original/`; AI assignment breakdowns go in `Assignments/An/`.

Python 3.9+ is needed for helpers. Optional extraction dependencies are listed in each bundle's `scripts/requirements-extract.txt`; available host readers may be used instead. No community Obsidian plugin is required. Input PDF/PPTX extraction does not perform OCR or recover all image equations. Codex does the actual reading/teaching and validation; copying sources is not a completed course.

`others` remains deferred. The teaching and mastery-checking skills are available as conversational skills; their interaction rules are documented in each bundle.

For development:

```text
python scripts/build_skills.py
python scripts/build_skills.py --check
python -m unittest discover -s tests -v
```

See [validation](docs/validation.md) for observed results and limits, and [third-party notices](THIRD_PARTY_NOTICES.md) for reused material.

Assignments without official originals are recorded conservatively with only their identifier, title and supplied short description; Charlie does not invent requirements or steps until the official file is imported.

`preview-import` is read-only and reports source IDs, shared lecture units, destinations, versions, unchanged files and warnings before `import-files` writes anything.
