from odoo import fields, models

from .school_question import normalize_answer


class SchoolQuestionIdea(models.Model):
    """ An idea an explained answer must contain, found by any of its keywords. """
    _name = 'school.question.idea'
    _description = "Answer Idea"
    _order = 'sequence, id'

    question_id = fields.Many2one(
        'school.question', required=True, index=True, ondelete='cascade')
    sequence = fields.Integer(default=10)
    name = fields.Char(
        string="Idea", required=True, help="Shown to the student when the answer misses it.")
    keywords = fields.Char(
        required=True,
        help="Words that show the idea, separated by |: one of them in the answer is enough. "
             "Prefer the root of the word: «مطر» also finds «الأمطار».")

    def _keyword_list(self):
        self.ensure_one()
        return [word for word in map(normalize_answer, (self.keywords or "").split("|")) if word]
