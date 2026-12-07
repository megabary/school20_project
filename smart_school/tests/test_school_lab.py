import json

from odoo.exceptions import ValidationError
from odoo.tests import Form, tagged

from odoo.addons.smart_school.sample_content import create_lab_content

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
            'lab_prediction': "In which jar will the candle burn brighter?",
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

    def _choices(self, question):
        right_p = question.lab_prediction_choice_ids.filtered('is_correct')
        right_c = question.lab_conclusion_choice_ids.filtered('is_correct')
        return (right_p, question.lab_prediction_choice_ids - right_p,
                right_c, question.lab_conclusion_choice_ids - right_c)

    def test_lab_grading(self):
        question = self._new_lab()
        right_p, wrong_p, right_c, _wrong_c = self._choices(question)
        self.assertTrue(question._check_given_answer(
            {'prediction': wrong_p[0].id, 'conclusion': right_c.id}))
        self.assertFalse(question._lab_prediction_correct(
            {'prediction': wrong_p[0].id, 'conclusion': right_c.id}))
        self.assertTrue(question._lab_prediction_correct(
            {'prediction': right_p.id, 'conclusion': right_c.id}))
        # the right prediction sent as the conclusion is not a conclusion
        self.assertFalse(question._check_given_answer(
            {'prediction': right_p.id, 'conclusion': right_p.id}))
        for answer in ({'prediction': self.choice_q.choice_ids[0].id,
                        'conclusion': self.choice_q.choice_ids[0].id},
                       {'prediction': str(right_p.id), 'conclusion': str(right_c.id)},
                       {'prediction': True, 'conclusion': True}, None, [], "x"):
            with self.subTest(answer=answer):
                self.assertFalse(question._check_given_answer(answer))
                self.assertFalse(question._lab_prediction_correct(answer))

    def test_lab_payload_hides_answers(self):
        question = self._new_lab()
        payload = question._format_for_practice()
        self.assertNotIn('is_correct', json.dumps(payload['lab']))
        self.assertEqual(payload['choices'], [])
        lab = payload['lab']
        self.assertEqual(lab['prediction']['prompt'], question.lab_prediction)
        self.assertEqual({c['id'] for c in lab['prediction']['choices']},
                         set(question.lab_prediction_choice_ids.ids))
        self.assertEqual({c['id'] for c in lab['conclusion']['choices']},
                         set(question.lab_conclusion_choice_ids.ids))
        self.assertEqual([v['content'] for v in lab['vessels']],
                         ['oxygen', 'nitrogen', 'carbon_dioxide'])
        self.assertEqual([a['action'] for a in lab['actions']], ['collect_gas', 'candle'])
        self.assertEqual(lab['actions'][1]['vessel_ids'], question.lab_vessel_ids.ids)
        self.assertEqual(self.choice_q._format_for_practice()['lab'], {})

    def test_lab_submit_records_prediction(self):
        question = self._new_lab()
        right_p, _wrong_p, right_c, wrong_c = self._choices(question)
        Student = self.env['school.student'].with_user(self.student_user)
        result = Student.submit_practice_answer(
            question.id, {'prediction': right_p.id, 'conclusion': wrong_c[0].id})
        self.assertFalse(result['is_correct'])
        self.assertTrue(result['prediction_correct'])
        self.assertEqual(result['correct_answer'], right_c.text)
        answer = self.env['school.answer'].search([('question_id', '=', question.id)])
        self.assertTrue(answer.prediction_correct)
        self.assertIn(right_p.text, answer.given_answer)
        self.assertIn(wrong_c[0].text, answer.given_answer)
        result = Student.submit_practice_answer(self.choice_q.id, self.choice_q.choice_ids[0].id)
        self.assertFalse(result['prediction_correct'])

    def test_lab_form_view(self):
        with Form(self.env['school.question'].with_user(self.teacher)) as form:
            form.skill_id = self.lab_skill
            form.question_type = 'lab'
            form.prompt = "Breathe into a bag."
            with form.lab_vessel_ids.new() as vessel:
                vessel.kind = 'bag'
                vessel.content = 'empty'
            with form.lab_action_ids.new() as action:
                action.action = 'blow'
            form.lab_prediction = "What fills the bag?"
            form.lab_conclusion = "What do we breathe out?"
            for field, texts in (('lab_prediction_choice_ids', ("Exhaled air", "Water")),
                                 ('lab_conclusion_choice_ids', ("Air", "Sand"))):
                for index, text in enumerate(texts):
                    with getattr(form, field).new() as choice:
                        choice.text = text
                        choice.is_correct = not index
        question = form.record
        self.assertEqual(question.lab_prediction_choice_ids.mapped('lab_step'),
                         ['prediction', 'prediction'])
        self.assertEqual(question.lab_conclusion_choice_ids.mapped('text'), ["Air", "Sand"])
        self.assertEqual(question.lab_action_ids._target_vessels(), question.lab_vessel_ids)

    def test_lab_content(self):
        skill = self.env['school.skill'].search([('code', '=', 'SC.4')])
        self.assertEqual(skill.stage_id, self.env.ref('smart_school.stage_grade_7'))
        self.assertEqual(skill.subject_id, self.env.ref('smart_school.subject_science'))
        self.assertEqual(sorted(skill.question_ids.mapped('question_type')),
                         ['explain', 'lab', 'lab', 'lab', 'true_false', 'true_false'])
        labs = skill.question_ids.filtered(lambda q: q.question_type == 'lab')
        self.assertEqual([lab.lab_action_ids.mapped('action') for lab in labs],
                         [['collect_gas', 'candle'], ['candle', 'limewater'], ['blow', 'limewater']])
        burning = labs[1]
        self.assertEqual(burning.lab_action_ids[0]._target_vessels(), burning.lab_vessel_ids[:1])
        create_lab_content(self.env)
        self.assertEqual(self.env['school.skill'].search_count([('code', '=', 'SC.4')]), 1)

    def test_lab_vessels_changed_after_actions(self):
        question = self._new_lab()
        with self.assertRaises(ValidationError):
            question.write({'lab_vessel_ids': [
                (1, vessel.id, {'kind': 'bag'}) for vessel in question.lab_vessel_ids]})
        targeted = self._new_lab()
        targeted.lab_action_ids[1].vessel_ids = targeted.lab_vessel_ids[:1]
        with self.assertRaises(ValidationError):
            targeted.write({'lab_vessel_ids': [(1, targeted.lab_vessel_ids[0].id, {'kind': 'bag'})]})
