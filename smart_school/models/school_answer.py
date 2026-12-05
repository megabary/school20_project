from odoo import fields, models


class SchoolAnswer(models.Model):
    """ One answer of a student, kept to follow the progress. """
    _name = 'school.answer'
    _description = "Student Answer"
    _order = 'create_date desc, id desc'

    student_id = fields.Many2one(
        'school.student', required=True, index=True, ondelete='cascade', readonly=True)
    skill_id = fields.Many2one(
        'school.skill', required=True, index=True, ondelete='cascade', readonly=True)
    question_id = fields.Many2one(
        'school.question', required=True, index=True, ondelete='cascade', readonly=True)
    subject_id = fields.Many2one(related='skill_id.subject_id', store=True)
    class_id = fields.Many2one(related='student_id.class_id', store=True)
    given_answer = fields.Char(readonly=True)
    is_correct = fields.Boolean(string="Correct", readonly=True)
    score_after = fields.Integer(string="SmartScore After", readonly=True)
    review_state = fields.Selection([
        ('pending', "Waiting for Review"),
        ('accepted', "Accepted"),
        ('rejected', "Rejected"),
    ], string="Review", readonly=True, index=True,
        help="Explained answers the keywords refused wait for the teacher, who may accept them.")
    review_seen = fields.Boolean(
        readonly=True, help="The student was told of the review.")
    duration = fields.Integer(
        string="Duration (s)", readonly=True, aggregator='avg',
        help="Seconds the student spent on the question.")
