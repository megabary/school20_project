# Science experiments (predict → experiment → conclude), and Grades 7 to 9 — design

Date: 2026-12-07. Module: `smart_school` 1.9.0 → 1.10.0.

## Intent

The user brought textbook pages (Egyptian curriculum, first preparatory year = Grade 7,
first term) with science experiments. Students should do these experiments on screen
instead of only reading them: guess the result first, run the experiment, see what
happens, then draw the conclusion, which is graded like any question. Teachers must be
able to set up new experiments themselves from a form, without code.

The first experiments are group A of the photos, "air and burning":

1. A burning candle lowered into jars of oxygen, nitrogen and carbon dioxide: it burns
   brighter in oxygen and goes out in the other two. The gases are collected first by
   pushing the water out of an upside-down jar (page 13).
2. Limewater turns milky after a candle has burnt in a closed jar, and stays clear in a
   jar where nothing burnt (page 17).
3. Limewater shaken in a bag of exhaled air turns much milkier than in a bag of room air
   (exhaled-air page).

## Decisions taken with the user

- Start with group A; then group C (matter: evaporation, filtration, magnet, litmus), then
  group B (saliva and starch). Group D (electricity, magnetism) later.
- Add Grades 7, 8 and 9 (the project goes up to Grade 9); the experiments go in Grade 7.
- The landing page says "to Grade 9" now (the site is not public yet).
- Each experiment is a graded question, in three steps: predict, experiment, conclude.
- Approach (3): a new question type "Experiment" built from a small library of vessels,
  contents, actions and reaction rules kept in the code. The teacher composes an
  experiment in a form; the student runs it by clicking. The user considered and set
  aside a free lab bench (drag anything anywhere, teacher-written rules, teacher-made
  tools and animations): "not a good idea for now".
- Only the conclusion is graded. A wrong prediction costs nothing; the student is told
  whether it matched the result, and the teacher sees it.

## Approaches considered

| | Approach | Trade-off | Outcome |
|---|---|---|---|
| 1 | One hand-made screen per experiment | Fastest and richest animation; teachers can never add an experiment, every new one is code | Rejected |
| 2 | Free virtual lab (drag any tool into any vessel, engine computes everything) | Most flexible; far too large, hard for teachers to set up, hard to grade | Rejected (revisited with the user, still "not now") |
| 3 | New question type from a library of vessels, contents, actions and rules | Teachers compose experiments from what the library holds; a new material or action needs code once | **Chosen** |

## Goals

- Question type `lab` ("Experiment") that teachers create like the other types.
- The three group A experiments as ready questions in a new Grade 7 science skill.
- Grade 7, 8 and 9 stages.

## Non-goals

- Drag and drop, a free bench, teacher-written reaction rules, teacher-uploaded tools or
  animations (approach 2).
- Groups B, C, D (next releases add their vessels, contents, actions and rules).
- Proving server-side that the student really ran the experiment (the screen enforces
  it; the server grades the conclusion only).

## Anti-goals

- The correct conclusion or prediction must never reach the student's page before they
  answer (same rule as every type: `_format_for_practice` sends no answer).
- An experiment whose animation contradicts the textbook (e.g. a candle that keeps burning
  in nitrogen). The rules follow the pages exactly.
- Copying textbook text or pictures: prompts are written anew, drawings are our own SVG.

## Design

### Grades 7 to 9

The project will go up to Grade 9 (user, 2026-12-07). Add the three stages now:

- `stage_grade_7` "Grade 7", code `G7`, sequence 80 — «الصف السابع (أولى إعدادي)»
- `stage_grade_8` "Grade 8", code `G8`, sequence 90 — «الصف الثامن (ثانية إعدادي)»
- `stage_grade_9` "Grade 9", code `G9`, sequence 100 — «الصف التاسع (ثالثة إعدادي)»

