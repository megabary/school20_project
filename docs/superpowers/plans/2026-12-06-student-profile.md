# Student Profile Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** mastery countdown in practice, a student "My profile" screen and a teacher profile tab (smart_school 1.5.0).
**Spec:** `docs/superpowers/specs/2026-12-06-student-profile-design.md`

## Review Focus
- A sticky-mastered skill whose score fell below 100: countdown 0, shown as mastered.
- Accepting a reviewed answer that brings mastery: mastered_date set by `_replay_answers`.
- Migration on skills mastered before 1.5.0: date = first answer with score_after 100.
- A student without stage/class: profile still renders (counts 0).

### Task 1: Model
- `mastered_date` on progress, set on first mastery in `_register_answer` and `_replay_answers`; `_right_answers_to_mastery()`.
- Student `get_practice_profile()` → `{student, total, mastered, left, subjects: [{name, icon, color, total, mastered}], record: [{date, code, name, subject}], in_progress: [{code, name, score, left}]}`; `get_practice_question` result's progress gets `answer_count` and `to_mastery`.
- Tests first (test_school_profile.py): countdown values (0→16, 89→? , mastered→0), date set once and kept, replay sets it, profile counts/record, no stage.
### Task 2: Migration 1.5.0 backfill + test of the helper.
### Task 3: UI: panel lines, profile screen (practice app), teacher tab; browser check.
### Task 4: Guide, translations, suite, fresh install.
