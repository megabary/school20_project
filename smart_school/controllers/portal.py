from odoo.exceptions import AccessError
from odoo.http import request, route

from odoo.addons.portal.controllers.portal import CustomerPortal


class SchoolGuardianPortal(CustomerPortal):

    def _prepare_portal_counter_values(self, counter):
        if counter == 'school_children_count':
            return 'school.student', [], 'read'
        return super()._prepare_portal_counter_values(counter)

    def _school_children(self):
        """ The students the current user may read: for a guardian, their children. """
        return request.env['school.student'].search([])

    def _child_values(self, student):
        """ The page data of a child the user was shown to have access to, with its
        sentences translated whole. """
        data = student.sudo()._profile_data()
        _ = request.env._
        info = data['student']
        data.update({
            'id': student.id,
            'points_label': _("%s points", info['xp']),
            'streak_label': _("%s days in a row", info['streak_days']),
            'last_practice_label': _("Last practice: %s", info['last_practice'] or "-"),
            'card_summary': _("Mastered %(mastered)s of %(total)s skills",
                              mastered=data['mastered'], total=data['total']),
            'summary': _("Mastered %(mastered)s of the %(total)s skills of the grade: "
                         "%(left)s left.", mastered=data['mastered'], total=data['total'],
                         left=data['left']),
        })
        for row in data['in_progress']:
            row['left_label'] = _("At least %s right answers left to master it", row['left'])
        return data

    @route('/my/children', type='http', auth='user', website=True)
    def portal_my_children(self, **kw):
        values = self._prepare_portal_layout_values()
        values.update({
            'page_name': 'school_children',
            # read as superuser once the user was shown to have access to each child
            'children': [self._child_values(child) for child in self._school_children()],
        })
        return request.render('smart_school.portal_my_children', values)

    @route('/my/children/<int:student_id>', type='http', auth='user', website=True)
    def portal_my_child(self, student_id, **kw):
        student = request.env['school.student'].browse(student_id).exists()
        try:
            student.check_access('read')
        except AccessError:
            student = None
        if not student:
            raise request.not_found()
        values = self._prepare_portal_layout_values()
        values.update({
            'page_name': 'school_child',
            'child': self._child_values(student),
        })
        return request.render('smart_school.portal_my_child', values)
