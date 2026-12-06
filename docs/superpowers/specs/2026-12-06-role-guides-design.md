# Role guides (student, teacher, guardian) — design (short)

Date: 2026-12-06. Module `smart_school` 1.8.0 → 1.9.0.

- Intent (user, 2026-12-06): three in-system guides, one per role, "to keep all the work".
- Built: static Arabic pages `static/guides/{student,teacher,guardian}.html` sharing
  `guide.css` (the exercise-book look of /smart-school), with real screenshots in
  `static/guides/img/` taken from the test database (throwaway names).
- Access: menu «دليل الاستخدام» becomes a parent; students see the student guide, teachers
  the teacher guide, the guardian guide (to hand to parents) and the full reference
  (`static/description/index.html`, unchanged role: complete reference). Guardians get a
  «دليل ولي الأمر» button on /my/children.
- Calls made by Claude: content and order of each guide; Arabic only (like the existing
  reference); static files (public, no login needed) rather than Odoo views.
