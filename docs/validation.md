# Validation notes

Run these checks from the project root:

```text
python scripts/build_skills.py --check
python -m unittest discover -s tests -v
```

The test suite uses temporary vaults and verifies the first-stage invariants: exact path confirmation, safe retry behavior, module identity and processing-only aliases, lecture 1a/1b grouping, preservation of school originals, separation of assignment originals from AI records, the single root `Todo.md`, assessment date handling, finished-module warnings, source revisions, protected personal notes, link checks, and self-contained installed bundles.

The optional PDF and PPTX extraction tests run when `pypdf` and `python-pptx` are installed. Their absence does not invalidate the core vault tests; the update skill must report reader limitations and keep the original file for visual inspection. Structural checks do not prove source fidelity, mathematical correctness, Mermaid rendering, or learner mastery.

## Conversational skill review

The `teach-me-charlie` and `grill-me-charlie` bundles are self-contained Markdown instruction packages. Review their `SKILL.md` and `references/interaction-rules.md` together. Their required behavior includes active attempts, adaptive feedback, no pre-answer leakage in Grill, explicit hint/reveal state, scoped evidence labels, English-first Chinese-assisted notes, and explicit-save-only persistence.
