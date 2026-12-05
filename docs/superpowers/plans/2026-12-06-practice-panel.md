# Practice Panel Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans. Steps use `- [ ]`.

**Goal:** Side panel in practice + saved answer duration (1.2.0).
**Architecture:** Optional `duration` argument on `submit_practice_answer`, stored on
`school.answer`, averaged on `school.skill.progress`; Owl panel in the existing practice action.
**Tech Stack:** Odoo 20, Owl 3. **Spec:** `docs/superpowers/specs/2026-12-06-practice-panel-design.md`

## Global Constraints
- Duration clamp [0, 600] s, int; missing/invalid → 0. Version `1.2.0`. All new strings in `ar.po`.
- Tests: `./run.sh -d school_test -u smart_school --test-tags /smart_school --http-port=8079`.

## Review Focus
1. `duration` sent as float/str/None/bool by a client: never crashes.
2. Timer paused while the tab is hidden (manual check).
3. Panel in RTL and narrow width (manual check).

### Task 1: Saved duration
**Files:** `models/school_answer.py`, `models/school_student.py`, `models/school_skill_progress.py`,
views for answers/progress; test `tests/test_school_practice.py`.
- [ ] Tests: `test_duration_saved` (submit with 12.4 → answer.duration 12), `test_duration_clamped`
  (−5→0, 9999→600, "x"→0, True→0, None→0, absent→0), `test_avg_duration` (two answers 10 and 20 →
  progress.avg_duration 15). Run: fail.
- [ ] Implement `_clean_duration(value) -> int` in `school_student.py`; field + avg compute
  (stored, `@api.depends` on `student_id`, `skill_id` is not enough: recompute in
  `_register_answer`-time by writing after the answer is created). Run: pass. Commit.

### Task 2: Panel (UI)
**Files:** `static/src/practice/school_practice.{js,xml,scss}`.
- [ ] Session state `{answered, elapsed, lastDelta}`; question timer; `visibilitychange` pause;
  send duration as third argument. Panel template; move SmartScore bar into it. Manual check in
  Chrome (school_test, stu0048): counts, timer, pause, ▲/▼, RTL, narrow. Commit.

### Task 3: Release
- [ ] Arabic terms (`odoo-bin i18n export`), guide, version 1.2.0, full tests, backup + update
  `school20`, merge to main.
