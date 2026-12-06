from odoo.tests import TransactionCase, tagged
from odoo.tools.misc import file_open
from odoo.tools.translate import PoFileReader, get_po_paths


@tagged('post_install', '-at_install')
class TestSchoolTranslation(TransactionCase):

    def test_po_is_complete(self):
        paths = list(get_po_paths('smart_school', 'ar_001'))
        self.assertTrue(paths)
        for path in paths:
            self.assertFalse([row['src'] for row in PoFileReader(path) if not row['value']])

    def test_menu_is_arabic(self):
        menu = self.env.ref('smart_school.school_menu_root')
        self.assertEqual(menu.with_context(lang='ar_001').name, "المدرسة الذكية")

    def test_guide_menu(self):
        action = self.env.ref('smart_school.school_guide_action')
        self.assertEqual(action.url, '/smart_school/static/description/index.html')
        with file_open('smart_school/static/description/index.html') as guide:
            self.assertIn("SmartScore", guide.read())
        menu = self.env.ref('smart_school.school_guide_menu')
        self.assertEqual(menu.with_context(lang='ar_001').name, "دليل الاستخدام")
