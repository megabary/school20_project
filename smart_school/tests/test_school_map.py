from odoo.exceptions import AccessError, ValidationError
from odoo.tests import tagged
from odoo.tools import mute_logger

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
