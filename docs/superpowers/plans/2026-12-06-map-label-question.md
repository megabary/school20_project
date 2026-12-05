# Map Labelling Question Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a `map_label` question type to `smart_school` (spots on an image, name cards dragged onto them), with a teacher authoring widget, the student drag-and-drop screen, a blank Arab world map and social studies sample content, released as 1.1.0.

**Architecture:** A child model `school.question.zone` holds the spots (label + percent position). The existing practice RPC methods on `school.student` send spots without labels and shuffled cards, check a `{zone_id: card_text}` answer, and return per-spot results. Two Owl pieces: a form field widget on `zone_ids` for teachers, and a map-label block inside the existing practice client action.

**Tech Stack:** Odoo 20 (Python 3.12, Owl), PIL for the one-off map rendering, Natural Earth GeoJSON (public domain).

**Spec:** `ai_school_project/docs/superpowers/specs/2026-12-06-map-label-question-design.md`

## Global Constraints

- Odoo 20 APIs only: `security/ir.access.csv` (`id,name,model_id,group_id/id,operation,domain`), `models.Constraint`, `<list>`, no `attrs`. Follow `odoo-guidelines` / `odoo-web-guidelines` skills.
- Students never receive a spot's label before answering; practice methods read with `sudo()` as today.
- Spot positions are percents: `pos_x`, `pos_y` in [0, 100], from the image's top-left corner.
- All-or-nothing grading, comparison with `normalize_answer()` from `models/school_question.py`.
- `image` field limit stays 1024 px; the map PNG is at most 1024 px wide.
- Every new user-facing string gets an Arabic translation in `i18n/ar.po`.
- Module version `1.1.0`; the live DBs `school20` / `school_test` get new content through `migrations/1.1.0/post-migrate.py`.
- Tests: `./run.sh -d school_test -u smart_school --test-tags /smart_school` from the workspace root; read the final "N tests" line. JS cannot be tested here (no Chrome).

## Review Focus

1. JSON-RPC turns `{zone_id: text}` keys into strings: `"12"` must match spot 12 (test in Task 2).
2. Answer with a missing spot, an unknown spot id, or a non-dict payload: wrong, never a crash (Task 2).
3. Two spots with the same label: either card on either spot is right (Task 2).
4. Touch drag on a tablet must not scroll the page while dragging (`touch-action: none` on cards; manual check in Task 4).
5. RTL (Arabic UI): spots stay where the teacher put them — positions use `left`/`top`, never `inset-inline-start` (manual check in Tasks 3 and 4).

---

### Task 1: Spot model, new type, constraints, access, form

**Files:**
- Create: `smart_school/models/school_question_zone.py`
- Modify: `smart_school/models/__init__.py`, `smart_school/models/school_question.py`, `smart_school/security/ir.access.csv`, `smart_school/views/school_question_views.xml`
- Test: `smart_school/tests/test_school_map.py` (add to `tests/__init__.py`)

**Interfaces:**
- Produces: model `school.question.zone` (`question_id` M2o cascade required index, `sequence` Integer default 10, `label` Char required, `pos_x`/`pos_y` Float digits (5, 2)); `school.question.zone_ids` (O2m), `distractor_labels` (Char), `question_type` value `'map_label'` ("Map Labelling"); `school.question._distractor_list() -> list[str]` (stripped, non-empty, split on `|`); `_order = 'sequence, id'` on zones.
- Test helper in `tests/common.py`: `cls.map_q`, a `map_label` question on `cls.skill`, difficulty `'1'`, a 1×1 PNG image, spots `("Nile", 40, 50)`, `("Red Sea", 60, 45)`, `("نهر الفرات", 70, 20)`, `distractor_labels = "Atlas | "`. Existing tests unpacking `cls.skill.question_ids` must keep working (unpack before adding `map_q`).

