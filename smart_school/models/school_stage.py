from odoo import fields, models


class SchoolStage(models.Model):
    _name = 'school.stage'
    _description = "School Stage"
    _order = 'sequence, id'

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)

    _code_uniq = models.Constraint('UNIQUE(code)', "The stage code must be unique.")
