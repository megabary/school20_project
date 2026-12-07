# Science Experiments and Grades 7–9 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the question type `lab` ("Experiment": predict → run → conclude, only the conclusion graded), Grades 7–9, and the Grade 7 skill SC.4 «الهواء والاحتراق» with the three group A experiments.

**Architecture:** Two new child models of `school.question` (vessels, actions) plus a `lab_step` on choices hold the teacher's setup; the server grades the conclusion and records the prediction. The reaction rules live only in a JS library used by a new Owl component `SchoolLab`, plugged into the practice screen like `SchoolLongDivision`.

**Tech Stack:** Odoo 20 (Python 3.12, ORM, `ir.access`), Owl, SCSS, inline SVG.

**Spec:** `docs/superpowers/specs/2026-12-07-science-lab-design.md`

## Global Constraints

- Module `smart_school` version `1.9.0` → `1.10.0`; migration folder `migrations/1.10.0/`.
- Run everything from `/home/alg3bary/Desktop/odoo20`; tests on database `school_test`:
  `./run.sh -d school_test -u smart_school --test-tags /smart_school:<Class> --stop-after-init`; check the final "N tests" line (a skipped file means 0 tests).
- Odoo 20 traps: access in `security/ir.access.csv` (`id,name,model_id,group_id/id,operation,domain`), no `ir.model.access`; no `<tree>`, no `attrs=`.
- `_format_for_practice` never sends `is_correct` or which choice is right.
- Selection keys are shared by Python and JS; each side carries a comment naming the other.
  - kinds: `jar`, `bag`, `test_tube`
  - contents: `oxygen`, `nitrogen`, `carbon_dioxide`, `room_air`, `empty`
  - actions: `collect_gas` (jars), `candle` (jars), `blow` (bags), `limewater` (jars, bags, test tubes)
- Stages: `stage_grade_7` "Grade 7" `G7` seq 80 «الصف السابع (أولى إعدادي)»; `stage_grade_8` "Grade 8" `G8` seq 90 «الصف الثامن (ثانية إعدادي)»; `stage_grade_9` "Grade 9" `G9` seq 100 «الصف التاسع (ثالثة إعدادي)».
- Landing text: "from kindergarten to grade six" → "from kindergarten to grade nine" (both occurrences), Arabic «من الروضة حتى الصف التاسع».
- Prompts and drawings are original, never copied from the textbook photos (which stay outside the repo).
- After adding terms: re-export `i18n/smart_school.pot` before editing `i18n/ar.po` (a msgid missing from the .pot drops its translation).
- Commits end with the two trailer lines `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_01BtRQMEHswYPvujwmhw2SLr`.

## Review Focus

- A conclusion id that belongs to the prediction list (even the correct prediction) or to another question → wrong. (Task 3 test)
- An answer that is not a dict, or ids sent as strings/bools/None → wrong, no crash; `prediction_correct` False. (Task 3 test)
- An action targeting a vessel of another question or of a kind it does not apply to (e.g. `blow` on a jar) → refused at save. (Task 2 test)
- A teacher changes a `choice` question to `lab` (or back): the old choices keep `lab_step='conclusion'` and the constraint still names the missing part clearly. (Task 2 test)
- The student page must work in RTL and with `prefers-reduced-motion`: end states shown without animation. (Task 5, manual check)

---

### Task 1: Grades 7 to 9 and the landing sentence

**Files:**
- Modify: `smart_school/data/school_stage_data.xml`
- Modify: `smart_school/views/school_landing_templates.xml:10,28`
- Test: `smart_school/tests/test_school_lab.py` (new; add `test_school_lab` to `tests/__init__.py`)

**Interfaces:**
- Produces: xml ids `smart_school.stage_grade_7`, `stage_grade_8`, `stage_grade_9`.

- [ ] **Step 1: Write the failing test** — class `TestSchoolLab(SchoolCommon)`, tagged `post_install`, `-at_install`:

