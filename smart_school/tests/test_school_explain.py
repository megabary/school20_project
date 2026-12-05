from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import tagged

from odoo.addons.smart_school.sample_content import create_explain_content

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

    # ------------------------------------------------------------
    # REVIEW
    # ------------------------------------------------------------

    def _progress(self):
        return self.env['school.skill.progress'].search(
            [('student_id', '=', self.student.id), ('skill_id', '=', self.explain_skill.id)])

    def _review(self, answer, action, user=None):
        return getattr(answer.with_user(user or self.teacher), action)()

    def test_pending_points(self):
        self._submit("لأن المناخ صحراوي")
        self._submit("لا أعرف")
        self.assertEqual((self.student.pending_count, self.student.pending_xp), (2, 20))
        home = self._practice().get_practice_home()['student']
        self.assertEqual((home['pending_count'], home['pending_xp']), (2, 20))

    def test_accept_restores_score_and_points(self):
        self._submit("لان الجو حار والامطار نادرة")      # right: 10
        self._submit("لأن المناخ صحراوي")                # wrong: 6, pending
        self._submit("لان الجو حار والامطار نادرة")      # right: 16
        self.assertEqual(self._progress().smart_score, 16)
        xp = self.student.xp
        wrong = self.env['school.answer'].search(
            [('question_id', '=', self.explain_q.id), ('review_state', '=', 'pending')])
        self._review(wrong, 'action_review_accept')
        self.assertEqual(wrong.review_state, 'accepted')
        self.assertTrue(wrong.is_correct)
        self.assertEqual(wrong.score_after, 20)
        progress = self._progress()
        self.assertEqual((progress.smart_score, progress.correct_count), (30, 3))
        self.assertEqual(self.student.xp, xp + 10)
        self.assertEqual(self.student.pending_xp, 0)
        # a second accept gives nothing more
        self._review(wrong, 'action_review_accept')
        self.assertEqual(self.student.xp, xp + 10)

    def test_reject_loses_pending_points(self):
        self._submit("لأن المناخ صحراوي")
        wrong = self._last_answer()
        xp, score = self.student.xp, self._progress().smart_score
        self._review(wrong, 'action_review_reject')
        self.assertEqual(wrong.review_state, 'rejected')
        self.assertFalse(wrong.is_correct)
        self.assertEqual((self.student.xp, self.student.pending_xp), (xp, 0))
        self.assertEqual(self._progress().smart_score, score)
        with self.assertRaises(UserError):
            self._review(wrong, 'action_review_accept')

    def test_accept_can_master_the_skill(self):
        # 15 right answers: 10, 20, ... 89, 93, 95, 97, 99; then a wrong one
        for _i in range(15):
            self._submit("لان الجو حار والامطار نادرة")
        self._submit("لا أعرف")
        progress = self._progress()
        self.assertFalse(progress.is_mastered)
        xp = self.student.xp
        self._review(self._last_answer(), 'action_review_accept')
        self.assertEqual(progress.smart_score, 100)
        self.assertTrue(progress.is_mastered)
        self.assertEqual(self.student.xp, xp + 10 + 50)

    def test_students_cannot_review(self):
        self._submit("لا أعرف")
        with self.assertRaises(AccessError):
            self._review(self._last_answer(), 'action_review_accept', self.student_user)

    def test_review_news_shown_once(self):
        self._submit("لا أعرف")
        self._submit("لأن المناخ صحراوي")
        first, second = self.env['school.answer'].search(
            [('question_id', '=', self.explain_q.id)], order='id')
        self._review(first, 'action_review_accept')
        self._review(second, 'action_review_reject')
        news = self._practice().get_practice_home()['review_news']
        self.assertEqual(news, {'accepted': 1, 'rejected': 1, 'xp': 10})
        self.assertFalse(self._practice().get_practice_home()['review_news'])

    def test_class_pending_count(self):
        self._submit("لا أعرف")
        self.assertEqual(self.school_class.pending_review_count, 1)

    # ------------------------------------------------------------
    # SAMPLE CONTENT
    # ------------------------------------------------------------

    def test_explain_sample(self):
        skill = self.env['school.skill'].search([('code', '=', 'S.3')])
        self.assertEqual(skill.stage_id, self.env.ref('smart_school.stage_grade_5'))
        self.assertEqual(skill.with_context(lang='ar_001').name, "علّل")
        self.assertGreaterEqual(len(skill.question_ids), 6)
        self.assertEqual(set(skill.question_ids.mapped('question_type')), {'explain'})
        question = skill.question_ids[0]
        # the model answer itself is accepted
        self.assertTrue(question._check_given_answer(question.model_answer))
        count = self.env['school.question'].search_count([])
        create_explain_content(self.env)
        self.assertEqual(self.env['school.question'].search_count([]), count)
