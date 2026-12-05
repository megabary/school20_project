import json

from odoo.exceptions import AccessError, ValidationError
from odoo.tests import tagged
from odoo.tools import mute_logger

from odoo.addons.smart_school.sample_content import create_social_studies_content

from .common import PNG_1PX, SchoolCommon


@tagged('post_install', '-at_install')
class TestSchoolMap(SchoolCommon):

    def test_map_needs_image_and_two_spots(self):
        vals = {'skill_id': self.map_skill.id, 'question_type': 'map_label', 'prompt': "Map"}
        with self.assertRaises(ValidationError):
            self.env['school.question'].create({
                **vals, 'zone_ids': [(0, 0, {'label': "A", 'pos_x': 1, 'pos_y': 1}),
                                     (0, 0, {'label': "B", 'pos_x': 2, 'pos_y': 2})]})
        with self.assertRaises(ValidationError):
            self.env['school.question'].create({
                **vals, 'image': PNG_1PX,
                'zone_ids': [(0, 0, {'label': "A", 'pos_x': 1, 'pos_y': 1})]})

    def test_spot_position_range(self):
        for vals in ({'pos_x': 100.5}, {'pos_y': -1}):
            with self.subTest(vals=vals), mute_logger('odoo.sql_db'), \
                    self.assertRaises(Exception), self.cr.savepoint():
                self.map_q.zone_ids[0].write(vals)
                self.env.flush_all()

    def test_distractor_list(self):
        self.assertEqual(self.map_q._distractor_list(), ["Atlas"])

    def test_student_cannot_read_spots(self):
        zones = self.map_q.zone_ids
        with self.assertRaises(AccessError):
            zones.with_user(self.student_user).read(['label'])
        self.assertEqual(len(zones.with_user(self.teacher).read(['label'])), 3)

    # ------------------------------------------------------------
    # PRACTICE
    # ------------------------------------------------------------

    def _right_answer(self, question=None):
        """ The right answer, as the practice screen sends it: ids as strings. """
        return {str(zone.id): zone.label for zone in (question or self.map_q).zone_ids}

    def _submit(self, answer, question=None):
        return self._practice().submit_practice_answer((question or self.map_q).id, answer)

    def test_map_payload_hides_labels(self):
        question = self._practice().get_practice_question(self.map_skill.id)['question']
        self.assertEqual(question['type'], 'map_label')
        self.assertEqual([set(zone) for zone in question['zones']], [{'id', 'number', 'x', 'y'}] * 3)
        self.assertEqual([zone['number'] for zone in question['zones']], [1, 2, 3])
        self.assertEqual(
            [(zone['x'], zone['y']) for zone in question['zones']], [(40, 50), (60, 45), (70, 20)])
        self.assertEqual(
            sorted(question['cards']), sorted(["Nile", "Red Sea", "نهر الفرات", "Atlas"]))
        self.assertNotIn("Nile", json.dumps(question['zones']))

    def test_other_types_have_no_zones(self):
        question = self.input_q._format_for_practice()
        self.assertEqual((question['zones'], question['cards']), ([], []))

    def test_map_all_right(self):
        answer = self._right_answer()
        answer[str(self.map_q.zone_ids[2].id)] = "نَهر الفُرات"
        result = self._submit(answer)
        self.assertTrue(result['is_correct'])
        self.assertTrue(all(zone['is_correct'] for zone in result['zone_results']))
        self.assertTrue(result['correct_answer'].startswith("1: Nile"))
        answer_record = self.env['school.answer'].search(
            [('question_id', '=', self.map_q.id)], limit=1)
        self.assertTrue(answer_record.given_answer.startswith("1: Nile"))

    def test_map_one_wrong(self):
        nile, sea, _river = self.map_q.zone_ids
        answer = self._right_answer()
        answer[str(nile.id)], answer[str(sea.id)] = "Red Sea", "Nile"
        result = self._submit(answer)
        self.assertFalse(result['is_correct'])
        wrong = [zone for zone in result['zone_results'] if not zone['is_correct']]
        self.assertEqual(
            [(zone['id'], zone['number'], zone['label']) for zone in wrong],
            [(nile.id, 1, "Nile"), (sea.id, 2, "Red Sea")])

    def test_map_bad_answers(self):
        nile = self.map_q.zone_ids[0]
        missing = self._right_answer()
        del missing[str(nile.id)]
        distractor = {**self._right_answer(), str(nile.id): "Atlas"}
        unknown = {**missing, "999999": "Nile"}
        not_a_text = {**self._right_answer(), str(nile.id): 12}
        for answer in (missing, distractor, unknown, not_a_text, {"x": "Nile"}, "Nile", None,
                       [1, 2]):
            with self.subTest(answer=answer):
                self.assertFalse(self._submit(answer)['is_correct'])

    def test_map_duplicate_labels(self):
        self.map_q.zone_ids[1].label = "Nile"
        nile, other, river = self.map_q.zone_ids
        self.assertTrue(self._submit(
            {str(nile.id): "Nile", str(other.id): "Nile", str(river.id): "نهر الفرات"}
        )['is_correct'])

    def test_map_without_spots_is_never_right(self):
        self.map_q.zone_ids.unlink()
        self.assertFalse(self.map_q._check_given_answer({}))

    def test_other_types_have_no_zone_results(self):
        self.assertEqual(
            self._practice().submit_practice_answer(self.input_q.id, "2")['zone_results'], [])

    # ------------------------------------------------------------
    # SAMPLE CONTENT
    # ------------------------------------------------------------

    def test_social_studies_sample(self):
        skills = self.env['school.skill'].search([('code', 'in', ['S.1', 'S.2'])])
        self.assertEqual(len(skills), 2)
        self.assertEqual(skills.stage_id, self.env.ref('smart_school.stage_grade_5'))
        self.assertEqual(skills.subject_id, self.env.ref('smart_school.subject_social'))
        map_skill = skills.filtered(lambda skill: skill.code == 'S.1')
        self.assertEqual(map_skill.with_context(lang='ar_001').name, "خريطة الوطن العربي")
        questions = map_skill.question_ids
        self.assertGreaterEqual(len(questions), 3)
        self.assertEqual(set(questions.mapped('question_type')), {'map_label'})
        self.assertTrue(all(question.image for question in questions))
        self.assertTrue(all(len(question.zone_ids) >= 2 for question in questions))
        self.assertTrue(all(
            0 <= zone.pos_x <= 100 and 0 <= zone.pos_y <= 100 for zone in questions.zone_ids))
        terms = skills - map_skill
        self.assertGreaterEqual(len(terms.question_ids), 6)

    def test_social_studies_idempotent(self):
        count = self.env['school.question'].search_count([])
        create_social_studies_content(self.env)
        self.assertEqual(self.env['school.question'].search_count([]), count)
