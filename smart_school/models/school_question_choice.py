from odoo import fields, models


class SchoolQuestionChoice(models.Model):
    _name = 'school.question.choice'
    _description = "Question Choice"
    _order = 'sequence, id'

    question_id = fields.Many2one(
        'school.question', required=True, index=True, ondelete='cascade')
    sequence = fields.Integer(default=10)
    text = fields.Char(required=True)
    is_correct = fields.Boolean(string="Correct")
    lab_step = fields.Selection(
        [('prediction', "Prediction"), ('conclusion', "Conclusion")],
        string="Experiment Step", required=True, default='conclusion',
        help="For an experiment: whether the choice answers the prediction or the conclusion.")