```python
def test_stages_up_to_grade_nine(self):
    codes = [self.env.ref(f'smart_school.stage_grade_{n}').code for n in (6, 7, 8, 9)]
    self.assertEqual(codes, ['G6', 'G7', 'G8', 'G9'])
    seqs = [self.env.ref(f'smart_school.stage_grade_{n}').sequence for n in (7, 8, 9)]
    self.assertEqual(seqs, [80, 90, 100])
```

and in `test_school_landing.py` add to an existing landing test an assertion that the page contains `"grade nine"` and not `"grade six"`.

- [ ] **Step 2: Run** `--test-tags /smart_school:TestSchoolLab,/smart_school:TestSchoolLanding` — expect FAIL (missing xml id / text).
- [ ] **Step 3: Add the three stage records and change both landing sentences.**
- [ ] **Step 4: Run the same tests** — expect PASS.
- [ ] **Step 5: Commit** `Add Grades 7 to 9; the landing page says up to grade nine`.

### Task 2: Experiment data model and its validation

**Files:**
- Create: `smart_school/models/school_question_lab.py` (models `school.question.lab.vessel`, `school.question.lab.action`, constants `LAB_KINDS`, `LAB_CONTENTS`, `LAB_ACTIONS`, `ACTION_KINDS`)
- Modify: `smart_school/models/__init__.py`, `smart_school/models/school_question.py`, `smart_school/models/school_question_choice.py`
- Modify: `smart_school/security/ir.access.csv` (teacher `crud` on both new models, like `school_question_zone_teacher`)
- Test: `smart_school/tests/test_school_lab.py`

**Interfaces:**
- Produces:
  - `school.question.lab.vessel`: `question_id` (M2o, required, cascade), `sequence`, `kind` (Selection `LAB_KINDS`, required), `content` (Selection `LAB_CONTENTS`, required), `label` (Char).
  - `school.question.lab.action`: `question_id`, `sequence`, `action` (Selection `LAB_ACTIONS`, required), `vessel_ids` (M2m `school.question.lab.vessel`, own relation table).
  - `ACTION_KINDS = {'collect_gas': {'jar'}, 'candle': {'jar'}, 'blow': {'bag'}, 'limewater': {'jar', 'bag', 'test_tube'}}`.
  - `school.question`: `question_type` gains `('lab', "Experiment")`; `lab_vessel_ids`, `lab_action_ids` (O2m); `lab_prediction`, `lab_conclusion` (Char); `lab_prediction_choice_ids`, `lab_conclusion_choice_ids` (O2m on `school.question.choice`/`question_id` with domains on `lab_step`).
  - `school.question.choice.lab_step`: Selection `[('prediction', "Prediction"), ('conclusion', "Conclusion")]`, default `'conclusion'`, required.
  - `school.question.lab.action._target_vessels() -> recordset`: `vessel_ids` or, if empty, the question's vessels whose `kind` is in `ACTION_KINDS[action]`.

- [ ] **Step 1: Write the failing tests** (a helper `_lab_vals(**overrides)` returns valid vals for experiment 1: 3 jars oxygen/nitrogen/carbon_dioxide, actions `collect_gas`, `candle`, prediction + 3 prediction choices one correct, conclusion + 3 conclusion choices one correct):

