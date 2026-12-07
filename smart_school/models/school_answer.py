from odoo import fields, models
from odoo.exceptions import AccessError, UserError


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
    prediction_correct = fields.Boolean(
        string="Right Prediction", readonly=True,
        help="For an experiment: the student's prediction matched the result.")
    score_after = fields.Integer(string="SmartScore After", readonly=True)
    review_state = fields.Selection([
        ('pending', "Waiting for Review"),
        ('accepted', "Accepted"),
        ('rejected', "Rejected"),
    ], string="Review", readonly=True, index=True,
        help="Explained answers the keywords refused wait for the teacher, who may accept them.")
    model_answer = fields.Text(related='question_id.model_answer')
    review_seen = fields.Boolean(
        readonly=True, help="The student was told of the review.")
    duration = fields.Integer(
        string="Duration (s)", readonly=True, aggregator='avg',
        help="Seconds the student spent on the question.")

    # ------------------------------------------------------------
    # REVIEW
    # ------------------------------------------------------------

    def _check_reviewer(self):
        if not self.env.user.has_group('smart_school.school_group_teacher'):
            raise AccessError(self.env._("Only the teachers review the answers."))

    def action_review_accept(self):
        """ Count the answers as right: the SmartScore of their skills is computed again as if
        they had been right from the start, and the student gets the points. """
        self._check_reviewer()
        answers = self.sudo()
        if answers.filtered(lambda answer: answer.review_state not in ('pending', 'accepted')):
            raise UserError(self.env._("Only the answers waiting for review can be accepted."))
        todo = answers.filtered(lambda answer: answer.review_state == 'pending')
        todo.write({'review_state': 'accepted', 'is_correct': True, 'review_seen': False})
        for (student, skill), skill_answers in todo.grouped(
            lambda answer: (answer.student_id, answer.skill_id),
        ).items():
            progress = student._get_progress(skill)
            was_mastered = progress.is_mastered
            progress._replay_answers()
            student._add_xp(len(skill_answers) * student._xp_per_right_answer()
                            + (progress.is_mastered and not was_mastered)
                            * student._xp_mastery_bonus())
        return True

    def action_review_reject(self):
        """ Keep the answers wrong: the student loses the points they waited for. """
        self._check_reviewer()
        answers = self.sudo()
        if answers.filtered(lambda answer: answer.review_state not in ('pending', 'rejected')):
            raise UserError(self.env._("Only the answers waiting for review can be rejected."))
        answers.filtered(lambda answer: answer.review_state == 'pending').write(
            {'review_state': 'rejected', 'review_seen': False})
        return True
