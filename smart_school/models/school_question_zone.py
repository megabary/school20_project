from odoo import fields, models


class SchoolQuestionZone(models.Model):
    _name = 'school.question.zone'
    _description = "Map Spot"
    _order = 'sequence, id'

    question_id = fields.Many2one(
        'school.question', required=True, index=True, ondelete='cascade')
    sequence = fields.Integer(default=10)
    label = fields.Char(required=True, help="The right name of the spot, e.g. Nile.")
    pos_x = fields.Float(
        string="Left (%)", digits=(5, 2), help="Distance from the left of the image, in percent.")
    pos_y = fields.Float(
        string="Top (%)", digits=(5, 2), help="Distance from the top of the image, in percent.")

    _check_position = models.Constraint(
        'CHECK(pos_x BETWEEN 0 AND 100 AND pos_y BETWEEN 0 AND 100)',
        "A spot must be placed on the image.",
    )