```python
def test_lab_valid(self):
    q = self.env['school.question'].create(self._lab_vals())
    self.assertEqual(len(q.lab_prediction_choice_ids), 3)
    self.assertEqual(set(q.lab_conclusion_choice_ids.mapped('lab_step')), {'conclusion'})

def test_lab_needs_its_parts(self):
    for broken in ({'lab_vessel_ids': []}, {'lab_action_ids': []},
                   {'lab_prediction': False}, {'lab_conclusion': False},
                   {'prediction_choices': [("O2", True)]},                    # one choice
                   {'conclusion_choices': [("A", True), ("B", True)]}):      # two correct
        with self.subTest(broken=broken), self.assertRaises(ValidationError):
            self.env['school.question'].create(self._lab_vals(**broken))

def test_lab_action_targets(self):
    q = self.env['school.question'].create(self._lab_vals())
    other = self.env['school.question'].create(self._lab_vals())
    with self.assertRaises(ValidationError):   # vessel of another question
        q.lab_action_ids[1].vessel_ids = other.lab_vessel_ids[:1]
    with self.assertRaises(ValidationError):   # blow does not apply to jars
        q.lab_action_ids = [(0, 0, {'action': 'blow'})]

def test_target_vessels_default(self):
    q = self.env['school.question'].create(self._lab_vals())
    self.assertEqual(q.lab_action_ids[1]._target_vessels(), q.lab_vessel_ids)

def test_choice_question_turned_into_lab(self):
    q = self.choice_q.copy()
    with self.assertRaises(ValidationError):
        q.question_type = 'lab'
```

- [ ] **Step 2: Run** `--test-tags /smart_school:TestSchoolLab` — expect FAIL.
- [ ] **Step 3: Implement** the models and constants; extend `_check_answer` (add the new fields to its `@api.constrains`) for `lab`: ≥1 vessel, ≥1 action, both prompts, per step ≥2 choices and exactly one correct; a constraint on the action model: targets belong to the same question and every target's kind is in `ACTION_KINDS[action]`, and `_target_vessels()` is not empty. The existing `choice` check must keep using all `choice_ids` (unchanged behaviour). Messages follow the existing style, e.g. `Experiment "%s" needs vessels, actions, a prediction and a conclusion question, each with at least two choices, one of them correct.`
- [ ] **Step 4: Run** — expect PASS; then the whole suite `--test-tags /smart_school` — expect no regression.
- [ ] **Step 5: Commit** `Add the Experiment question type: vessels, actions, prediction and conclusion`.

### Task 3: Payload, grading and the recorded prediction

**Files:**
- Modify: `smart_school/models/school_question.py` (`_check_given_answer`, `_format_given_answer`, `_format_correct_answer`, `_format_for_practice`)
- Modify: `smart_school/models/school_answer.py`, `smart_school/models/school_student.py` (`submit_practice_answer`)
- Test: `smart_school/tests/test_school_lab.py`

