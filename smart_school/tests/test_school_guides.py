from odoo.tests import tagged
from odoo.tools import file_open

from .common import SchoolCommon

GUIDES = {
    'student': ("دليل الطالب", 'school_group_student'),
    'teacher': ("دليل المعلم", 'school_group_teacher'),
    'guardian': ("دليل ولي الأمر", 'school_group_teacher'),
}


@tagged('post_install', '-at_install')
class TestSchoolGuides(SchoolCommon):

    def test_guide_files(self):
        for key, (title, _group) in GUIDES.items():
            with self.subTest(guide=key), file_open(f'smart_school/static/guides/{key}.html') as guide:
                html = guide.read()
                self.assertIn(f"<h1>{title}</h1>", html)
                self.assertIn('dir="rtl"', html)

    def test_guide_menus(self):
        parent = self.env.ref('smart_school.school_guide_menu')
        for key, (_title, group) in GUIDES.items():
            with self.subTest(guide=key):
                menu = self.env.ref(f'smart_school.school_guide_{key}_menu')
                self.assertEqual(menu.parent_id, parent)
                self.assertEqual(menu.action.url, f'/smart_school/static/guides/{key}.html')
                self.assertIn(self.env.ref(f'smart_school.{group}'), menu.group_ids)

    def test_student_sees_only_the_student_guide(self):
        student_user = self.student.user_id
        visible = self.env['ir.ui.menu'].with_user(student_user)._visible_menu_ids()
        self.assertIn(self.env.ref('smart_school.school_guide_student_menu').id, visible)
        self.assertNotIn(self.env.ref('smart_school.school_guide_teacher_menu').id, visible)

    def test_guardian_portal_links_the_guide(self):
        children_page = self.env.ref('smart_school.portal_my_children')
        self.assertIn('/smart_school/static/guides/guardian.html', children_page.arch)
