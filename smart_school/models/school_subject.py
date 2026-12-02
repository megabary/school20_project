from odoo import fields, models


class SchoolSubject(models.Model):
    _name = 'school.subject'
    _description = "School Subject"
    _order = 'sequence, id'

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True)
    sequence = fields.Integer(default=10)
    color = fields.Integer()
    icon = fields.Char(
        default='school', help="Name of a Material Symbols icon, e.g. calculate or translate.")
    active = fields.Boolean(default=True)
    skill_ids = fields.One2many('school.skill', 'subject_id', string="Skills")

    _code_uniq = models.Constraint('UNIQUE(code)', "The subject code must be unique.")