- [ ] **Step 1: Write failing tests** in `TestSchoolMap(SchoolCommon)`, tagged `post_install, -at_install`:
  - `test_map_needs_image_and_two_spots`: creating a `map_label` question without image → `ValidationError`; with image and one spot → `ValidationError`.
  - `test_spot_position_range`: writing `pos_x = 100.5` or `pos_y = -1` on a spot → `ValidationError` (from a `models.Constraint` CHECK, so wrap in `mute_logger('odoo.sql_db')` and flush).
  - `test_distractor_list`: `self.map_q._distractor_list() == ["Atlas"]`.
  - `test_student_cannot_read_spots`: `self.map_q.zone_ids.with_user(self.student_user).read(['label'])` → `AccessError`; teacher can read.
- [ ] **Step 2: Run** the test command; expected: errors on missing model / field.
- [ ] **Step 3: Implement.** Spot model as in Interfaces with `_check_position = models.Constraint('CHECK(pos_x BETWEEN 0 AND 100 AND pos_y BETWEEN 0 AND 100)', ...)`. Extend `_check_answer` constrains to `zone_ids`, `image`: `map_label` needs `image` and `len(zone_ids) >= 2`. `ir.access` line `school_question_zone_teacher` (teacher, `crud`), same as choices. Form: for `map_label`, show `zone_ids` (editable list: sequence handle, label, pos_x, pos_y; Task 3 replaces it with the widget) and `distractor_labels`, using `invisible="question_type != 'map_label'"`; hide choices/answer fields for this type the way the other types do.
- [ ] **Step 4: Run** tests; expected: all pass, including the old ones.
- [ ] **Step 5: Commit** `git -C ai_school_project add -A && git -C ai_school_project commit -m "smart_school: add map labelling spots"`

### Task 2: Practice payload and answer checking

**Files:**
- Modify: `smart_school/models/school_question.py`, `smart_school/models/school_student.py`
- Test: `smart_school/tests/test_school_map.py`

**Interfaces:**
- Consumes: Task 1 model and helpers.
- Produces:
  - `_format_for_practice()` for `map_label` adds `'zones': [{'id', 'number', 'x', 'y'}]` (number = 1-based rank in `zone_ids` order) and `'cards': list[str]` (labels + distractors, `random.shuffle`d). Other types get `'zones': []`, `'cards': []` (update `test_question_hides_the_answer`'s key set).
  - `_parse_zone_answer(answer) -> dict[int, str]`: `{}` unless `answer` is a dict; keys converted with `int()`, skipped when not convertible; non-str values dropped.
  - `_zone_results(answer) -> list[dict]`: `[{'id', 'number', 'label', 'is_correct'}]` per spot.
  - `_check_given_answer(answer)` for `map_label`: every spot correct (multiset of labels: a spot is right when its card normalises to its own label).
  - `_format_given_answer` → `"1: Nile، 2: …"` (Arabic comma `، ` separator), `[:200]`; `_format_correct_answer` → same with right labels.
  - `submit_practice_answer` result gets `'zone_results'` (the list above for `map_label`, `[]` otherwise).

- [ ] **Step 1: Write failing tests:**
  - `test_map_payload_hides_labels`: payload `question['zones']` has keys exactly `{'id', 'number', 'x', 'y'}`, numbers `[1, 2, 3]`, x/y equal to the spot values; `sorted(question['cards']) == sorted(["Nile", "Red Sea", "نهر الفرات", "Atlas"])`; no label text appears in `json.dumps(question['zones'])`. Archive the skill's other questions first so `get_practice_question` returns `map_q`.
  - `test_map_all_right`: answer with **string** keys `{str(z.id): label}` and Arabic label typed without/with alef variants → `is_correct` true, `zone_results` all true, `correct_answer` starts with `"1: Nile"`.
  - `test_map_one_wrong`: swap two cards → false; `zone_results` marks exactly those two false and carries their right `label`.
  - `test_map_bad_answers`: missing spot, distractor `"Atlas"` on a spot, unknown id `"999999"` key, answer `"Nile"` (str), answer `None` → each `is_correct` false, no exception.
  - `test_map_duplicate_labels`: two spots labelled `"Sea"`: both placements right.
- [ ] **Step 2: Run**; expected failures on missing keys / methods.
- [ ] **Step 3: Implement** the Interfaces in `school_question.py`; in `school_student.submit_practice_answer` add `'zone_results'`. Shuffle cards in `_format_for_practice` (not in `get_practice_question`) so tests see a shuffled list.
- [ ] **Step 4: Run** all tests; expected pass.
- [ ] **Step 5: Commit** `"smart_school: check map labelling answers"`

### Task 3: Teacher widget to place spots

**Files:**
- Create: `smart_school/static/src/map_zones/map_zones_field.{js,xml,scss}`
- Modify: `smart_school/views/school_question_views.xml` (`<field name="zone_ids" widget="school_map_zones">`)

**Interfaces:**
- Consumes: `zone_ids` fields from Task 1; parent record's `image`.
- Produces: field widget registered as `registry.category("fields").add("school_map_zones", ...)`, supporting `x2many` type.

Behaviour (spec, "Teacher: authoring widget"): shows the record's image (from `record.data.image`, unsaved upload included; if none, a hint "Upload the map image first"); spots drawn as numbered circles at `left: x%; top: y%`; clicking the image adds a spot at the click point (percent of the image's rendered box, rounded to 2 decimals) and focuses its label input; dragging a spot updates its position (pointer events + `setPointerCapture`); a list under the image with number, label input and delete button. Build on Odoo's x2many field base (read `odoo/addons/web/static/src/views/fields/x2many/` for the record-list API: `addNewRecord`, `record.update`, `delete`).

