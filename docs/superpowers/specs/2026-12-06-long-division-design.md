# Long division step by step, and the Science subject — design

Date: 2026-12-06. Module: `smart_school` 1.6.0 → 1.7.0.

## Intent

Long division (القسمة المطوّلة) is learnt by doing its steps on paper. The student should do
them on screen the same way: the problem laid out as in the exercise book, and each step
(quotient digit, product, difference, bring down) filled in by the student and checked at
once. The user also wants the Science subject (العلوم) now, with regular questions; the
lab is paused until they bring a textbook experiment.

## Decisions taken with the user

- Step by step (option A): the student fills every cell, each step checked at once, a hint
  on demand.
- Layout: the usual Egyptian school one (no textbook photo): quotient above the bar,
  divisor outside the bracket on the left, dividend under the bar, digits left to right.
- Add the Science subject now, regular question types only.

## Design

### Question type `long_division`

- Fields: `dividend` (Integer), `divisor` (Integer). Constraint: `1 <= divisor <= 999`,
  `divisor <= dividend <= 9 999 999`.
- `_division_steps()` (server): the standard algorithm. The first partial dividend takes
  the fewest leading digits ≥ divisor; then for each step: `partial`, `digit` (quotient
  digit), `product`, `difference`, and the column of the last digit used. A partial smaller
  than the divisor gives digit 0 and no product/difference row: the next digit comes down.
  The remainder is the last difference.
- Payload: `division: {dividend, divisor, digits, steps: [{start_col, end_col}]}` — the
  layout only, never the digits of the quotient, products or differences.
- `check_division_step(question_id, index, values)` (student RPC, like the other practice
  methods): `values = {digit, product, difference}` (strings); returns per field
  `true/false`, never the right value. Stateless.
- Submit: `answer = {steps: [{digit, product, difference}...], remainder, mistakes}`. Right
  only if every step and the remainder are right and `mistakes == 0` (wrong step checks
  the student made before getting it right). Hints do not count as mistakes.
- Correct answer text: "quotient 123, remainder 4"; after the answer the whole worked
  layout is shown.

### Student screen

- The division drawn with a bracket and the digits in a monospace grid, LTR inside the RTL
  page. The current step's cells are inputs under the right columns: quotient digit (above
  the bar), product (under the partial dividend), difference (under the line). "Check
  step": right cells turn green and lock; a wrong cell turns red and stays editable. Then
  the next digit comes down with a short animation. At the end the student types the
  remainder and "Check" submits.
- "Hint" button: a sentence for the current cell ("How many times does 7 go into 25?",
  "Multiply 3 × 7", "Subtract 21 from 25").
- Touch friendly: number inputs open the numeric keyboard.

### Content

- Skill M.5 «القسمة المطوّلة» (Grade 4): easy 2-digit ÷ 1-digit, medium 3-digit ÷ 1-digit with
  a zero in the quotient, hard 3–4-digit ÷ 2-digit; 3 each.
- Subject Science / العلوم (code SC, icon `science`), Grade 4 sample skills with regular
  questions in our own words: SC.1 parts of a plant and their jobs, SC.2 states of matter,
  SC.3 the digestive system (names and order of the organs).
- Created on install and by the 1.7.0 migration when missing.

## Non-goals

- The science lab and animations (paused); other written methods (multiplication in
  columns); partial credit.

## Calls made by Claude

- Mistakes counted by the client and sent with the answer (a student with developer tools
  could lie; acceptable for practice).
- Zero quotient digits skip their product row.
- Grades and codes of the sample skills.
