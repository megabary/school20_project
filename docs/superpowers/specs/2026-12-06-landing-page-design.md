# Public page of Smart School — design (short)

Date: 2026-12-06. Module `smart_school` 1.7.0 → 1.8.0.

- Intent: a simple promotional page about the system, its vision, mission and goals for the
  triangle student / teacher / guardian (user's request), with some "advertising" flair.
- Decided by the user: a public page inside Odoo (not a separate site), named «المدرسة الذكية».
- Built: `/smart-school` (auth public, readonly), Arabic by default, English with `?lang=en`;
  own HTML document (no website module, no asset bundle): `views/school_landing_templates.xml`,
  `controllers/landing.py`, `static/landing/landing.css`; live counts of subjects, skills and
  questions that have questions.
- Calls made by Claude: the copy (vision, mission, three goals per role, four mastery steps,
  question types); the exercise-book look (squared paper, red margin, ink blue, red-pen
  ticks; Tajawal from Odoo's bundled fonts); the long division writing itself in the hero is
  the only motion (off with reduced motion).
