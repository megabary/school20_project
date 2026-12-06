from freezegun import freeze_time

from odoo import fields
from odoo.tests import tagged

from .common import SchoolCommon


@tagged('post_install', '-at_install')
class TestSchoolProfile(SchoolCommon):

    def _answer(self, right=True, times=1):
        practice = self._practice()
        for _i in range(times):
            result = practice.submit_practice_answer(self.input_q.id, "2" if right else "3")
        return result

    def _progress(self):
        return self.student.progress_ids.filtered(lambda progress: progress.skill_id == self.skill)

    def test_countdown(self):
        self.assertEqual(
            self._practice().get_practice_question(self.skill.id)['progress'],
            {'answer_count': 0, 'to_mastery': 16, 'is_mastered': False})
        result = self._answer(times=6)
        self.assertEqual(result['smart_score'], 57)
        self.assertEqual(result['progress'],
                         {'answer_count': 6, 'to_mastery': 10, 'is_mastered': False})
        self.assertEqual(self._answer(right=False)['progress']['to_mastery'], 11)

    def test_countdown_after_mastery(self):
        self._answer(times=16)
        self.assertEqual(self._progress().smart_score, 100)
        # mastery stays after a mistake: nothing is left to do
        result = self._answer(right=False)
        self.assertEqual(result['progress'],
                         {'answer_count': 17, 'to_mastery': 0, 'is_mastered': True})

    def test_mastered_date_set_once(self):
        with freeze_time('2026-03-01 10:00:00'):
            self._answer(times=15)
        self.assertFalse(self._progress().mastered_date)
        with freeze_time('2026-03-02 10:00:00'):
            self._answer()
            self._answer(right=False, times=3)
        with freeze_time('2026-03-05 10:00:00'):
            self._answer(times=5)
        self.assertEqual(self._progress().mastered_date,
                         fields.Datetime.to_datetime('2026-03-02 10:00:00'))

    def test_replay_sets_mastered_date(self):
        self._answer(times=16)
        progress = self._progress()
        progress.write({'mastered_date': False, 'is_mastered': False})
        progress._replay_answers()
        self.assertTrue(progress.is_mastered)
        last = self.env['school.answer'].search(
            [('student_id', '=', self.student.id), ('score_after', '=', 100)], order='id', limit=1)
        self.assertEqual(progress.mastered_date, last.create_date)

    def test_profile(self):
        with freeze_time('2026-03-02 10:00:00'):
            self._answer(times=16)
        self._practice().submit_practice_answer(self.map_q.id, {})
        profile = self._practice().get_practice_profile()
        skills = self.env['school.skill'].search(
            [('stage_id', '=', self.stage.id), ('question_ids', '!=', False)])
        self.assertEqual(profile['student']['name'], "Sara")
        self.assertEqual(profile['student']['class'], "1-A")
        self.assertEqual((profile['total'], profile['mastered'], profile['left']),
                         (len(skills), 1, len(skills) - 1))
        math = next(s for s in profile['subjects'] if s['name'] == "Mathematics")
        self.assertEqual(math['mastered'], 1)
        self.assertEqual(sum(s['total'] for s in profile['subjects']), len(skills))
        self.assertEqual(len(profile['record']), 1)
        self.assertEqual(profile['record'][0]['name'], "Test addition")
        self.assertEqual(profile['record'][0]['date'], '2026-03-02')
        self.assertEqual([(s['name'], s['score'], s['left']) for s in profile['in_progress']],
                         [("Test map", 0, 16)])

    def test_profile_without_class_or_practice(self):
        self.student.class_id = False
        profile = self._practice().get_practice_profile()
        self.assertEqual(profile['student']['class'], "")
        self.assertEqual(profile['mastered'], 0)
        self.assertEqual(profile['left'], profile['total'])
        self.assertEqual((profile['record'], profile['in_progress']), ([], []))

    def test_fill_mastered_dates(self):
        self._answer(times=18)
        answers = self.env['school.answer'].search(
            [('student_id', '=', self.student.id)], order='id')
        # one day per answer: the 16th brought the score to 100
        for day, answer in enumerate(answers, start=1):
            self.env.cr.execute("UPDATE school_answer SET create_date = %s WHERE id = %s",
                                (f'2026-03-{day:02d} 10:00:00', answer.id))
        answers.invalidate_recordset(['create_date'])
        progress = self._progress()
        progress.mastered_date = False
        self.env['school.skill.progress']._fill_mastered_dates()
        self.assertEqual(progress.mastered_date,
                         fields.Datetime.to_datetime('2026-03-16 10:00:00'))

    def test_teacher_counts(self):
        self._answer(times=16)
        self._practice().submit_practice_answer(self.map_q.id, {})
        profile = self._practice().get_practice_profile()
        student = self.student.with_user(self.teacher)
        self.assertEqual((student.skill_count, student.skills_left),
                         (profile['total'], profile['left']))
        self.assertEqual(student.mastered_progress_ids.skill_id, self.skill)
