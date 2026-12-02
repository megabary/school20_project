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
    active = fields.Boolean(default=True)

    @api.depends('student_ids')
    def _compute_student_count(self):
        counts = dict(self.env['school.student']._read_group(
            [('class_id', 'in', self.ids)], ['class_id'], ['__count']))
        for school_class in self:
            school_class.student_count = counts.get(school_class._origin, 0)
