import base64
from datetime import date

from odoo.exceptions import UserError, ValidationError
from odoo.tests import freeze_time, tagged
from odoo.tools.binary import BinaryBytes

from odoo.addons.smart_school.models.school_question import normalize_answer

from .common import SchoolCommon


@tagged('post_install', '-at_install')
class TestSchoolPractice(SchoolCommon):

    def test_sample_content(self):
        skills = self.env['school.skill'].search([('code', 'in', ['A.1', 'E.2', 'M.4'])])
        self.assertEqual(len(skills), 3)
        self.assertTrue(all(skill.question_count >= 9 for skill in skills))
        self.assertEqual(
            skills.filtered(lambda s: s.code == 'M.4').with_context(lang='ar_001').name,
            "جدول الضرب")

    def test_normalize_answer(self):
        self.assertEqual(normalize_answer("  أبوابٌ "), normalize_answer("ابواب"))
        self.assertEqual(normalize_answer("١٢"), "12")
        self.assertEqual(normalize_answer("Cat"), "cat")
        self.assertEqual(normalize_answer("مدرسة"), normalize_answer("مدرسه"))

    def test_home_lists_the_stage_skills(self):
        home = self._practice().get_practice_home()
        self.assertEqual(home['student']['name'], "Sara")
        skill_ids = [s['id'] for subject in home['subjects'] for s in subject['skills']]
        self.assertIn(self.skill.id, skill_ids)
        other = self.env['school.skill'].search([('stage_id', '=', self.other_stage.id)])
        self.assertTrue(other)
        self.assertFalse(set(other.ids) & set(skill_ids))

    def test_question_hides_the_answer(self):
        payload = self._practice().get_practice_question(self.skill.id)
        question = payload['question']
        self.assertEqual(question['difficulty'], 1)
        self.assertEqual(
            set(question), {'id', 'type', 'prompt', 'image', 'audio', 'difficulty', 'choices', 'zones', 'cards', 'pieces', 'division', 'lab'})
        self.choice_q.difficulty = '1'
        self.input_q.difficulty = '3'
        choices = self._practice().get_practice_question(self.skill.id)['question']['choices']
        self.assertEqual({tuple(c) for c in choices}, {('id', 'text')})

    def test_other_stage_refused(self):
        other_skill = self.env['school.skill'].search(
            [('stage_id', '=', self.other_stage.id)], limit=1)
        with self.assertRaises(UserError):
            self._practice().get_practice_question(other_skill.id)
        with self.assertRaises(UserError):
            self._practice().submit_practice_answer(other_skill.question_ids[0].id, "x")

    def test_user_without_student(self):
        with self.assertRaises(UserError):
            self._practice(self.teacher).get_practice_home()

    def test_answers_update_score_and_points(self):
        practice = self._practice()
        result = practice.submit_practice_answer(self.input_q.id, " ٢ ")
        self.assertTrue(result['is_correct'])
        self.assertEqual(result['smart_score'], 10)
        self.assertEqual(result['student']['xp'], 10)
        result = practice.submit_practice_answer(self.choice_q.id, self.choice_q.choice_ids[1].id)
        self.assertFalse(result['is_correct'])
        self.assertEqual(result['correct_answer'], "4")
        self.assertEqual(result['smart_score'], 6)
        self.assertTrue(practice.submit_practice_answer(self.bool_q.id, True)['is_correct'])
        self.assertFalse(practice.submit_practice_answer(self.bool_q.id, "true")['is_correct'])
        progress = self.student.progress_ids
        self.assertRecordValues(progress, [{
            'smart_score': 12, 'answer_count': 4, 'correct_count': 2, 'accuracy': 50,
        }])
        answers = self.env['school.answer'].search([('student_id', '=', self.student.id)])
        self.assertEqual(len(answers), 4)
        self.assertEqual(answers.sorted('id')[1].given_answer, "5")

    def test_mastery(self):
        practice = self._practice()
        results = [practice.submit_practice_answer(self.input_q.id, "2") for _i in range(30)]
        mastered = [r for r in results if r['just_mastered']]
        self.assertEqual(len(mastered), 1)
        self.assertEqual(results[-1]['smart_score'], 100)
        self.assertTrue(self.student.progress_ids.is_mastered)
        self.assertEqual(self.student.mastered_count, 1)
        self.assertEqual(self.student.xp, 30 * 10 + 50)
        # a wrong answer lowers the score, the skill stays mastered
        self.assertEqual(practice.submit_practice_answer(self.input_q.id, "3")['smart_score'], 88)
        self.assertTrue(self.student.progress_ids.is_mastered)

    def test_difficulty_follows_the_score(self):
        practice = self._practice()
        for _i in range(6):
            practice.submit_practice_answer(self.input_q.id, "2")
        self.assertEqual(self.student.progress_ids.smart_score, 57)
        self.assertEqual(
            practice.get_practice_question(self.skill.id)['question']['id'], self.choice_q.id)

    def test_streak(self):
        practice = self._practice()
        with freeze_time('2026-03-01 10:00:00'):
            practice.submit_practice_answer(self.input_q.id, "2")
            practice.submit_practice_answer(self.input_q.id, "2")
        self.assertEqual((self.student.streak_days, self.student.last_practice_date), (1, date(2026, 3, 1)))
        with freeze_time('2026-03-02 10:00:00'):
            practice.submit_practice_answer(self.input_q.id, "2")
            self.assertEqual(practice.get_practice_home()['student']['streak_days'], 2)
        with freeze_time('2026-03-05 10:00:00'):
            self.assertEqual(practice.get_practice_home()['student']['streak_days'], 0)
            practice.submit_practice_answer(self.input_q.id, "2")
        self.assertEqual(self.student.streak_days, 1)

    def test_question_checks(self):
        with self.assertRaises(ValidationError):
            self.env['school.question'].create({
                'skill_id': self.skill.id, 'prompt': "?", 'question_type': 'choice',
                'choice_ids': [(0, 0, {'text': "a"}), (0, 0, {'text': "b"})]})
        with self.assertRaises(ValidationError):
            self.env['school.question'].create({
                'skill_id': self.skill.id, 'prompt': "?", 'question_type': 'input',
                'answer_text': " | "})

    def test_class_of_another_stage(self):
        with self.assertRaises(ValidationError):
            self.other_student.write({'stage_id': self.other_stage.id, 'class_id': self.school_class.id})

    def test_create_login(self):
        student = self.env['school.student'].create({'name': "Ali", 'stage_id': self.stage.id})
        student.action_create_user()
        self.assertEqual(student.user_id.login, student.code.lower())
        self.assertTrue(student.user_id.has_group('smart_school.school_group_student'))
        self.assertEqual(
            student.user_id.action_id.id, self.env.ref('smart_school.school_practice_action').id)
        with self.assertRaises(UserError):
            student.action_create_user()

    def test_recorded_audio(self):
        mp3 = b"ID3" + b"\0" * 100
        self.input_q.audio = {'content': BinaryBytes(mp3), 'filename': "question.mp3"}
        question = self._practice().get_practice_question(self.skill.id)['question']
        self.assertEqual(
            question['audio'], "data:audio/mpeg;base64," + base64.b64encode(mp3).decode())
        with self.assertRaises(ValidationError):
            self.input_q.audio = {'content': BinaryBytes(mp3), 'filename': "notes.pdf"}

    def test_duration_saved(self):
        self._practice().submit_practice_answer(self.input_q.id, "2", 12.4)
        answer = self.env['school.answer'].search([('question_id', '=', self.input_q.id)], limit=1)
        self.assertEqual(answer.duration, 12)

    def test_duration_clamped(self):
        Answer = self.env['school.answer']
        for given, expected in ((-5, 0), (9999, 600), ("x", 0), (True, 0), (None, 0)):
            with self.subTest(given=given):
                self._practice().submit_practice_answer(self.input_q.id, "2", given)
                self.assertEqual(Answer.search([], limit=1).duration, expected)
        self._practice().submit_practice_answer(self.input_q.id, "2")
        self.assertEqual(Answer.search([], limit=1).duration, 0)

    def test_avg_duration(self):
        self._practice().submit_practice_answer(self.input_q.id, "2", 10)
        self._practice().submit_practice_answer(self.input_q.id, "3", 20)
        progress = self.env['school.skill.progress'].search(
            [('student_id', '=', self.student.id), ('skill_id', '=', self.skill.id)])
        self.assertEqual(progress.avg_duration, 15)
