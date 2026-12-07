from odoo.exceptions import ValidationError
from odoo.tests import tagged

from .common import SchoolCommon


@tagged('post_install', '-at_install')
class TestSchoolLab(SchoolCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.lab_skill = cls.env['school.skill'].create({
            'name': "Test air",
            'subject_id': cls.env.ref('smart_school.subject_science').id,
            'stage_id': cls.stage.id,
        })

    def _lab_vals(self, prediction_choices=None, conclusion_choices=None, **overrides):
        """ Return the values of experiment 1: a candle in jars of three gases. """
        prediction_choices = prediction_choices or [
            ("Oxygen", True), ("Nitrogen", False), ("Carbon dioxide", False)]
        conclusion_choices = conclusion_choices or [
            ("Oxygen helps burning", True), ("Nitrogen helps burning", False),
            ("No gas helps burning", False)]
        vals = {
            'skill_id': self.lab_skill.id,
            'question_type': 'lab',
            'prompt': "A burning candle goes into three jars.",
            'lab_vessel_ids': [(0, 0, {'kind': 'jar', 'content': content})
                               for content in ('oxygen', 'nitrogen', 'carbon_dioxide')],
            'lab_action_ids': [(0, 0, {'action': action}) for action in ('collect_gas', 'candle')],
            'lab_prediction': "In which jar will the candle keep burning?",
            'lab_conclusion': "Which gas helps burning?",
            'lab_prediction_choice_ids': [
                (0, 0, {'text': text, 'is_correct': ok, 'lab_step': 'prediction'})
                for text, ok in prediction_choices],
            'lab_conclusion_choice_ids': [
                (0, 0, {'text': text, 'is_correct': ok, 'lab_step': 'conclusion'})
                for text, ok in conclusion_choices],
        }
        vals.update(overrides)
        return vals

    def _new_lab(self, **overrides):
        return self.env['school.question'].create(self._lab_vals(**overrides))

    def test_stages_up_to_grade_nine(self):
        stages = [self.env.ref(f'smart_school.stage_grade_{n}') for n in (6, 7, 8, 9)]
        self.assertEqual([stage.code for stage in stages], ['G6', 'G7', 'G8', 'G9'])
        self.assertEqual([stage.sequence for stage in stages[1:]], [80, 90, 100])

    def test_lab_valid(self):
        question = self._new_lab()
        self.assertEqual(len(question.lab_prediction_choice_ids), 3)
        self.assertEqual(set(question.lab_prediction_choice_ids.mapped('lab_step')), {'prediction'})
        self.assertEqual(set(question.lab_conclusion_choice_ids.mapped('lab_step')), {'conclusion'})

    def test_lab_needs_its_parts(self):
        for broken in ({'lab_vessel_ids': []}, {'lab_action_ids': []},
                       {'lab_prediction': False}, {'lab_conclusion': False},
                       {'prediction_choices': [("Oxygen", True)]},
                       {'conclusion_choices': [("A", True), ("B", True)]},
                       {'conclusion_choices': [("A", False), ("B", False)]}):
            with self.subTest(broken=broken), self.assertRaises(ValidationError):
                self._new_lab(**broken)

    def test_lab_action_targets(self):
        question, other = self._new_lab(), self._new_lab()
        with self.assertRaises(ValidationError):
            question.lab_action_ids[1].vessel_ids = other.lab_vessel_ids[:1]
        with self.assertRaises(ValidationError):
            question.lab_action_ids = [(0, 0, {'action': 'blow'})]

    def test_target_vessels_default(self):
        question = self._new_lab()
        self.assertEqual(question.lab_action_ids[1]._target_vessels(), question.lab_vessel_ids)
        question.lab_action_ids[1].vessel_ids = question.lab_vessel_ids[:1]
        self.assertEqual(question.lab_action_ids[1]._target_vessels(), question.lab_vessel_ids[:1])

    def test_choice_question_turned_into_lab(self):
        question = self.env['school.question'].create({
            'skill_id': self.lab_skill.id, 'question_type': 'choice', 'prompt': "Which gas?",
            'choice_ids': [(0, 0, {'text': "Oxygen", 'is_correct': True}),
                           (0, 0, {'text': "Nitrogen"})],
        })
        with self.assertRaises(ValidationError):
            question.question_type = 'lab'
