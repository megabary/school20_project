from odoo.exceptions import ValidationError
from odoo.tests import tagged

from odoo.addons.smart_school.sample_content import create_puzzle_content

from .common import PNG_1PX, SchoolCommon


@tagged('post_install', '-at_install')
class TestSchoolPuzzle(SchoolCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.puzzle_skill = cls.env['school.skill'].create({
            'name': "Test puzzle",
            'subject_id': cls.env.ref('smart_school.subject_math').id,
            'stage_id': cls.stage.id,
        })
        cls.puzzle_q = cls.env['school.question'].create({
            'skill_id': cls.puzzle_skill.id,
            'question_type': 'map_puzzle',
            'prompt': "Put each country in its place",
            'image': PNG_1PX,
            'zone_ids': [
                (0, 0, {'label': label, 'pos_x': x, 'pos_y': y, 'piece_width': width,
                        'piece_image': PNG_1PX, 'sequence': sequence})
                for sequence, (label, x, y, width) in enumerate(
                    [("مصر", 40, 30, 20), ("السودان", 45, 60, 25)])
            ],
        })

    def _submit(self, answer):
        return self._practice().submit_practice_answer(self.puzzle_q.id, answer)

    def test_puzzle_needs_piece_images(self):
        vals = {'skill_id': self.puzzle_skill.id, 'question_type': 'map_puzzle',
                'prompt': "Puzzle", 'image': PNG_1PX}
        with self.assertRaises(ValidationError):
            self.env['school.question'].create({**vals, 'zone_ids': [
                (0, 0, {'label': "A", 'piece_image': PNG_1PX}),
                (0, 0, {'label': "B"}),
            ]})
        with self.assertRaises(ValidationError):
            self.env['school.question'].create({**vals, 'zone_ids': [
                (0, 0, {'label': "A", 'piece_image': PNG_1PX}),
            ]})
        with self.assertRaises(ValidationError):
            self.puzzle_q.image = False

    def test_puzzle_payload(self):
        question = self._practice().get_practice_question(self.puzzle_skill.id)['question']
        self.assertEqual(question['type'], 'map_puzzle')
        self.assertEqual([set(zone) for zone in question['zones']], [{'id', 'number', 'x', 'y'}] * 2)
        self.assertEqual(sorted(piece['label'] for piece in question['pieces']), ["السودان", "مصر"])
        for piece in question['pieces']:
            self.assertEqual(set(piece), {'label', 'image', 'width'})
            self.assertTrue(piece['image'].startswith("data:image/png;base64,"))
        self.assertEqual(sorted(piece['width'] for piece in question['pieces']), [20, 25])
        self.assertEqual(question['cards'], [])
        # the pieces tell nothing of their zone but their shape: no id, no position
        self.assertFalse(any(set(piece) & {'id', 'zone_id', 'x', 'y'} for piece in question['pieces']))

    def test_map_label_has_no_pieces(self):
        self.assertEqual(self.map_q._format_for_practice()['pieces'], [])

    def test_puzzle_answers(self):
        egypt, sudan = self.puzzle_q.zone_ids
        right = self._submit({str(egypt.id): "مصر", str(sudan.id): "السودان"})
        self.assertTrue(right['is_correct'])
        self.assertEqual(len(right['zone_results']), 2)
        wrong = self._submit({str(egypt.id): "السودان", str(sudan.id): "مصر"})
        self.assertFalse(wrong['is_correct'])
        self.assertEqual([zone['label'] for zone in wrong['zone_results'] if not zone['is_correct']],
                         ["مصر", "السودان"])
        self.assertFalse(self._submit({str(egypt.id): "مصر"})['is_correct'])

    # ------------------------------------------------------------
    # SAMPLE CONTENT
    # ------------------------------------------------------------

    def test_puzzle_sample(self):
        skill = self.env['school.skill'].search([('code', '=', 'S.4')])
        self.assertEqual(skill.with_context(lang='ar_001').name, "دول الوطن العربي")
        self.assertEqual(skill.stage_id, self.env.ref('smart_school.stage_grade_5'))
        questions = skill.question_ids
        self.assertEqual(len(questions), 5)
        self.assertEqual(set(questions.mapped('question_type')), {'map_puzzle'})
        self.assertEqual(set(questions.mapped('difficulty')), {'1', '2', '3'})
        self.assertTrue(all(questions.zone_ids.mapped('piece_image')))
        self.assertTrue(all(
            0 <= zone.pos_x <= 100 and 0 <= zone.pos_y <= 100 and 0 < zone.piece_width <= 100
            for zone in questions.zone_ids))
        full = questions.filtered(lambda question: question.difficulty == '3')
        self.assertEqual(len(full.zone_ids), 15)
        self.assertNotIn("فلسطين", full.zone_ids.mapped('label'))
        self.assertIn("فلسطين", questions.zone_ids.mapped('label'))

    def test_relief_sample(self):
        skill = self.env['school.skill'].search([('code', '=', 'S.5')])
        self.assertEqual(skill.with_context(lang='ar_001').name, "تضاريس الوطن العربي")
        types = set(skill.question_ids.mapped('question_type'))
        self.assertTrue({'map_label', 'choice', 'explain'} <= types)
        self.assertTrue(all(
            0 <= zone.pos_x <= 100 and 0 <= zone.pos_y <= 100
            for zone in skill.question_ids.zone_ids))
        for question in skill.question_ids.filtered(lambda q: q.question_type == 'explain'):
            with self.subTest(question=question.prompt):
                self.assertTrue(question._check_given_answer(question.model_answer))
                self.assertFalse(question._check_given_answer("لا أعرف"))

    def test_puzzle_sample_idempotent(self):
        count = self.env['school.question'].search_count([])
        create_puzzle_content(self.env)
        self.assertEqual(self.env['school.question'].search_count([]), count)