- [ ] **Step 1:** Implement the widget; follow `odoo-web-guidelines`.
- [ ] **Step 2: Verify** by hand: `./run.sh -d school_test -u smart_school --dev= --stop-after-init`, then serve and as a teacher create a map question in English and Arabic UI: add 3 spots by clicking, move one, delete one, save, reload; positions persist and match where the spots were placed; resize the window, spots stay on the same places.
- [ ] **Step 3: Run** Python tests (no regression).
- [ ] **Step 4: Commit** `"smart_school: place map spots by clicking the image"`

### Task 4: Student map labelling in the practice screen

**Files:**
- Create: `smart_school/static/src/practice/map_label.{js,xml}` (a `SchoolMapLabel` sub-component)
- Modify: `smart_school/static/src/practice/school_practice.{js,xml,scss}`

**Interfaces:**
- Consumes: payload `question.zones`, `question.cards` and `result.zone_results` (Task 2); parent's `answer(value)`.
- Produces: `SchoolMapLabel` props `{ question, result, onSubmit: (answer: Record<zoneId, string>) => void, onRead: (text) => void }`; the parent calls `this.answer(answer)`.

Behaviour (spec, "Student: practice screen"): image full width with numbered spots in percent; cards below (wrapping); drag a card onto a spot (pointer events, `touch-action: none`, drop target found by distance to spot centres, nearest within ~8% of image width) or tap card then tap spot; dropping on a taken spot swaps; tapping a placed card returns it; "Check" enabled once each spot has a card; after the result each spot green/red with the right label under red ones; tapping a card reads it when `sound` is on. Cards are tracked by index (duplicates allowed). The question's own image (`<img>` above) is not shown twice for this type.

