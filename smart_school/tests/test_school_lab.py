from odoo.tests import tagged

from .common import SchoolCommon


@tagged('post_install', '-at_install')
class TestSchoolLab(SchoolCommon):

    def test_stages_up_to_grade_nine(self):
        stages = [self.env.ref(f'smart_school.stage_grade_{n}') for n in (6, 7, 8, 9)]
        self.assertEqual([stage.code for stage in stages], ['G6', 'G7', 'G8', 'G9'])
        self.assertEqual([stage.sequence for stage in stages[1:]], [80, 90, 100])
