# Source-grounded bilingual teaching

This workflow adapts teaching and verification ideas from stem-study-vault; see the bundled upstream license. It governs file-update output, not the future interactive teach/grill skills.

## Read and account for the source

Use source IDs and physical page/slide positions from extraction records, independently checking the actual visual page. Extraction is only a reading aid. A formula image, table relation or sub-question that was not inspected remains unresolved. For each source section record the concept, condition, derivation, informative figure/table, worked example or exercise and its exact teaching destination. Explain exclusions and duplicate relationships. A matching heading or a valid link is not evidence of teaching coverage.

Use `Maintenance/Coverage.md` with columns: item ID; source version and locator; content obligation; prerequisites; destination section/block; state/evidence. Use `Questions.md` for stable original question/subpart identity, prerequisites, training purpose, destination, answer provenance and state. Several links to the same question do not create several questions.

## Teach in Markdown

Use connected English paragraphs, define notation, and supply Chinese explanations or translations at important concepts. Keep English terminology consistent. Supply the reasons for choosing a model and the non-obvious steps of derivations, including assumptions and exceptional cases. Preserve the supplied course's substantive difficulty and bridge missing prerequisites at the point of use. Do not compress a full lecture into headings plus a formula list.

Separate `Lessons` (a usable learning sequence) from `Topics` (the lecture's conceptual connections and revision route). A Topic can link to several Lessons and shared sources. Keep data, units, initial conditions and necessary diagrams beside the passage or question that uses them. Use `$...$` / `$$...$$` math rather than code formatting for formulas.

For useful source figures, inspect then copy/crop to Assets while retaining readable labels and citing the original page. Interpret the visual beside it. Use Mermaid for a concept map, dependency, process or decision flow when it clarifies relationships. Add a plain-language explanation, verify the arrows/labels, and check the result in the actual available renderer. No diagram quota. Do not claim an unchecked sketch proves the mathematics.

## Connect practice to teaching

Reuse supplied questions first; label authored/modified questions. Build increasing independence through a worked example, supported attempt, independent reasoning and changed conditions when appropriate. Explain missing prerequisites before using them. A later problem should contain its own required inputs, so one earlier arithmetic error cannot block everything.

Keep hints and complete solutions separately folded:

```markdown
### Practice — S0001-Q2
Question, givens and provenance.
^q-s0001-q2

> [!hint]- Hint
> One useful first step.

> [!success]- Solution — authored reasoning
> Explain the method, steps, result and independent check.
```

Distinguish official final answers from authored reasoning. Ask which past papers should remain unseen before distributing their questions; when unclear, hold potential mock papers back while working on other sources. Reserve papers may remain at the Original root, without a dedicated exam directory. Do not reveal their question text, solutions or revealing topic breakdowns in ordinary learning notes.

## Verify and preserve

Read each changed source against its actual destination. Recompute important answers through substitution, units, limiting cases, a second method or numerical checks. Recheck incoming links and personal-note hashes. Correct generated pages or add supplements when necessary; preserve original sources and user-written text.

Source tools do not recover diagram content, establish correctness, grade learning, or fully validate Markdown links and Obsidian rendering. Report the actual checks and limits. Record mastery only from the user's real work or reported feedback; file counts, opened solutions and finished module status are not mastery evidence.
