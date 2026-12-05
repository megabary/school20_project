from odoo import api, fields, models


class SchoolClass(models.Model):
    _name = 'school.class'
    _description = "Class"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'stage_id, name, id'

    name = fields.Char(required=True, tracking=True)
    stage_id = fields.Many2one(
        'school.stage', string="Stage", required=True, index=True, ondelete='restrict',
        tracking=True)
    teacher_id = fields.Many2one(
        'res.users', string="Class Teacher", index='btree_not_null', tracking=True,
        domain=[('share', '=', False)])
    academic_year = fields.Char()
    student_ids = fields.One2many('school.student', 'class_id', string="Students")
    student_count = fields.Integer(string="Number of Students", compute='_compute_student_count')
    pending_review_count = fields.Integer(
        string="Answers to Review", compute='_compute_pending_review_count')
    active = fields.Boolean(default=True)

    @api.depends('student_ids')
    def _compute_student_count(self):
        counts = dict(self.env['school.student']._read_group(
            [('class_id', 'in', self.ids)], ['class_id'], ['__count']))
        for school_class in self:
            school_class.student_count = counts.get(school_class._origin, 0)

    @api.depends('student_ids.answer_ids.review_state')
    def _compute_pending_review_count(self):
        pending = self.env['school.answer'].sudo().search(
            [('class_id', 'in', self.ids), ('review_state', '=', 'pending')]).grouped('class_id')
        for school_class in self:
            school_class.pending_review_count = len(pending.get(school_class, []))

    def action_open_pending_reviews(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id(
            'smart_school.school_answer_review_action')
        action['domain'] = [('class_id', '=', self.id), ('review_state', '=', 'pending')]
        return action
