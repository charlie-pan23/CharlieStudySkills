# Charlie Study vault contract — version 1

Read this before operating on a Charlie Study vault. Commands below refer to `scripts/charlie_tools.py` inside the currently loaded skill; locate that absolute path rather than assuming the shell's current directory. Use an available Python 3.9+ interpreter. Python file helpers never execute course programs.

## Entry files and authority

- `CONTENT.md` is the canonical module registry. Its managed Markdown table stores Code, Module name, Aliases (JSON string array), Status, Knowledge summarize and Folder. Preserve its column names and managed markers. Helpers preserve prose outside the managed region. Folder is the lowercase full code. No duplicate code is allowed within one vault; another academic year with the same code needs a separate vault in version 1.
- `Todo.md` at vault root is the only Todo file. It is authoritative for recorded deadlines and task completion. Each assessment uses a stable block ID and records `Date status`, `Source status`, and optional `Description`, `Platform`, and `Last verified` metadata. `Course.md` lists assessments through those links, without duplicating deadlines. Unknown dates stay `unknown`; explicit times require an evidenced UTC offset. A date-only notice remains date-only. `Source status: official` must point to an existing file below this module's `Sources/Original/`; `Source status: not-provided` is allowed for a user-supplied minimal assessment record.
- `Course.md` is the module's learning route and assessment overview. Preserve user prose outside its managed blocks. Generated content status and module lifecycle status do not represent student mastery.
- `Learning profile.md` records goals, prerequisites and teaching preferences. English is the primary note language; explain/translate important concepts in Chinese. Conversation follows the user's language.

## Identity and status

Full code matching is case-insensitive; a full English name may also identify a module. Numeric suffixes and recorded Chinese aliases match only `processing` modules, and require exactly one match. Do not guess an alias by semantic similarity when multiple modules fit. Ask for missing/full identity if no unique match exists. Store newly agreed Chinese aliases explicitly rather than relying on conversation memory.

The full code can resolve `finished` modules. Attempting to import new materials for one returns exit code 3 and `[WARNING] ...`. Show that warning to the user and await instructions. Never reactivate it automatically. Use `set-status` only when the user explicitly requests a lifecycle change.

## Layout

Each lowercase-code folder has `Course.md`, `Learning profile.md`, `Lessons/`, `Topics/`, `Practice/`, `Personal/`, `Assets/`, `Assignments/`, `Sources/Original/`, `Sources/Extracted/`, and `Maintenance/`.

Originals go only below `Sources/Original/`:

| Material | Path within Original |
| --- | --- |
| Lecture slides and shared example files | `LectureSlides/L1/`, `L2/`, … |
| Official assignment briefs and attachments | `Assignments/A1/`, `A2/`, … |
| Tutorial / lab | `Tutorials/T1/` / `Labs/Lab1/`, lazily created |
| Reading / formula sheet / notice / unclassified | `Readings/`, `FormulaSheets/`, `Notices/`, `Other/`, lazily created |
| Exam / quiz original | Directly in `Sources/Original/`; no dedicated directory |

Lecture 1a/1b and their shared programs stay under L1, with one topic grouping for that lecture. A lesson is a teaching unit, not an extracted source file. Released assignment A1 receives an AI-owned `Assignments/A1/Overview.md` outside Original for requirements and step explanations; checkboxes and deadlines live only in root Todo. If no official assignment file has been imported under `Sources/Original/Assignments/A1/`, record only its identifier, title, and a short user-provided description; use `Source status: not-provided`, do not create an Overview, and do not infer deliverables, rubric, constraints, or steps. Unreleased assignments can be listed as expected assessments, but receive no numbered source folder until material exists. Preserve original file names unless their characters break Obsidian links; request/choose a clear safe copy name and record the original name when needed.

## Source versions and generated files

`Maintenance/source-registry.json` is auxiliary bookkeeping for stable source IDs, hashes and revisions; study notes remain Markdown. `Maintenance/Sources.md` and the marked portion of `Progress.md` are derived from it. Put personal comments beside these generated records, not inside generated content.

