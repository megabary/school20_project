from odoo import api, fields, models

# (score below which the step applies, points won, points lost)
SCORE_STEPS = [(50, 10, 4), (80, 7, 8), (90, 4, 10), (101, 2, 12)]


class SchoolSkillProgress(models.Model):
    """ Where a student stands on a skill. """
    _name = 'school.skill.progress'
    _description = "Skill Progress"
    _order = 'student_id, skill_id, id'

    student_id = fields.Many2one(
        'school.student', required=True, index=True, ondelete='cascade', readonly=True)
    skill_id = fields.Many2one(
        'school.skill', required=True, index=True, ondelete='cascade', readonly=True)
    subject_id = fields.Many2one(related='skill_id.subject_id', store=True)
    stage_id = fields.Many2one(related='skill_id.stage_id', store=True)
    class_id = fields.Many2one(related='student_id.class_id', store=True)
    smart_score = fields.Integer(
        string="SmartScore", readonly=True, aggregator='avg',
        help="From 0 to 100. It rises with the right answers, more slowly as it gets "
             "higher, and falls with the wrong ones: 100 means the skill is mastered.")
    best_score = fields.Integer(readonly=True, aggregator='avg')
    answer_count = fields.Integer(string="Answers", readonly=True)
    correct_count = fields.Integer(string="Right Answers", readonly=True)
    accuracy = fields.Float(
        string="Accuracy (%)", compute='_compute_accuracy', store=True, aggregator='avg')
    total_duration = fields.Integer(readonly=True)
    avg_duration = fields.Float(
        string="Average Duration (s)", compute='_compute_avg_duration', store=True,
        aggregator='avg', digits=(16, 1))
    is_mastered = fields.Boolean(string="Mastered", readonly=True, index=True)
    last_date = fields.Datetime(string="Last Practice", readonly=True)
    mastered_date = fields.Datetime(
        string="Mastered On", readonly=True, help="When the score first reached 100.")

    _student_skill_uniq = models.Constraint(
        'UNIQUE(student_id, skill_id)', "A student has one progress per skill.")

    @api.depends('answer_count', 'correct_count')
    def _compute_accuracy(self):
        for progress in self:
            progress.accuracy = (
                100 * progress.correct_count / progress.answer_count
                if progress.answer_count else 0)

    @api.depends('answer_count', 'total_duration')
    def _compute_avg_duration(self):
        for progress in self:
            progress.avg_duration = (
                progress.total_duration / progress.answer_count if progress.answer_count else 0)

    def _target_difficulty(self):
        """ Harder questions as the score rises. """
        self.ensure_one()
        if self.smart_score < 40:
            return '1'
        if self.smart_score < 80:
            return '2'
        return '3'

    @api.model
    def _next_score(self, score, is_correct):
        for limit, won, lost in SCORE_STEPS:
            if score < limit:
                return min(100, score + won) if is_correct else max(0, score - lost)
        return score

    def _right_answers_to_mastery(self):
        """ Return the fewest right answers that bring the score to 100. """
        self.ensure_one()
        if self.is_mastered:
            return 0
        score, count = self.smart_score, 0
        while score < 100:
            score = self._next_score(score, True)
            count += 1
        return count

    def _format_countdown(self):
        self.ensure_one()
        return {
            'answer_count': self.answer_count,
            'to_mastery': self._right_answers_to_mastery(),
            'is_mastered': self.is_mastered,
        }

    @api.model
    def _fill_mastered_dates(self):
        """ Give their mastery date to the skills mastered before it was kept: the date of
        the first answer that brought the score to 100, else of the last practice. """
        for progress in self.search([('is_mastered', '=', True), ('mastered_date', '=', False)]):
            first = self.env['school.answer'].search([
                ('student_id', '=', progress.student_id.id),
                ('skill_id', '=', progress.skill_id.id), ('score_after', '=', 100),
            ], order='id', limit=1)
            progress.mastered_date = first.create_date or progress.last_date

    def _replay_answers(self):
        """ Compute the score again from the student's answers on the skill, in order, as
        when one of them was accepted by the teacher. """
        self.ensure_one()
        answers = self.env['school.answer'].search(
            [('student_id', '=', self.student_id.id), ('skill_id', '=', self.skill_id.id)],
            order='id')
        score = best = correct = 0
        mastered = self.is_mastered
        mastered_date = self.mastered_date
        for answer in answers:
            score = self._next_score(score, answer.is_correct)
            best = max(best, score)
            correct += answer.is_correct
            mastered = mastered or score == 100
            if score == 100 and not mastered_date:
                mastered_date = answer.create_date
            if answer.score_after != score:
                answer.score_after = score
        self.write({
            'smart_score': score,
            'best_score': max(self.best_score, best),
            'answer_count': len(answers),
            'correct_count': correct,
            'is_mastered': mastered,
            'mastered_date': mastered_date,
        })

    def _register_answer(self, is_correct, duration=0):
        self.ensure_one()
        score = self._next_score(self.smart_score, is_correct)
        self.write({
            'smart_score': score,
            'best_score': max(self.best_score, score),
            'answer_count': self.answer_count + 1,
            'correct_count': self.correct_count + int(is_correct),
            'total_duration': self.total_duration + duration,
            'is_mastered': self.is_mastered or score == 100,
            'last_date': fields.Datetime.now(),
            'mastered_date': self.mastered_date or (score == 100 and fields.Datetime.now()),
        })