in `data/school_stage_data.xml` (the file is `noupdate`; new xml ids are still created on
update). The landing page sentence "from kindergarten to Grade 6" becomes "to Grade 9"
(user's choice: the site is not public yet), in `views/school_landing_templates.xml` and
its `ar.po` entry. Only Grade 7 gets content in this release.

### The library (code, one JS module `static/src/practice/lab/lab_library.js`)

**Vessel kinds:** `jar` (glass jar with lid), `bag` (plastic bag), `test_tube`.

**Contents** (what a vessel holds at the start):

| key | label | notes |
|---|---|---|
| `oxygen` | Oxygen (O₂) | gas |
| `nitrogen` | Nitrogen (N₂) | gas |
| `carbon_dioxide` | Carbon dioxide (CO₂) | gas |
| `room_air` | Room air | gas |
| `empty` | Empty | a bag that will be blown into |

**Actions** (what the student does, in order; each action is done on every vessel before
the next one unlocks):

| key | button | applies to |
|---|---|---|
| `collect_gas` | Collect the gas | jars holding oxygen, nitrogen or carbon dioxide: animation of the gas bubbling into an upside-down jar full of water, the water going down |
| `candle` | Lower a burning candle | jars |
| `blow` | Blow into the bag | bags |
| `limewater` | Add limewater and shake | jars, bags, test tubes |

**State and rules.** Each vessel has a state `{gas, burnt, water, candle, turbidity}`.
`gas` starts at the content; the rules (pure functions, tested by reading):

- `collect_gas`: water level 100% → 0%, bubbles. Gas unchanged.
- `candle`:
  - `oxygen` → flame grows and stays bright ("burns brighter").
  - `nitrogen`, `carbon_dioxide` → flame goes out at once.
  - `room_air` → flame burns, shrinks, goes out after a few seconds; `gas` becomes
    `after_burning` (less oxygen, more carbon dioxide).
- `blow`: `empty` bag inflates; `gas` becomes `exhaled_air`.
- `limewater`: liquid appears at the bottom; turbidity from `gas`:
  `carbon_dioxide`, `after_burning`, `exhaled_air` → milky (high);
  `room_air` → stays clear (a very faint haze at most); `oxygen`, `nitrogen` → clear.
- An action that does not apply to a vessel kind is not offered on it (e.g. `blow` on a
  jar). An action with no rule for the state shows "No change".

Every result shows a one-line caption under the vessel ("The candle went out",
"The limewater turned milky") so the outcome is readable, not only visible.

Drawings: inline SVG in the Owl templates (jar, bag, test tube, candle and flame,
bubbles, liquid with an opacity for turbidity), CSS transitions/keyframes for the motion.
No uploaded images. The screen honours `prefers-reduced-motion` (shows the end state).

### Data model

On `school.question`:

- `question_type`: add `('lab', "Experiment")`.
- `lab_vessel_ids`: One2many `school.question.lab.vessel` — `sequence`, `kind`
  (Selection: the vessel kinds), `content` (Selection: the contents), `label` (Char,
  optional; shown under the vessel, defaults on screen to the content label).
- `lab_action_ids`: One2many `school.question.lab.action` — `sequence`, `action`
  (Selection: the actions), `vessel_ids` (Many2many to this question's vessels; empty =
  every vessel the action applies to). The student is offered the action only on those
  vessels. (Claude's call, needed by experiment 2.)
- `lab_prediction` (Char): the prediction question, e.g. «في أي وعاء ستستمر الشمعة في
  الاشتعال؟».
- The existing `prompt` is the experiment's introduction shown above the bench; the
  conclusion question is `lab_conclusion` (Char).
- Choices: `school.question.choice` gets `lab_step` (Selection `prediction` /
  `conclusion`, default `conclusion`; ignored by other types). The form shows two lists
  through two One2many fields on the same inverse with domains on `lab_step`
  (`lab_prediction_choice_ids`, `lab_conclusion_choice_ids`), each setting the step by
  context default. Builder's call if a cleaner Odoo 20 pattern exists.

The selections of `kind`, `content`, `action` mirror the JS library keys; adding to the
library means adding to both (stated in a comment on each side).

Constraint (`_check_answer`, for `lab`): at least one vessel, at least one action,
`lab_prediction` and `lab_conclusion` set, and for each step at least two choices with
exactly one correct.

### Practice payload (`_format_for_practice`)

For `lab`: `lab: {vessels: [{id, kind, content, label}], actions: [keys],
prediction: {prompt, choices: [{id, text}]}, conclusion: {prompt, choices: [{id, text}]}}`.
No `is_correct` anywhere. The top-level `choices` stays empty for `lab`.

### Answer and grading

- The screen submits `answer = {prediction: <choice id>, conclusion: <choice id>}`.
- `_check_given_answer`: right iff `conclusion` is the correct conclusion choice of this
  question (an id from another question or step is wrong).
- `school.answer` gets `prediction_correct` (Boolean, readonly): set from the prediction
  for `lab` answers. `given_answer` stores "Prediction: X — Conclusion: Y" (texts).
- `_format_correct_answer` for `lab`: the correct conclusion text.
- `submit_practice_answer` response adds `prediction_correct` for `lab`.
- SmartScore, XP, streak, duration, mastery: unchanged, as for a choice question.

### Student screen (`SchoolLab` Owl component, like `SchoolLongDivision`)

Three-step header: ① Predict ▸ ② Experiment ▸ ③ Conclude.

1. **Predict:** the prompt, the bench drawn in its start state (no action run), the
   prediction question with its choices. Choosing one moves to step 2 (it can't be changed
   afterwards).
2. **Experiment:** the current action's button; the student clicks each vessel to apply
   it (keyboard: each vessel is a button). When every vessel has had the action, the next
   action unlocks; after the last, a "Go to the conclusion" button appears. A "Repeat the
   experiment" button resets the bench to the start (prediction kept).
3. **Conclude:** the conclusion question and its choices; "Check" submits. Feedback as
   for a choice question, plus a line: «توقّعك كان صحيحاً ✓» or «توقّعك كان مختلفاً عن
   النتيجة».

The read-aloud (`school_speech.js`) reads the prompt and the current question as for
other types. Arabic RTL layout like the rest of the practice screen.

### Teacher form

A notebook page "Experiment" visible when `question_type == 'lab'`: the vessels list
(editable, kind/content/label), the actions list (editable, in order), the prediction
question and its choices, the conclusion question and its choices. The answers list and
form show `prediction_correct` for experiment answers.

### Content

New skill `SC.4` «الهواء والاحتراق» / "Air and burning", Science, Grade 7, with:

- The three experiments above, prompts written anew (not copied):
  1. Vessels: 3 jars (oxygen, nitrogen, carbon dioxide). Actions: `collect_gas`,
     `candle`. Prediction: in which jar will the candle keep burning? Conclusion: which
     gas helps burning? (oxygen).
  2. Vessels: 2 jars of room air, labelled "Jar 1" and "Jar 2". Actions: `candle` on
     Jar 1 only, then `limewater` on both. Prediction: in which jar will the limewater
     turn milky? Conclusion: burning produces carbon dioxide.
  3. Vessels: bag of room air, empty bag. Actions: `blow`, `limewater`. Prediction:
     which bag will turn the limewater milkier? Conclusion: exhaled air holds more carbon
     dioxide than room air.
- Three ordinary questions: two true/false (nitrogen does not help burning; carbon
  dioxide turns limewater milky) and one «علل» (why does limewater turn milky when we
  breathe into it?) with its ideas.

Created by `sample_content.create_lab_content(env)` (called from `create_sample_content`
and from migration `1.10.0`, skipping if `SC.4` exists), like 1.7.0.

### Translations

Every new term gets an Arabic translation; re-export `i18n/smart_school.pot` before
editing `ar.po` (a msgid missing from the .pot drops its translation silently).

### Tests (Python; JS tests can't run here)

- Constraint: a `lab` question without vessels / actions / prompts / two choices per step /
  one correct per step is refused.
- Grading: right iff the conclusion id is the correct conclusion; the correct prediction
  id sent as conclusion is wrong; a missing or foreign id is wrong.
- `prediction_correct` stored right and wrong.
- Payload: no `is_correct`, prediction and conclusion choices separated.
- Migration content: `SC.4` exists in Grade 7 with 3 lab and 3 other questions; running it
  twice creates nothing more.

### Release

As before: rehearse on `school_test`, fresh install on a new throwaway database, then the
user's go-ahead. The live database is now the server's `school20`: deploy by merging to
`main`, Portainer → Update the stack, restart `ai-school20` (Python changed), then Apps →
Smart School → Upgrade on the server.

## Claude's calls (not discussed with the user)

- Per-action target vessels (for experiment 2).
- The prediction is locked once chosen; the conclusion unlocks only after every action
  was done on every target vessel; "Repeat the experiment" resets the bench.
- Room air with limewater: clear or a very faint haze, caption «بقي صافياً تقريباً», so
  experiment 2 (stays clear) and experiment 3 (exhaled air much milkier) both match the
  pages.
- Stage name «الصف السابع (أولى إعدادي)»; skill code `SC.4`; three extra ordinary
  questions in the skill.
- Drawings are our own SVG, no uploaded images.

## Left to the builder

- Exact SVG look and timings, within "readable on a phone, no motion when reduced motion
  is asked".
