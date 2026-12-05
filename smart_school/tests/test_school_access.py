from odoo.exceptions import AccessError
from odoo.tests import tagged

from .common import SchoolCommon


@tagged('post_install', '-at_install')
class TestSchoolAccess(SchoolCommon):

    def test_student_cannot_read_answers(self):
        with self.assertRaises(AccessError):
            self.input_q.with_user(self.student_user).read(['answer_text'])
        with self.assertRaises(AccessError):
            self.choice_q.choice_ids.with_user(self.student_user).read(['is_correct'])

    def test_student_reads_only_own_records(self):
        self._practice().submit_practice_answer(self.input_q.id, "2")
        self._practice(self.other_student_user).submit_practice_answer(self.input_q.id, "2")
        Student = self.env['school.student'].with_user(self.student_user)
        self.assertEqual(Student.search([]), self.student)
        Progress = self.env['school.skill.progress'].with_user(self.student_user)
        self.assertEqual(Progress.search([]).student_id, self.student)
        Answer = self.env['school.answer'].with_user(self.student_user)
        self.assertEqual(Answer.search([]).student_id, self.student)
        with self.assertRaises(AccessError):
            self.student.with_user(self.student_user).write({'xp': 1000})

    def test_teacher(self):
        Student = self.env['school.student'].with_user(self.teacher)
        # the database may hold other students than the test ones
        self.assertLessEqual(self.student + self.other_student, Student.search([]))
        question = self.env['school.question'].with_user(self.teacher).create({
            'skill_id': self.skill.id, 'prompt': "5 + 5 = ?", 'question_type': 'input',
            'answer_text': "10"})
        self.assertTrue(question)
        with self.assertRaises(AccessError):
            self.env['school.stage'].with_user(self.teacher).create({'name': "X", 'code': 'X'})
