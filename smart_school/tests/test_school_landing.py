from odoo.tests import HttpCase, tagged


@tagged('post_install', '-at_install')
class TestSchoolLanding(HttpCase):

    def test_public_page_in_arabic(self):
        response = self.url_open('/smart-school')
        self.assertEqual(response.status_code, 200)
        self.assertIn('dir="rtl"', response.text)
        self.assertIn("المدرسة الذكية", response.text)
        self.assertIn('href="/web/login"', response.text)

    def test_public_page_in_english(self):
        response = self.url_open('/smart-school?lang=en')
        self.assertEqual(response.status_code, 200)
        self.assertIn('dir="ltr"', response.text)
        self.assertIn("Smart School", response.text)
        self.assertNotIn("المدرسة الذكية</h1>", response.text)
        self.assertIn("kindergarten to grade nine", response.text)
        self.assertNotIn("grade six", response.text)

    def test_counts(self):
        skills = self.env['school.skill'].search_count([('question_ids', '!=', False)])
        response = self.url_open('/smart-school?lang=en')
        self.assertIn(f'data-count="{skills}"', response.text)
