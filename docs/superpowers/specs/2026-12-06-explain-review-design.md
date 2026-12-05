# "Explain why" questions, teacher review, pending points, training guide — design

Date: 2026-12-06. `smart_school` 1.2.0 → 1.3.0. Decisions taken with the user in chat.

## Intent
Social studies exams ask "علل / بمَ تفسر": answers are sentences. They are graded at once by
keywords, and what the keywords reject goes to the teacher, who can accept it. The student
sees the points waiting for the teacher ("pending points"), which pushes teachers to review.
The user also wants a full training guide explaining every feature (they had not noticed the
SmartScore), reachable from the app, and the module must install and run on a fresh database.

## Decided with the user
- Hybrid grading: keywords now, teacher review of rejected answers.
- A rejected answer counts wrong now (SmartScore drops); if the teacher accepts it the
  SmartScore of that skill is recomputed from the history as if it had been right.
- Pending points: each rejected explain answer puts +10 (XP of a right answer) as pending;
  accepted → added to the points (+ mastery bonus if the recomputation masters the skill);
  rejected → lost. Shown beside the points and in the side panel. Teachers see how many
  answers wait for them.
- Training guide covering all features; installable module.

## Design
- `question_type` `explain` ("Explained Answer"); `model_answer` (Text, shown after
  answering); `idea_ids` → `school.question.idea` (`sequence`, `name`, `keywords` "a|b|c").
  Constraint: explain needs a model answer and at least one idea with keywords.
- Right when every idea is found; an idea is found when one of its keywords, normalised with
  `normalize_answer`, is a substring of the normalised answer.
- Submit result adds `ideas: [{name, found}]`, `model_answer`, `review_state`.
- `school.answer.review_state`: False | pending | accepted | rejected; `review_seen` Boolean.
  Rejected explain answers are `pending`.
- `action_review_accept` / `action_review_reject` on answers (teacher group checked, then
  sudo): accept marks the answer right, replays the skill's SmartScore over its answers in
  order (`school.skill.progress._replay_answers`, updating `score_after`), gives the points
  (+ mastery bonus if newly mastered). Reject just closes it.
- Student: `pending_xp`, `pending_count` (computed); home returns review news (accepted /
  rejected not yet seen, points won) once, then marks them seen.
- Teacher: menu Results → Waiting for Review (list with Accept / Reject buttons, model
  answer, found ideas); class form smart button with the pending count.
- Sample skill S.3 "Explain why" / "علّل" (Social Studies, Grade 5), 6 questions; created on
  install and by the 1.3.0 migration when missing.
- Training guide: one Arabic HTML page `static/description/index.html` (also the Apps page),
  opened by a Smart School → Guide menu; `doc/user_guide.md` points to it. Covers roles,
  setup, all question types, SmartScore (table of steps), difficulty, points, streak,
  mastery, panel, durations, maps, explain + review + pending points, results, sound, FAQ.
- Installability: install from scratch on a new database with tests (`-i ... --test-tags`).

## Calls made by Claude
All ideas required (no partial credit); substring match; replay rather than approximate
bump; menu shows the list (Odoo menus have no counters), counts on the class smart button and
in the list; HTML guide as the single source.
