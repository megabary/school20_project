from odoo import api, fields, models


class SchoolSkill(models.Model):
    _name = 'school.skill'
    _description = "Skill"
    _inherit = ['mail.thread']
    _order = 'subject_id, stage_id, sequence, id'
    _rec_names_search = ['name', 'code']

    name = fields.Char(required=True, translate=True, tracking=True)
    code = fields.Char(help="Short reference shown to the students, e.g. A.1.")
    sequence = fields.Integer(default=10)
    subject_id = fields.Many2one(
        'school.subject', string="Subject", required=True, index=True, ondelete='restrict',
        tracking=True)
    stage_id = fields.Many2one(
        'school.stage', string="Stage", required=True, index=True, ondelete='restrict',
        tracking=True)
    description = fields.Text(translate=True)
    active = fields.Boolean(default=True, tracking=True)
    question_ids = fields.One2many('school.question', 'skill_id', string="Questions")
    question_count = fields.Integer(
        string="Number of Questions", compute='_compute_question_count')

    @api.depends('question_ids')
    def _compute_question_count(self):
        counts = dict(self.env['school.question']._read_group(
            [('skill_id', 'in', self.ids)], ['skill_id'], ['__count']))
        for skill in self:
            skill.question_count = counts.get(skill._origin, 0)

    @api.depends('code', 'name')
    def _compute_display_name(self):
        for skill in self:
            skill.display_name = ' '.join(filter(None, [skill.code, skill.name]))

    def _format_for_home(self, progress):
        """ Return the skill as the practice home shows it, with the student's progress. """
        self.ensure_one()
        return {
            'id': self.id,
            'code': self.code or "",
            'name': self.name,
            'description': self.description or "",
            'smart_score': progress.smart_score,
            'is_mastered': progress.is_mastered,
            'answer_count': progress.answer_count,
        }
