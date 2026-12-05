# Map labelling question ("label the map") — design

Date: 2026-12-06. Module: `smart_school` (Odoo 20, `ai_school_project/smart_school`), 1.0.0 → 1.1.0.

## Intent

The school wants a social studies curriculum (الدراسات الاجتماعية) with questions that go
beyond text: the student gets a blank map, for example of the Arab world, and drags names
(Nile, Atlas Mountains, Red Sea, ...) onto the spots where they belong. This tests what the
student knows about the relief, seas, mountains and rivers in the most direct way.

The user asked for two map activities and chose the order:

- **(ب) label the map** — this document: name cards dragged onto numbered spots.
- **(أ) country puzzle** — later: country shapes dragged into their place. Out of scope
  here, but the spots table below must be reusable for it.

The user also asked for "علل / بمَ تفسر" (explain why) questions and scientific terms
(المصطلحات العلمية). Terms fit the existing types (definition shown, term typed or chosen)
and get sample content here. "علل" answers are free sentences that exact matching cannot
grade; how to grade them (keywords, teacher, AI) is undecided and is **out of scope**: it
gets its own design.

## Goals

- A fourth question type, **Map Labelling** (`map_label`), next to `choice`,
  `true_false` and `input`, usable for any image: map of the Arab world, of a country, of
  the world, or a labelled diagram.
- The teacher builds such a question without typing coordinates: uploads the image, clicks
  on it to put spots, types the right name of each spot.
- The student answers with drag and drop (mouse and touch), or tap a card then tap a spot.
- A ready-made blank map of the Arab world with sample questions in a new "Social
  Studies" subject, plus a sample "scientific terms" skill.

## Non-goals

- Country-shape puzzle (أ).
- Grading of "علل" free-text answers.
- Partial credit in SmartScore.
- Phase 1 of the roadmap (student profile, prerequisites), paused until this ships.

## Anti-goals

- A map question that reveals its answers in what the browser receives.
- Spots that drift away from their place when the screen size changes.
- A widget unusable on a tablet (children use tablets).
- Map data under a licence that forbids reuse or needs attribution we cannot show.

## Constraints

- Odoo 20 APIs: `ir.access` (no `ir.model.access`), `models.Constraint`, no `attrs`,
  `<list>`. Follow `odoo-guidelines` and `odoo-web-guidelines`.
- Students have no read right on `school.question`: the practice screen goes through the
  `school.student` methods that read with `sudo()` and never send an answer before the
  student gave theirs (`models/school_student.py`). The new type keeps that rule.
- SmartScore counts one answer as right or wrong (`school.skill.progress._register_answer`).
- Sample content is created by `_post_init_hook` (`sample_content.py`) on install only;
  the live databases (`school20`, `school_test`) are already installed, so 1.1.0 needs a
  migration script that adds the new sample content when it is missing.
- Chrome is not installed in this workspace: JS tests and tours cannot run. Python tests
  must cover the server side; the UI is checked by hand in the user's browser.
- Arabic is the main language: new strings go to `i18n/ar.po`; the layout must work RTL.

## Approaches considered

1. **New type with its own spots table** — chosen by the user. `school.question.zone`
   rows (label, x %, y %); an Owl widget in the question form to place spots by clicking
   the image; drag and drop in the practice screen. Biggest cost: the authoring widget.
   The table is reused by the puzzle (أ).
2. Reuse `school.question.choice` with added coordinates. Faster, but mixes "right/wrong
   choice" with "name at a place" in one table and gets in the way of (أ).
3. Pre-made SVG maps with named regions. Precise, but teachers could not add maps of
   their own; better suited to (أ).

## Design

### Data

- `school.question.question_type` gets `('map_label', "Map Labelling")`.
- New model `school.question.zone` ("Spot"): `question_id` (cascade, required), `sequence`,
  `label` (Char, required: the right name, e.g. "نهر النيل"), `pos_x`, `pos_y` (Float,
  0–100, percent of the image width / height from the top-left corner; constrained to
  that range). The spot number shown to the student is its rank by `sequence`.
