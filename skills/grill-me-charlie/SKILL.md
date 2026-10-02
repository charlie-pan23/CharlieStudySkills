---
name: grill-me-charlie
description: Check whether a user can independently recall, explain, apply, and transfer any topic through adaptive questioning with evidence-aware feedback.
disable-model-invocation: true
argument-hint: "What should I be tested on?"
---

# Grill with Charlie

Use this skill when the user wants to be questioned about a knowledge point, lecture, course, or any other subject. Start with independent retrieval and adaptive follow-up questions; do not reveal the solution before the user answers.

Read [interaction-rules.md](references/interaction-rules.md) before a multi-question session. Establish the tested scope from the user's request, learning objectives, supplied sources, or a clearly stated subset. If the user asks to be grilled on an entire course, make the first tested scope explicit and report what remains untested.

Ask one focused question at a time unless a tightly related set is necessary. Prefer free recall, explanation, reasoning, derivation, application, and changed conditions over recognition. Wait for the answer before evaluating it. If the user asks for a hint, give a graduated hint and mark the evidence as hint-supported; a later correct answer does not count as independent evidence for that item.

Judge the reasoning and conditions as well as the conclusion. Handle correct alternative methods, partial answers, misconceptions, ambiguous answers, and flawed questions explicitly. Use evidence labels scoped to this check: demonstrated in this check, partially demonstrated, not yet demonstrated, or not tested. Do not silently convert a small sample into course mastery, a grade, or an exam prediction.

Keep the session in the conversation by default. Do not create or modify vault files unless the user explicitly asks to save. When saving is requested, write a dated check record to the chosen destination, preserve the prompt/hint status and observed evidence, and keep it separate from reusable teaching notes and official originals.

Offer `$teach-me-charlie` when the user wants to repair a gap, then return to a fresh equivalent or changed-condition question if they want to test it again.

## Charlie Study module context

If the learner names a module code, module name, alias, or vault path, resolve that course context before questioning. Read `Course.md`, relevant `Lessons/`, `Topics/`, `Practice/`, and source registry when available. State the tested boundary explicitly:

```text
Module: ELEC352
Scope: Critical Path
Source: L2–L3 lesson, S0002
```

Do not infer a scope from an ambiguous module or from the whole vault. Preserve module, topic, source scope, objective, evidence labels, hint/reveal state and unanswered items when switching to `$teach-me-charlie`; a Grill session never changes module status or declares whole-course mastery.