**Interfaces:**
- Consumes: Task 2 fields and `_target_vessels()`.
- Produces:
  - `school.question._lab_choice_id(answer, step: str) -> int | None` (the id under `answer[step]` if it is an int, not a bool, and is one of this question's choices of that step).
  - `school.question._lab_prediction_correct(answer) -> bool`.
  - Payload key `'lab'`: `{'vessels': [{'id', 'kind', 'content', 'label'}], 'actions': [{'action', 'vessel_ids': [ids from _target_vessels()]}], 'prediction': {'prompt', 'choices': [{'id', 'text'}]}, 'conclusion': {'prompt', 'choices': [{'id', 'text'}]}}`; `{}` for other types.
  - `school.answer.prediction_correct` (Boolean, readonly).
  - `submit_practice_answer` result gains `'prediction_correct'` (bool, False for other types).
  - Student submits `answer = {'prediction': <id>, 'conclusion': <id>}`.

- [ ] **Step 1: Write the failing tests:**

```python
def test_lab_grading(self):
    q = self.env['school.question'].create(self._lab_vals())
    right_c = q.lab_conclusion_choice_ids.filtered('is_correct')
    right_p = q.lab_prediction_choice_ids.filtered('is_correct')
    wrong_p = q.lab_prediction_choice_ids - right_p
    self.assertTrue(q._check_given_answer({'prediction': wrong_p[0].id, 'conclusion': right_c.id}))
    for answer in ({'prediction': right_p.id, 'conclusion': right_p.id},   # prediction id as conclusion
                   {'conclusion': self.choice_q.choice_ids[0].id},         # another question
                   {'conclusion': str(right_c.id)}, {'conclusion': True}, None, [], "x"):
        with self.subTest(answer=answer):
            self.assertFalse(q._check_given_answer(answer))
            self.assertFalse(q._lab_prediction_correct(answer))

def test_lab_payload_hides_answers(self):
    q = self.env['school.question'].create(self._lab_vals())
    payload = q._format_for_practice()
    self.assertNotIn('is_correct', json.dumps(payload))
    self.assertEqual(payload['choices'], [])
    self.assertEqual(len(payload['lab']['prediction']['choices']), 3)
    self.assertEqual(payload['lab']['actions'][1]['vessel_ids'], q.lab_vessel_ids.ids)

def test_lab_submit_records_prediction(self):
    # put a lab question alone on a skill of the student's stage, submit as the student
    ...
    result = Student.with_user(self.student_user).submit_practice_answer(
        q.id, {'prediction': right_p.id, 'conclusion': wrong_c.id})
    self.assertFalse(result['is_correct'])
    self.assertTrue(result['prediction_correct'])
    answer = self.env['school.answer'].search([('question_id', '=', q.id)])
    self.assertTrue(answer.prediction_correct)
    self.assertIn(right_p.text, answer.given_answer)
```

- [ ] **Step 2: Run** — expect FAIL.
- [ ] **Step 3: Implement.** Right iff `_lab_choice_id(answer, 'conclusion')` is the correct conclusion choice. `_format_given_answer` for lab: `"Prediction: %(prediction)s — Conclusion: %(conclusion)s"` (translated, `-` for a missing choice, cut to 200). `_format_correct_answer`: the correct conclusion text. In `get_practice_question`, shuffle both lab choice lists like `choice`. Store `prediction_correct` on the answer for `lab` answers.
- [ ] **Step 4: Run** `TestSchoolLab` then the whole suite — expect PASS.
- [ ] **Step 5: Commit** `Grade experiments on the conclusion and record the prediction`.

### Task 4: Teacher form and answers

**Files:**
- Modify: `smart_school/views/school_question_views.xml` (page "Experiment", `invisible="question_type != 'lab'"`)
- Modify: `smart_school/views/school_answer_views.xml` (column/field `prediction_correct`, optional show)
- Test: `smart_school/tests/test_school_lab.py`

**Interfaces:**
- Consumes: Task 2 and 3 fields.

- [ ] **Step 1: Write the failing test** `test_lab_form_view`: `Form(self.env['school.question'].with_user(self.teacher))` with `question_type='lab'`, fill one vessel, one action, both prompts and two choices per step through `lab_prediction_choice_ids` / `lab_conclusion_choice_ids`, save; assert the saved choices have the right `lab_step`.
- [ ] **Step 2: Run** — expect FAIL (fields not on the view).
- [ ] **Step 3: Add the page:** `lab_vessel_ids` editable list (`kind`, `content`, `label`, handle `sequence`); `lab_action_ids` editable list (`action`, `vessel_ids` as `many2many_tags` with domain `[('question_id', '=', id)]`, handle); `lab_prediction` with `lab_prediction_choice_ids` (`text`, `is_correct`) using `context="{'default_lab_step': 'prediction'}"`; same for conclusion. Hide the ordinary `choice_ids` list when type is `lab`. Add `prediction_correct` to the answer list (`optional="show"`) and form.
- [ ] **Step 4: Run** — expect PASS.
- [ ] **Step 5: Commit** `Experiment tab in the question form; prediction in the answers`.

### Task 5: The student screen

**Files:**
- Create: `smart_school/static/src/practice/lab/lab_library.js`, `lab.js`, `lab.xml`, `lab.scss`
- Modify: `smart_school/static/src/practice/school_practice.js` (import + `static components`), `school_practice.xml` (a `<SchoolLab t-elif="question.type === 'lab'" .../>` next to `SchoolLongDivision`, same props `question`, `result`, `onSubmit`)

**Interfaces:**
- Consumes: payload `question.lab` and result `prediction_correct` (Task 3).
- Produces (in `lab_library.js`):
  - `initialState(vessel) -> {gas, water, candle, turbidity, inflated}`: `gas = vessel.content`, `water = collect_gas applies ? 1 : 0`, `candle = null`, `turbidity = null`, `inflated = content !== 'empty'`.
  - `applyAction(state, action) -> {state, caption}` (pure; captions through `_t`):
    - `collect_gas`: `water` 1 → 0. Caption «تجمّع الغاز في الوعاء».
    - `candle`: `oxygen` → `candle='bright'` «اشتعلت الشمعة بشدة أكبر»; `nitrogen`/`carbon_dioxide` → `candle='out'` «انطفأت الشمعة فوراً»; `room_air` → `candle='burnt_out'`, `gas='after_burning'` «اشتعلت قليلاً ثم انطفأت».
    - `blow`: `empty` → `inflated=true`, `gas='exhaled_air'` «امتلأ الكيس بهواء الزفير».
    - `limewater`: `carbon_dioxide`/`after_burning`/`exhaled_air` → `turbidity='milky'` «تعكّر ماء الجير»; `room_air` → `'faint'` «بقي صافياً تقريباً»; otherwise `'clear'` «بقي ماء الجير صافياً».
    - no rule → state unchanged, caption «لا تغيير».
  - `CONTENT_LABELS`, `KIND_LABELS`, `ACTION_LABELS` (`_t` strings; Arabic in `ar.po`).

- [ ] **Step 1: Write `lab_library.js`** with the rules above and a comment pointing at the Python selections.
- [ ] **Step 2: Write `SchoolLab`:** steps `predict` → `experiment` → `conclude`. Predict: prompt, bench in start state, prediction choices; a choice is final. Experiment: current action button; each target vessel is a `<button>` applying it once (`aria-label` = vessel label + action); next action when all targets done; "أعد التجربة" resets states and the action index; "إلى الاستنتاج" after the last action. Conclude: conclusion choices, "تحقّق" calls `onSubmit({prediction, conclusion})`. With `result`: the usual feedback plus «توقّعك كان صحيحاً ✓» / «توقّعك كان مختلفاً عن النتيجة».
- [ ] **Step 3: Draw** the vessels in SVG inside `lab.xml` (jar with lid, bag, test tube, candle + flame, water level, bubbles, liquid layer whose opacity follows `turbidity`), transitions in `lab.scss`, `@media (prefers-reduced-motion: reduce)` disabling them. Caption under each vessel.
- [ ] **Step 4: Check by hand** (no Chrome here: the user checks in the browser; also `./run.sh -d school_test -u smart_school --stop-after-init` must load the assets without error): run experiments 1–3 from Task 6, in Arabic, on a narrow window, with reduced motion on.
- [ ] **Step 5: Commit** `Experiment screen: predict, run the actions, conclude`.

### Task 6: Content SC.4, migration and version

**Files:**
- Modify: `smart_school/sample_content.py` (constant `LAB = 'lab'`, `_lab_question_vals(...)`, `LAB_SKILLS`, `create_lab_content(env)`, called from `create_sample_content`)
- Create: `smart_school/migrations/1.10.0/post-migrate.py` (calls `create_lab_content`, like 1.7.0)
- Modify: `smart_school/__manifest__.py` (`'version': '1.10.0'`)
- Test: `smart_school/tests/test_school_lab.py`

**Interfaces:**
- Produces: `create_lab_content(env) -> None`, skipping if a skill with code `SC.4` exists (`active_test=False`).

- [ ] **Step 1: Write the failing test:**

```python
def test_lab_content(self):
    skill = self.env['school.skill'].search([('code', '=', 'SC.4')])
    self.assertEqual(skill.stage_id, self.env.ref('smart_school.stage_grade_7'))
    self.assertEqual(skill.subject_id, self.env.ref('smart_school.subject_science'))
    self.assertEqual(sorted(skill.question_ids.mapped('question_type')),
                     ['explain', 'lab', 'lab', 'lab', 'true_false', 'true_false'])
    create_lab_content(self.env)
    self.assertEqual(self.env['school.skill'].search_count([('code', '=', 'SC.4')]), 1)
```

- [ ] **Step 2: Run** — expect FAIL.
- [ ] **Step 3: Write the content** (Arabic, original wording; skill name "Air and burning" / «الهواء والاحتراق»):
  1. Jars oxygen / nitrogen / carbon_dioxide labelled with the gas; actions `collect_gas`, `candle`. Prediction: in which jar will the candle keep burning? Conclusion: which gas helps burning? → oxygen. Difficulty 1.
  2. Two jars of `room_air` labelled «الوعاء ١» «الوعاء ٢»; actions `candle` targeting jar 1, then `limewater` (all). Prediction: in which jar will the limewater turn milky? Conclusion: burning produces carbon dioxide. Difficulty 2.
  3. Bag `room_air` «هواء الغرفة», bag `empty` «كيس فارغ»; actions `blow` (targets the empty bag by default rule: blow applies to bags, so set `vessel_ids` to the empty bag), `limewater`. Prediction: which bag makes the limewater milkier? Conclusion: exhaled air holds more carbon dioxide than room air. Difficulty 3.
  4. TF (2): nitrogen helps burning → False. TF (1): carbon dioxide turns limewater milky → True.
  5. EX (2): «علّل: يتعكّر ماء الجير عندما ننفخ فيه.» model answer: exhaled air contains carbon dioxide which turns limewater milky; ideas `("هواء الزفير فيه ثاني أكسيد الكربون", "ثاني اكسيد الكربون|ثاني أكسيد|co2|كربون")`.
  Each question gets an `explanation`.
- [ ] **Step 4: Run** `TestSchoolLab`, then the whole suite on `school_test`, then a fresh install: `./run.sh -d school_install_110 -i smart_school --stop-after-init` (no error), drop it afterwards.
- [ ] **Step 5: Commit** `Grade 7 science: air and burning experiments (1.10.0)`.

### Task 7: Arabic translations

**Files:**
- Modify: `smart_school/i18n/smart_school.pot`, `smart_school/i18n/ar.po`
- Test: existing `test_school_translation.py`

- [ ] **Step 1: Re-export** the .pot: `venv/bin/python odoo/odoo-bin i18n export -c odoo.conf -d school_test -l en -m smart_school -o ai_school_project/smart_school/i18n/smart_school.pot` (same command as in 1.7.0; adjust flags to `odoo-bin i18n export --help`).
- [ ] **Step 2: Translate** every new msgid in `ar.po` (stage names, type "Experiment", vessel kinds/contents/actions, field labels, "Prediction"/"Conclusion", the given-answer format, JS captions, the landing sentence «من الروضة حتى الصف التاسع…»), then `msgmerge`-check: `msgfmt -c -o /dev/null ai_school_project/smart_school/i18n/ar.po`.
- [ ] **Step 3: Run** `-u smart_school --test-tags /smart_school` — all pass; load `school_test` in Arabic and spot-check the experiment form and screen labels.
- [ ] **Step 4: Commit** `Arabic for experiments and Grades 7 to 9`.

### Task 8: Rehearsal and hand-over

- [ ] **Step 1:** Back up local `school20` to `~/odoo20_backups/` (it is no longer the live database, but keep the habit).
- [ ] **Step 2:** Update `school_test` and run the three experiments as the throwaway student `stu0048` (Grade 7 class needed: create «7-أ» in `school_test` and move a throwaway student there); collect screenshots for the user.
- [ ] **Step 3:** Report to the user; merge to `main` and deploy to the server (Update the stack → restart `ai-school20` → Apps → Smart School → Upgrade) only on their go-ahead.
