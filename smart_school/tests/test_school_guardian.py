from odoo import Command
from odoo.exceptions import AccessError, UserError
from odoo.tests import HttpCase, new_test_user, tagged

from .common import SchoolCommon


@tagged('post_install', '-at_install')
class TestSchoolGuardian(SchoolCommon):

    def test_create_guardian_account(self):
        self.student.write({'guardian_name': "Hassan", 'guardian_phone': "+20 100 000 0000"})
        action = self.student.with_user(self.teacher).action_create_guardian_user()
        guardian = self.student.guardian_ids
        self.assertEqual(guardian.name, "Hassan")
        self.assertEqual(guardian.phone, "+20 100 000 0000")
        user = guardian.user_ids
        self.assertEqual(len(user), 1)
        self.assertTrue(user._is_portal())
        self.assertTrue(user.login.startswith("par"))
        self.assertEqual((action['res_model'], action['res_id']), ('res.users', user.id))
        # once the guardian has a user, there is nothing more to create
        with self.assertRaises(UserError):
            self.student.with_user(self.teacher).action_create_guardian_user()

    def test_guardian_account_needs_a_name(self):
        with self.assertRaises(UserError):
            self.student.with_user(self.teacher).action_create_guardian_user()

    def test_existing_guardian_gets_the_account(self):
        parent = self.env['res.partner'].create({'name': "Mona"})
        self.student.guardian_ids = parent
        self.student.with_user(self.teacher).action_create_guardian_user()
        self.assertEqual(self.student.guardian_ids, parent)
        self.assertTrue(parent.user_ids)

    def test_guardian_reads_only_their_children(self):
        guardian = new_test_user(self.env, 'guardian_test', groups='base.group_portal')
        self.student.guardian_ids = guardian.partner_id
        Student = self.env['school.student'].with_user(guardian)
        self.assertEqual(Student.search([]), self.student)
        self.student.with_user(guardian).check_access('read')
        with self.assertRaises(AccessError):
            self.other_student.with_user(guardian).check_access('read')
        with self.assertRaises(AccessError):
            self.student.with_user(guardian).write({'notes': "x"})

    def test_profile_data(self):
        data = self.student._profile_data()
        self.assertEqual(data['student']['name'], "Sara")
        self.assertIn('last_practice', data['student'])
        self.assertEqual(data['left'], data['total'])


@tagged('post_install', '-at_install')
class TestSchoolGuardianPortal(HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.guardian = new_test_user(cls.env, 'guardian_portal', groups='base.group_portal')
        stage = cls.env.ref('smart_school.stage_grade_1')
        cls.child, cls.stranger = cls.env['school.student'].create([
            {'name': "Child One", 'stage_id': stage.id,
             'guardian_ids': [Command.set(cls.guardian.partner_id.ids)]},
            {'name': "Not Mine", 'stage_id': stage.id},
        ])

    def test_children_pages(self):
        self.authenticate('guardian_portal', 'guardian_portal')
        response = self.url_open('/my/children')
        self.assertEqual(response.status_code, 200)
        self.assertIn("Child One", response.text)
        self.assertNotIn("Not Mine", response.text)
        response = self.url_open(f'/my/children/{self.child.id}')
        self.assertEqual(response.status_code, 200)
        self.assertIn("Child One", response.text)
        self.assertEqual(self.url_open(f'/my/children/{self.stranger.id}').status_code, 404)
        missing = self.env['school.student'].search([], order='id desc', limit=1).id + 1000
        self.assertEqual(self.url_open(f'/my/children/{missing}').status_code, 404)

    def test_children_needs_login(self):
        response = self.url_open('/my/children', allow_redirects=False)
        self.assertIn(response.status_code, (302, 303))
