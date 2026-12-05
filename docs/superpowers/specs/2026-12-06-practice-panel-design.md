# Practice side panel and answer duration — short design

Date: 2026-12-06. Module `smart_school` 1.1.0 → 1.2.0. Approved by the user in chat.

**Intent.** During practice the student sees, beside the question (IXL-like idea, own
design): questions answered this session, time elapsed, SmartScore. The time spent on each
answer is also saved, so teachers see it now and the planned assessment engine can use it.

**Goals.** Side panel; `school.answer.duration` (seconds); teacher sees duration per answer and
average duration per skill progress. **Non-goals.** Server-side timing; reports beyond the
two columns. **Anti-goals.** Old clients breaking; time counted while the tab is hidden.

**Approaches.** (1) Browser measures from question shown to submit, server clamps 0–600 s —
chosen. (2) Server stores serve time and subtracts — tamper-proof but mixes up with two tabs,
not worth it for children's practice.

**Design.**
- `school.answer.duration` Integer (seconds, readonly, `aggregator='avg'`).
- `submit_practice_answer(question_id, answer, duration=None)`: `duration` optional; not a
  number → 0; clamped to [0, 600]; rounded to int.
- `school.skill.progress.avg_duration` Float: stored, recomputed when answers are registered
  (average of the student's answers on the skill), shown in progress list/form.
- Answers list: "Duration (s)" column.
- Panel: questions answered this session (client counter), elapsed time mm:ss (client timer
  started on entering the skill, paused while `document.hidden`), SmartScore with ▲/▼ after
  each answer. The SmartScore bar above the question moves into the panel. RTL: panel at the
  start side (right in Arabic); narrow screens: a bar above the question.
- Per-question timer: starts when the question is displayed, paused while hidden, sent with
  the answer.
- Arabic terms; Python tests: duration stored, clamped (−5 → 0, 9999 → 600, "x" → 0), absent
  → 0, avg_duration.
- Release: tests on `school_test`, backup `school20`, update it, merge to main.

**Calls made by Claude.** 600 s cap; pausing while hidden; session counters reset when the
student leaves the skill.