- `school.question.distractor_labels` (Char): extra cards with no spot, separated by `|`
  like `answer_text`. Optional.
- Constraint: a `map_label` question needs an `image` and at least two spots.
- Access: `school.question.zone` gets the same `ir.access` lines as
  `school.question.choice` (teacher crud; no student right).

### Checking the answer

- Practice payload for `map_label` (`_format_for_practice`): `zones` = `[{id, number, x, y}]`
  without labels, and `cards` = the labels of all spots plus the distractors, shuffled
  server-side, as plain texts. Two spots with the same label give two identical cards.
- The student's answer is `{zone_id: card_text}` for every spot.
- Right only if every spot received a card whose `normalize_answer()` equals its label's
  (same normalisation as typed answers: case, Arabic diacritics, alef forms).
- `submit_practice_answer` returns, in addition to today's keys, `zone_results`:
  `[{id, number, is_correct, label}]`, so the screen marks each spot green or red and
  shows the right name of the wrong ones. Labels are sent only after the answer.
- `_format_given_answer`: "1: النيل، 2: …" cut to 200 characters;
  `_format_correct_answer`: the same with the right labels.

### Teacher: authoring widget

- In the question form, for `map_label`, the spots appear over the image: clicking on the
  image adds a spot at that place and focuses its label; a spot can be dragged to move it
  and deleted. The list of spots (number, label) stays editable below the image.
- Implementation is the builder's call (a field widget on `zone_ids` that shows the parent
  record's image is the expected shape), within `odoo-web-guidelines`.

### Student: practice screen

- The image is shown at full width; spots are numbered circles positioned in percent, so
  they stay in place at any size. Cards sit below the image (wrapping).
- Two ways to answer, both always on: drag a card onto a spot (pointer events, so mouse and
  touch work), or tap a card then tap a spot. Dropping on a taken spot swaps the cards;
  tapping a placed card sends it back. "Check" is enabled once every spot has a card.
- After checking, each spot turns green or red, wrong ones show the right label; then the
  usual feedback (explanation, SmartScore, next).
- Read-aloud: the prompt as today; a card is read when tapped if read-aloud is on.

### Sample content

- New subject "Social Studies" / "الدراسات الاجتماعية" (code `SS`).
- New stages Grade 4, 5 and 6 (codes G4–G6), because the Arab world is taught in the
  upper primary grades; the sample map skill goes to Grade 5 (builder's call, easy to
  change by the school).
- A blank political map of the Arab world built from **Natural Earth** data (public
  domain): country borders, main rivers (Nile, Euphrates, Tigris), seas and gulfs, without
  names. Rendered once to a PNG (≤ 1024 px, the `image` field limit) by a script kept out
  of the module; the PNG ships in the module. If Natural Earth cannot be fetched, stop and
  ask the user rather than use a map of unknown licence.
- 3–4 sample `map_label` questions over that map (difficulty 1: seas; 2: rivers and
  gulfs; 3: mountain ranges and deserts, with distractors), and one "scientific terms"
  skill (6–9 choice/typed questions).
- Created on install by `sample_content.py`, and by the 1.1.0 migration when missing.

### Tests

Python, in `tests/`: constraints (image, two spots, coordinates range), answer checking
(all right, one wrong, missing spot, normalisation, distractor placed), the practice
payload never contains a label, `zone_results` after submit, access (a student cannot read
`school.question.zone`), migration adds the content once.

## Left to the builder

- Widget structure, component names, SCSS, exact spot and card styling.
- Map styling (colours, line widths) as long as it is blank and readable for children.
- Which seas, rivers and mountains go in the sample questions, and their wording.
- Grade of the sample skill (proposed Grade 5).

## Calls made by Claude (not discussed with the user)

- All-or-nothing grading with per-spot feedback.
- Optional distractor cards.
- Tap-tap as a second input method.
- Natural Earth as the map source; new stages G4–G6.
