from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import tagged

from .common import SchoolCommon


@tagged('post_install', '-at_install')
class TestSchoolExplain(SchoolCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.explain_skill = cls.env['school.skill'].create({
            'name': "Test explain",
            'subject_id': cls.env.ref('smart_school.subject_math').id,
            'stage_id': cls.stage.id,
        })
        cls.explain_q = cls.env['school.question'].create({
            'skill_id': cls.explain_skill.id,
            'question_type': 'explain',
            'prompt': "علل: قلة الزراعة في الصحراء",
            'model_answer': "لأن المناخ جاف والأمطار قليلة.",
            'idea_ids': [
                (0, 0, {'name': "المناخ جاف", 'keywords': "جاف|حار|صحراوي"}),
                (0, 0, {'name': "قلة الأمطار", 'keywords': "أمطار|مطر"}),
            ],
        })

    def _submit(self, text, user=None):
        return self._practice(user).submit_practice_answer(self.explain_q.id, text)

    def _last_answer(self):
        return self.env['school.answer'].search(
            [('question_id', '=', self.explain_q.id)], limit=1)

    # ------------------------------------------------------------
    # GRADING
    # ------------------------------------------------------------

    def test_explain_needs_model_answer_and_ideas(self):
        vals = {'skill_id': self.explain_skill.id, 'question_type': 'explain', 'prompt': "?"}
        with self.assertRaises(ValidationError):
            self.env['school.question'].create({
                **vals, 'idea_ids': [(0, 0, {'name': "A", 'keywords': "a"})]})
        with self.assertRaises(ValidationError):
            self.env['school.question'].create({**vals, 'model_answer': "A"})
        with self.assertRaises(ValidationError):
            self.env['school.question'].create({
                **vals, 'model_answer': "A",
                'idea_ids': [(0, 0, {'name': "A", 'keywords': " | "})]})

    def test_explain_all_ideas_found(self):
        result = self._submit("لان الجو حار جدا والامطار نادرة")
        self.assertTrue(result['is_correct'])
        self.assertEqual(
            result['ideas'], [{'name': "المناخ جاف", 'found': True},
                              {'name': "قلة الأمطار", 'found': True}])
        self.assertEqual(result['model_answer'], "لأن المناخ جاف والأمطار قليلة.")
        self.assertFalse(result['review_state'])
        self.assertFalse(self._last_answer().review_state)

    def test_explain_missing_idea(self):
        result = self._submit("لأن المناخ صحراوي")
        self.assertFalse(result['is_correct'])
        self.assertEqual([idea['found'] for idea in result['ideas']], [True, False])
        self.assertEqual(result['review_state'], 'pending')
        self.assertEqual(self._last_answer().review_state, 'pending')

    def test_explain_bad_answers(self):
        for answer in ("", None, 12, ["جاف"]):
            with self.subTest(answer=answer):
                self.assertFalse(self._submit(answer)['is_correct'])

    def test_explain_payload_hides_answer(self):
        question = self.explain_q._format_for_practice()
        self.assertEqual(question['type'], 'explain')
        text = str(question)
        self.assertNotIn("جاف", text)
        self.assertNotIn("لأن المناخ", text)
