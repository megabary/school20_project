# Student profile and mastery countdown — design

Date: 2026-12-06. Module: `smart_school` 1.4.0 → 1.5.0. Roadmap phase 1 (foundation), first part.

## Intent

The student, and their teacher, should see where the student stands: how far each skill is
from mastery, which skills were mastered and when, and how many are left in their grade.

## Decisions taken with the user

- "Questions left" = the minimum number of right answers still needed to reach SmartScore
  100 from the current score (option 1). It grows after a mistake.
- The profile shows a dated record of the mastered skills and how many skills remain.

## Design

- `school.skill.progress.mastered_date` (Datetime): set the first time the score reaches
  100, kept afterwards (mastery is sticky), recomputed by `_replay_answers` after a review.
  The 1.5.0 migration fills it for skills mastered before, from the first answer whose
  `score_after` is 100.
- `school.skill.progress._right_answers_to_mastery()` → int: simulate right answers from the
  current score with the SmartScore steps (+10 / +7 / +4 / +2); 0 once mastered.
- Practice side panel: "Answered in this skill" (all-time count) and "Right answers left to
  mastery" (or "Mastered ✓").
- Student "My profile" screen, opened from the practice home: name, grade, class, points,
  streak; "mastered X of Y skills of your grade, Z left"; per subject a bar of mastered /
  total; the mastery record (date, skill, subject), newest first; skills in progress with
  their score and the countdown.
- Teacher: a "Profile" tab on the student form with the same counts and the mastery record
  (list of progress rows with mastered date).

## Non-goals (later parts of phase 1)

- Interests and learning style; skill map with prerequisites; age-only-bounds-content.

## Calls made by Claude

- "Skills of your grade" = active skills of the student's stage that have questions.
- The profile is a screen of the practice app, not a separate menu.