- [ ] **Step 1:** Implement.
- [ ] **Step 2: Verify** by hand as the test student `stu0048` in `school_test` (move them to the map skill's stage): drag with mouse, tap-tap, swap, return a card, check right and wrong answers, Arabic UI, a narrow window (DevTools device mode) for touch.
- [ ] **Step 3: Run** Python tests.
- [ ] **Step 4: Commit** `"smart_school: answer map labelling questions"`

### Task 5: Blank Arab world map

**Files:**
- Create: `ai_school_project/tools/make_arab_world_map.py` (outside the module), `smart_school/data/arab_world_map.png`

**Interfaces:**
- Produces: PNG 1024 px wide, equirectangular, bounds lon −18..60, lat −5..40 (height = round(1024 × 45 / 78) = 591). `sample_content.py` (Task 6) converts lon/lat to spot percents with the same bounds: `x = (lon + 18) / 78 * 100`, `y = (40 - lat) / 45 * 100`.

Script: `python3 -I tools/make_arab_world_map.py <dir with GeoJSON> <out.png>`; GeoJSON from `https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/` (`ne_50m_admin_0_countries`, `ne_50m_rivers_lake_centerlines`, `ne_50m_lakes`), downloaded into a fresh scratchpad directory. PIL only. Sea light blue, the 22 Arab League countries (ISO_A3 list in the script) light sand with dark borders, other land light grey, rivers blue (Nile incl. White/Blue Nile, Euphrates, Tigris at least), no text.

- [ ] **Step 1:** Write the script, run it, open the PNG and check: no names, shapes recognisable, Nile/Euphrates/Tigris visible, Red Sea and Gulf visible.
- [ ] **Step 2: Commit** `"smart_school: blank map of the Arab world from Natural Earth"`

### Task 6: Social studies sample content, stages, migration, release

**Files:**
- Modify: `smart_school/data/school_stage_data.xml` (`stage_grade_4/5/6`, codes G4–G6, sequences 50/60/70), `smart_school/data/school_subject_data.xml` (`subject_social`, "Social Studies", code `SS`, sequence 40, an icon like the others), `smart_school/sample_content.py`, `smart_school/__manifest__.py` (version `1.1.0`)
- Create: `smart_school/migrations/1.1.0/post-migrate.py`
- Test: `smart_school/tests/test_school_map.py`

**Interfaces:**
- Produces: `sample_content.create_social_studies_content(env)` — idempotent (does nothing when a skill with code `S.1` exists), called by `create_sample_content` and by `migrate(cr, version)` through `api.Environment(cr, SUPERUSER_ID, {})`.
- Skills (Arabic names via `update_field_translations` like the others):
  - `S.1` "Map of the Arab world" / "خريطة الوطن العربي", Grade 5, 3–4 `map_label` questions on `arab_world_map.png` (read with `file_open`): difficulty 1 seas (Mediterranean, Red Sea, Arabian Gulf, Arabian Sea, Atlantic), 2 rivers and gulfs (Nile, Euphrates, Tigris, Gulf of Aden), 3 mountains and deserts (Atlas, Great Sahara, Empty Quarter) with distractors; spot positions from lon/lat with Task 5's formula; explanations in Arabic.
  - `S.2` "Scientific terms" / "المصطلحات العلمية", Grade 5, 6–9 choice/typed questions (definition → term), same tuple format as the existing skills.

- [ ] **Step 1: Write failing tests:** `test_social_studies_sample`: skills `S.1`, `S.2` exist on `stage_grade_5` and `subject_social`; `S.1` has ≥ 3 `map_label` questions each with image and ≥ 2 spots, all spot positions within 0..100; `test_social_studies_idempotent`: calling `create_social_studies_content(self.env)` again creates nothing.
- [ ] **Step 2: Run**; expected fail.
- [ ] **Step 3: Implement**; bump version; migration calls the function.
- [ ] **Step 4: Run** tests on `school_test` (`-u` runs the migration there: check the log shows it and `S.1` exists once).
- [ ] **Step 5: Commit** `"smart_school 1.1.0: social studies sample content"`

### Task 7: Translations, guide, live update

**Files:**
- Modify: `smart_school/i18n/smart_school.pot`, `smart_school/i18n/ar.po`, `smart_school/doc/user_guide.md`

- [ ] **Step 1:** Export terms (`./run.sh -d school_test --i18n-export=/tmp/claude-1000/.../smart_school.pot --modules=smart_school --stop-after-init` into the scratchpad, then merge with `msgmerge`), translate every new msgid in `ar.po`; `test_school_translation` must still pass.
- [ ] **Step 2:** User guide: section on map labelling questions (teacher: upload, click to place, distractors; student: drag or tap-tap).
- [ ] **Step 3: Run** all tests on `school_test`; expected all pass, count up from 1.0.0.
- [ ] **Step 4: Ask the user** before touching `school20`: then `pg_dump` it to `~/odoo20_backups/school20_<timestamp>` and `./run.sh -d school20 -u smart_school --dev= --stop-after-init`; check the log has no error and `S.1` exists.
- [ ] **Step 5: Commit** `"smart_school: Arabic terms and guide for map labelling"`
