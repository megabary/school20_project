# Guardian account (portal) — design

Date: 2026-12-06. Module: `smart_school` 1.5.0 → 1.6.0.

## Intent

A guardian (ولي الأمر) logs in and sees, read only, how each of their children who study at
the school is doing, so they can follow and encourage them at home.

## Decisions taken with the user

- The guardian uses the Odoo portal ("My account", `/my`): free portal user, phone friendly.
- Guides (next step) will be three in-system guides: teacher, student, guardian.

## Design

- Depend on `portal`.
- `school.student.guardian_ids` (Many2many `res.partner`, "Guardians"). Siblings share the
  same guardian partner. The existing `guardian_name` / `guardian_phone` texts stay.
- Student form: "Create guardian account" button (teacher): creates a partner from
  `guardian_name` / `guardian_phone` (or reuses the first guardian if one is linked), and a
  portal user with a login from a new sequence (`PAR0001`, lowered like students), then
  opens the user form to set the password, as for students. Adding a sibling = choosing the
  existing guardian in `guardian_ids`.
- Access: `ir.access` read on `school.student` for `base.group_portal`, domain
  `[('guardian_ids', 'in', user.partner_id.ids)]`. Nothing else is opened to portal users:
  the controllers check access on the student, then build the page data with `sudo()`.
- Portal: a `portal.entry` "My children" (counter `school_children_count`) on `/my`;
  `/my/children`: one card per child (name, grade, class, points, mastered X of Y);
  `/my/children/<id>`: the same data as the student's "My profile" (refactored into
  `school.student._profile_data()`), plus the last practice day. A child that is not theirs
  gives 404.
- Arabic, RTL; strings translated.

## Non-goals

- Notifications to the guardian (email/WhatsApp when a skill is mastered): later.
- Guardians answering, messaging teachers, or editing anything.
- Self sign-up of guardians.

## Calls made by Claude

- Login `par0001`-style, password set by the school like students.
- Guardians are `res.partner` records (Odoo contacts), not a new model.
