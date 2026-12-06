from odoo.exceptions import ValidationError
from odoo.tests import tagged

from odoo.addons.smart_school.sample_content import create_division_science_content

from .common import SchoolCommon


@tagged('post_install', '-at_install')
class TestSchoolDivision(SchoolCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.division_skill = cls.env['school.skill'].create({
            'name': "Test division",
            'subject_id': cls.env.ref('smart_school.subject_math').id,
            'stage_id': cls.stage.id,
        })
        cls.division_q = cls.env['school.question'].create({
            'skill_id': cls.division_skill.id,
            'question_type': 'long_division',
            'prompt': "875 ÷ 7",
            'dividend': 875,
            'divisor': 7,
        })

    def _right_steps(self, question=None):
        return [{'digit': str(step['digit']), 'product': str(step['product']),
                 'difference': str(step['difference'])}
                for step in (question or self.division_q)._division_steps()]

    def _new(self, dividend, divisor):
        return self.env['school.question'].create({
            'skill_id': self.division_skill.id, 'question_type': 'long_division',
            'prompt': f"{dividend} ÷ {divisor}", 'dividend': dividend, 'divisor': divisor})

    def test_steps(self):
        self.assertEqual(
            [(s['partial'], s['digit'], s['product'], s['difference'], s['end_col'])
             for s in self.division_q._division_steps()],
            [(8, 1, 7, 1, 0), (17, 2, 14, 3, 1), (35, 5, 35, 0, 2)])

    def test_steps_zero_and_two_digit_divisor(self):
        self.assertEqual(
            [(s['partial'], s['digit'], s['product'], s['difference'])
             for s in self._new(612, 3)._division_steps()],
            [(6, 2, 6, 0), (1, 0, 0, 1), (12, 4, 12, 0)])
        self.assertEqual(
            [(s['partial'], s['digit'], s['end_col']) for s in self._new(1350, 25)._division_steps()],
            [(135, 5, 2), (100, 4, 3)])

    def test_constraints(self):
        for dividend, divisor in ((5, 7), (100, 0), (10_000_000, 3), (5000, 1000)):
            with self.subTest(dividend=dividend, divisor=divisor), self.assertRaises(ValidationError):
                self._new(dividend, divisor)

    def test_payload_hides_the_answer(self):
        question = self._practice().get_practice_question(self.division_skill.id)['question']
        self.assertEqual(question['division'],
                         {'dividend': "875", 'divisor': "7", 'steps': [{'end_col': 0}, {'end_col': 1}, {'end_col': 2}]})
        self.assertEqual(self.input_q._format_for_practice()['division'], {})

    def test_check_step(self):
        practice = self._practice()
        self.assertEqual(
            practice.check_division_step(self.division_q.id, 1,
                                         {'digit': "2", 'product': "١٤", 'difference': "4"}),
            {'digit': True, 'product': True, 'difference': False})
        self.assertEqual(
            practice.check_division_step(self.division_q.id, 9, {'digit': "2"}),
            {'digit': False, 'product': False, 'difference': False})

    def test_submit(self):
        practice = self._practice()
        right = {'steps': self._right_steps(), 'remainder': "0", 'mistakes': 0}
        result = practice.submit_practice_answer(self.division_q.id, right)
        self.assertTrue(result['is_correct'])
        self.assertEqual([s['digit'] for s in result['division_solution']], [1, 2, 5])
        self.assertIn("125", result['correct_answer'])
        with_mistakes = {**right, 'mistakes': 2}
        self.assertFalse(practice.submit_practice_answer(self.division_q.id, with_mistakes)['is_correct'])
        wrong_remainder = {**right, 'remainder': "1"}
        self.assertFalse(practice.submit_practice_answer(self.division_q.id, wrong_remainder)['is_correct'])
        for bad in (None, "125", {'steps': "x"}, {'steps': [], 'remainder': "0", 'mistakes': 0},
                    {**right, 'mistakes': "x"}):
            with self.subTest(answer=bad):
                self.assertFalse(practice.submit_practice_answer(self.division_q.id, bad)['is_correct'])

    def test_sample_content(self):
        skill = self.env['school.skill'].search([('code', '=', 'M.5')])
        self.assertEqual(skill.stage_id, self.env.ref('smart_school.stage_grade_4'))
        self.assertEqual(set(skill.question_ids.mapped('question_type')), {'long_division'})
        self.assertEqual(set(skill.question_ids.mapped('difficulty')), {'1', '2', '3'})
        science = self.env.ref('smart_school.subject_science')
        self.assertEqual(science.with_context(lang='ar_001').name, "العلوم")
        skills = self.env['school.skill'].search([('subject_id', '=', science.id)])
        self.assertGreaterEqual(len(skills), 3)
        self.assertTrue(all(len(skill.question_ids) >= 6 for skill in skills))
        count = self.env['school.question'].search_count([])
        create_division_science_content(self.env)
        self.assertEqual(self.env['school.question'].search_count([]), count)