Imports copy bytes without executing them. A changed same-named source becomes `.v2`, `.v3`, etc.; previous originals remain. Identical retries are idempotent. A renamed byte-identical file within the same group keeps its source identity. Avoid modifying registered originals in place: the helper detects a hash mismatch and stops. New unregistered files already placed in the canonical Original group may be registered in place. External input directories must not contain the vault.

PDF/PPTX extraction is optional (`pypdf`, `python-pptx`), preserves physical page/slide positions and does no OCR or reliable image/formula recovery. Text/code is read without executing it. Inspect images, tables, equations and scans with available readers. Unsupported or unextractable files stay visible as `needs-reader`; copied is not read, and read is not taught.

Write meaningful review records under `Maintenance/`, map every source item to the actual teaching passage, and then use `complete-review`. This records the agent's attestation; it is not a semantic proof. A pending/difficult item remains pending rather than being silently omitted.

## Helper commands

```text
python <skill>/scripts/charlie_tools.py init-vault --vault <absolute-path> --confirmed-path <same-user-confirmed-path> --mode schoolwork
python <skill>/scripts/charlie_tools.py add-module --vault <vault> --code ELEC362 --name "Digital Electronics I" --alias "数字电路1" --alias "数电"
python <skill>/scripts/charlie_tools.py resolve --vault <vault> --module 362
python <skill>/scripts/charlie_tools.py import-files --vault <vault> --module ELEC362 --source <file-or-folder> --kind lecture --unit L1
python <skill>/scripts/charlie_tools.py set-summary --vault <vault> --module ELEC362 --value "Evidence-based English summary with key Chinese terminology."
python <skill>/scripts/charlie_tools.py preview-import --vault <vault> --module ELEC362 --source <directory-or-file> --kind lecture --unit L2 --shared-unit L3
python <skill>/scripts/charlie_tools.py import-files --vault <vault> --module ELEC362 --source <directory-or-file> --kind lecture --unit L2 --shared-unit L3
python <skill>/scripts/charlie_tools.py record-assessment --vault <vault> --module ELEC362 --input <temporary-json-file>
python <skill>/scripts/charlie_tools.py complete-review --vault <vault> --module ELEC362 --source-id S0001 --report elec362/Maintenance/Review-01.md
python <skill>/scripts/charlie_tools.py check --vault <vault>
```

For explicit lifecycle changes: `set-status --vault <vault> --module ELEC362 --value finished` (or `processing`). No automatic transition derives from a deadline, completed task or generated note.

Assessment JSON example (replace every datum from actual materials):

```json
{"id":"a1-submission","kind":"assignment","title":"ELEC362 A1 submission","due":"2026-11-10T17:00:00+00:00","source":"elec362/Sources/Original/Assignments/A1/brief.md#Submission","source_status":"official","description":"Submission brief","date_status":"confirmed","steps":[{"id":"plan","title":"Outline the required design and evidence"},{"id":"check","title":"Check all deliverables against the rubric"}]}
```

Keep IDs stable on updates. Existing completion marks and task text are preserved; new task IDs append. To revise/remove an existing task, edit its root Todo line deliberately, retaining the block ID and recording the reason. Set `due` to `null` if unknown. Course links point to the root event block, so a revised date does not need a second copy.

For scoped protection use the bundled read-only helpers `source_tools.py snapshot --source <protected-directory> --output <new-json-outside-tree>` and `compare --source <same-directory> --snapshot <json>`. Hash snapshots detect changes; they are not recoverable backups.

Exit codes: 0 success, 1 structural errors, 2 invalid/failed operation, 3 finished-module warning. The schema uses managed blocks; preserve markers. Concurrent mutations are refused by a vault lock. If interrupted, inspect any lock and unregistered copied files before retrying; never remove a lock held by another active writer.

## Completion and limitations

Check changed links, original hashes, unique Todo, and source coverage. Independently recompute important answers and inspect representative formulas/images/Mermaid/callouts in an available Obsidian or identified fallback renderer. The helper check validates wiki targets and source bytes; it does not certify teaching, formulas or rendered appearance. Never claim a rendered check from regex/parser results.
