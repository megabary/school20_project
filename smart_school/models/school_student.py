import random
from datetime import timedelta

from odoo import Command, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError

from .school_question import MAP_TYPES

XP_PER_RIGHT_ANSWER = 10
XP_MASTERY_BONUS = 50
# questions not asked again on a skill until others were
RECENT_QUESTIONS = 5
# longer is a student who left the question open, not one who thought about it
MAX_ANSWER_DURATION = 600


class SchoolStudent(models.Model):
    _name = 'school.student'
    _description = "Student"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'name, id'
    _rec_names_search = ['name', 'code']

    name = fields.Char(required=True, tracking=True)
    code = fields.Char(
        string="Student Code", required=True, readonly=True, copy=False, default="/")
    user_id = fields.Many2one(
        'res.users', string="User", index='btree_not_null', copy=False, tracking=True,
        help="The user the student logs in with to practice.")
    stage_id = fields.Many2one(
        'school.stage', string="Stage", required=True, index=True, ondelete='restrict',
        tracking=True)
    class_id = fields.Many2one(
        'school.class', string="Class", index='btree_not_null', ondelete='restrict',
        tracking=True, domain="[('stage_id', '=?', stage_id)]")
    teacher_id = fields.Many2one(related='class_id.teacher_id', store=True)
    birthdate = fields.Date()
    guardian_name = fields.Char(string="Guardian")
    guardian_phone = fields.Char(string="Guardian Phone")
    guardian_ids = fields.Many2many(
        'res.partner', 'school_student_guardian_rel', 'student_id', 'partner_id',
        string="Guardians",
        help="The contacts who follow the student from the portal. Brothers and sisters "
             "share the same guardian.")
    has_guardian_user = fields.Boolean(compute='_compute_has_guardian_user')
    image_128 = fields.Image(string="Photo", max_width=128, max_height=128)
    notes = fields.Text()
    active = fields.Boolean(default=True, tracking=True)
    xp = fields.Integer(string="Points", readonly=True, copy=False)
    streak_days = fields.Integer(string="Streak (days)", readonly=True, copy=False)
    last_practice_date = fields.Date(readonly=True, copy=False)
    progress_ids = fields.One2many('school.skill.progress', 'student_id', string="Progress")
    answer_ids = fields.One2many('school.answer', 'student_id', string="Answers")
    mastered_progress_ids = fields.One2many(
        'school.skill.progress', 'student_id', string="Mastery Record",
        domain=[('is_mastered', '=', True)])
    mastered_count = fields.Integer(
        string="Mastered Skills", compute='_compute_progress_counts')
    skill_count = fields.Integer(
        string="Skills of the Stage", compute='_compute_skills_left',
        help="The skills of the student's stage that have questions.")
    skills_left = fields.Integer(
        string="Skills Left", compute='_compute_skills_left',
        help="The skills of the student's stage not mastered yet.")
    practiced_count = fields.Integer(
        string="Practiced Skills", compute='_compute_progress_counts')
    pending_count = fields.Integer(
        string="Answers Waiting for Review", compute='_compute_pending',
        help="Explained answers the keywords refused, that a teacher has not reviewed yet.")
    pending_xp = fields.Integer(
        string="Pending Points", compute='_compute_pending',
        help="Points the student gets if the teachers accept their answers.")

    _code_uniq = models.Constraint('UNIQUE(code)', "The student code must be unique.")
    _user_uniq = models.Constraint(
        'UNIQUE(user_id)', "This user is already linked to another student.")

    @api.depends('answer_ids.review_state')
    def _compute_pending(self):
        pending = self.env['school.answer'].sudo().search(
            [('student_id', 'in', self.ids), ('review_state', '=', 'pending')]).grouped('student_id')
        for student in self:
            student.pending_count = len(pending.get(student, []))
            student.pending_xp = student.pending_count * XP_PER_RIGHT_ANSWER

    def _xp_per_right_answer(self):
        return XP_PER_RIGHT_ANSWER

    def _xp_mastery_bonus(self):
        return XP_MASTERY_BONUS

    def _add_xp(self, xp):
        self.ensure_one()
        if xp:
            self.sudo().xp += xp

    @api.depends('progress_ids.is_mastered')
    def _compute_progress_counts(self):
        groups = self.env['school.skill.progress']._read_group(
            [('student_id', 'in', self.ids)], ['student_id', 'is_mastered'], ['__count'])
        practiced, mastered = {}, {}
        for student, is_mastered, count in groups:
            practiced[student] = practiced.get(student, 0) + count
            if is_mastered:
                mastered[student] = count
        for student in self:
            student.practiced_count = practiced.get(student._origin, 0)
            student.mastered_count = mastered.get(student._origin, 0)

    @api.depends('guardian_ids.user_ids')
    def _compute_has_guardian_user(self):
        for student in self:
            student.has_guardian_user = bool(student.guardian_ids[:1].sudo().user_ids)

    @api.depends('stage_id', 'progress_ids.is_mastered')
    def _compute_skills_left(self):
        for student in self:
            if not student.id:
                student.skill_count = student.skills_left = 0
                continue
            skills = student._practice_skills()
            mastered = student.progress_ids.filtered(
                lambda progress: progress.is_mastered and progress.skill_id in skills)
            student.skill_count = len(skills)
            student.skills_left = len(skills) - len(mastered)

    @api.constrains('class_id', 'stage_id')
    def _check_class_stage(self):
        for student in self:
            if student.class_id and student.class_id.stage_id != student.stage_id:
                raise ValidationError(self.env._(
                    "Class %(class)s is not of stage %(stage)s.",
                    **{'class': student.class_id.name, 'stage': student.stage_id.name}))

    @api.onchange('class_id')
    def _onchange_class_id(self):
        if self.class_id:
            self.stage_id = self.class_id.stage_id

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('code', "/") == "/":
                vals['code'] = self.env['ir.sequence'].next_by_code('school.student')
        return super().create(vals_list)

    def action_create_user(self):
        """ Create the user the student practices with, then open it to set a password. """
        self.ensure_one()
        if self.user_id:
            raise UserError(self.env._("Student %s already has a user.", self.name))
        self.user_id = self.env['res.users'].create({
            'name': self.name,
            'login': self.code.lower(),
            'group_ids': [Command.set([self.env.ref('smart_school.school_group_student').id])],
            'action_id': self.env.ref('smart_school.school_practice_action').id,
        })
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'res.users',
            'res_id': self.user_id.id,
            'views': [(False, 'form')],
        }

    def action_create_guardian_user(self):
        """ Create the portal user the guardian follows the student with, then open it to
        set a password. The first guardian of the student gets it, else a new contact made
        from the guardian name and phone. """
        self.ensure_one()
        # users are created as superuser: only the school staff may ask for one
        if not self.env.user.has_group('smart_school.school_group_teacher'):
            raise AccessError(self.env._("Only the teachers create guardian accounts."))
        self.check_access('write')
        guardian = self.guardian_ids[:1]
        if guardian.user_ids:
            raise UserError(self.env._(
                "The guardian of %s already has a user.", self.name))
        if not guardian:
            if not (self.guardian_name or "").strip():
                raise UserError(self.env._(
                    "Fill in the guardian's name of %s first.", self.name))
            guardian = self.env['res.partner'].sudo().create({
                'name': self.guardian_name.strip(),
                'phone': self.guardian_phone,
            })
            self.guardian_ids = [Command.link(guardian.id)]
        user = self.env['res.users'].sudo().with_context(no_reset_password=True).create({
            'partner_id': guardian.id,
            'login': self.env['ir.sequence'].sudo().next_by_code('school.guardian').lower(),
            'group_ids': [Command.set([self.env.ref('base.group_portal').id])],
        })
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'res.users',
            'res_id': user.id,
            'views': [(False, 'form')],
        }

    # ------------------------------------------------------------
    # PRACTICE
    # ------------------------------------------------------------
    # The practice screen calls these methods for the current user, who may be a student
    # with no right on the questions: they read and write as superuser, and never send
    # an answer before the student gave theirs.

    @api.model
    def _get_current_student(self):
        student = self.sudo().search([('user_id', '=', self.env.uid)], limit=1)
        if not student:
            raise UserError(self.env._(
                "Your user is not linked to a student: ask the school to link it."))
        return student

    def _get_practice_skill(self, skill_id):
        """ Return the skill of the student's stage, with questions, of id ``skill_id``. """
        self.ensure_one()
        skill = self.env['school.skill'].sudo().search([
            ('id', '=', skill_id), ('stage_id', '=', self.stage_id.id),
            ('question_ids', '!=', False),
        ])
        if not skill:
            raise UserError(self.env._("This activity is not available for your stage."))
        return skill

    def _get_progress(self, skill):
        self.ensure_one()
        Progress = self.env['school.skill.progress'].sudo()
        return Progress.search([('student_id', '=', self.id), ('skill_id', '=', skill.id)]) \
            or Progress.create({'student_id': self.id, 'skill_id': skill.id})

    def _format_student(self):
        self.ensure_one()
        return {
            'name': self.name,
            'stage': self.stage_id.name,
            'xp': self.xp,
            'streak_days': self._current_streak(),
            'mastered_count': self.mastered_count,
            'pending_count': self.pending_count,
            'pending_xp': self.pending_xp,
        }

    def _current_streak(self):
        """ The streak is lost after a day without practice. """
        self.ensure_one()
        today = fields.Date.context_today(self)
        if self.last_practice_date and self.last_practice_date >= today - timedelta(days=1):
            return self.streak_days
        return 0

    def _pop_review_news(self):
        """ Return what the teachers decided on the student's answers since they were last
        told, once. """
        self.ensure_one()
        answers = self.env['school.answer'].sudo().search([
            ('student_id', '=', self.id), ('review_state', 'in', ('accepted', 'rejected')),
            ('review_seen', '=', False),
        ])
        if not answers:
            return {}
        accepted = answers.filtered(lambda answer: answer.review_state == 'accepted')
        answers.review_seen = True
        return {
            'accepted': len(accepted),
            'rejected': len(answers) - len(accepted),
            'xp': len(accepted) * XP_PER_RIGHT_ANSWER,
        }

    @api.model
    def get_practice_home(self):
        """ Return the subjects and skills of the current student's stage, with the scores. """
        student = self._get_current_student()
        skills = student._practice_skills()
        Progress = self.env['school.skill.progress'].sudo()
        progress = Progress.search([('student_id', '=', student.id)]).grouped('skill_id')
        subjects = []
        for subject, subject_skills in skills.grouped('subject_id').items():
            subjects.append({
                'id': subject.id,
                'name': subject.name,
                'icon': subject.icon or 'school',
                'color': subject.color,
                'skills': [
                    skill._format_for_home(progress.get(skill, Progress))
                    for skill in subject_skills
                ],
            })
        return {
            'student': student._format_student(),
            'subjects': subjects,
            'review_news': student._pop_review_news(),
        }

    @api.model
    def get_practice_question(self, skill_id):
        """ Return the next question of a skill, chosen for the student's current score. """
        student = self._get_current_student()
        skill = student._get_practice_skill(skill_id)
        progress = student._get_progress(skill)
        recent = self.env['school.answer'].sudo().search(
            [('student_id', '=', student.id), ('skill_id', '=', skill.id)],
            limit=RECENT_QUESTIONS).question_id
        questions = skill.question_ids
        fresh = (questions - recent) or questions
        wanted = int(progress._target_difficulty())
        by_difficulty = fresh.grouped('difficulty')
        # the nearest difficulty when the skill has no question of the wanted one
        nearest = min(by_difficulty, key=lambda d: (abs(int(d) - wanted), d))
        question = random.choice(by_difficulty[nearest])
        payload = question._format_for_practice()
        if question.question_type == 'choice':
            random.shuffle(payload['choices'])
        if question.question_type == 'lab':
            for step in ('prediction', 'conclusion'):
                random.shuffle(payload['lab'][step]['choices'])
        return {
            'skill': {'id': skill.id, 'code': skill.code or "", 'name': skill.name},
            'smart_score': progress.smart_score,
            'progress': progress._format_countdown(),
            'question': payload,
        }

    @api.model
    def check_division_step(self, question_id, index, values):
        """ Return which values the current student typed for a step of a long division
        are right, never the right values. """
        student = self._get_current_student()
        question = self.env['school.question'].sudo().browse(question_id).exists()
        if not question or question.question_type != 'long_division':
            raise UserError(self.env._("This question does not exist anymore."))
        student._get_practice_skill(question.skill_id.id)
        return question._check_division_step(index, values)

    @api.model
    def _clean_duration(self, duration):
        """ Return the seconds spent on a question, as the practice screen sent them, as a
        number of seconds the answer can keep. """
        if isinstance(duration, bool) or not isinstance(duration, (int, float)):
            return 0
        return round(min(MAX_ANSWER_DURATION, max(0, duration)))

    @api.model
    def submit_practice_answer(self, question_id, answer, duration=None):
        """ Check the answer of the current student, and update their score and points.

        :param duration: the seconds the student spent on the question
        """
        student = self._get_current_student()
        question = self.env['school.question'].sudo().browse(question_id).exists()
        if not question:
            raise UserError(self.env._("This question does not exist anymore."))
        skill = student._get_practice_skill(question.skill_id.id)
        progress = student._get_progress(skill)
        is_correct = question._check_given_answer(answer)
        prediction_correct = question.question_type == 'lab' \
            and question._lab_prediction_correct(answer)
        was_mastered = progress.is_mastered
        duration = self._clean_duration(duration)
        progress._register_answer(is_correct, duration)
        self.env['school.answer'].sudo().create({
            'student_id': student.id,
            'skill_id': skill.id,
            'question_id': question.id,
            'given_answer': question._format_given_answer(answer),
            'is_correct': is_correct,
            'score_after': progress.smart_score,
            'duration': duration,
            'prediction_correct': prediction_correct,
            'review_state': question.question_type == 'explain' and not is_correct and 'pending',
        })
        just_mastered = progress.is_mastered and not was_mastered
        student._register_practice(
            XP_PER_RIGHT_ANSWER * is_correct + XP_MASTERY_BONUS * just_mastered)
        return {
            'is_correct': is_correct,
            'correct_answer': question._format_correct_answer(),
            'explanation': question.explanation or "",
            'smart_score': progress.smart_score,
            'just_mastered': just_mastered,
            'zone_results': question._zone_results(answer)
                if question.question_type in MAP_TYPES else [],
            'ideas': question._idea_results(answer) if question.question_type == 'explain' else [],
            'division_solution': question._division_steps()
                if question.question_type == 'long_division' else [],
            'model_answer': question.model_answer or "",
            'prediction_correct': prediction_correct,
            'review_state': question.question_type == 'explain' and not is_correct and 'pending',
            'progress': progress._format_countdown(),
            'student': student._format_student(),
        }

    def _practice_skills(self):
        """ Return the skills the student can practice: those of their stage with questions. """
        self.ensure_one()
        return self.env['school.skill'].sudo().search([
            ('stage_id', '=', self.stage_id.id), ('question_ids', '!=', False),
            ('subject_id.active', '=', True),
        ])

    @api.model
    def get_practice_profile(self):
        """ Return where the current student stands: mastered skills with their date, the
        skills left in their stage and those in progress. """
        return self._get_current_student()._profile_data()

    def _profile_data(self):
        """ Return where the student stands, for their profile and their guardians. """
        self.ensure_one()
        student = self
        skills = student._practice_skills()
        progress = self.env['school.skill.progress'].sudo().search(
            [('student_id', '=', student.id), ('skill_id', 'in', skills.ids)])
        mastered = progress.filtered('is_mastered')
        mastered_skills = mastered.skill_id

        def day(value):
            return fields.Date.to_string(fields.Datetime.context_timestamp(student, value).date())

        return {
            'student': {
                **student._format_student(),
                'class': student.class_id.name or "",
                'last_practice': fields.Date.to_string(student.last_practice_date) or "",
            },
            'total': len(skills),
            'mastered': len(mastered),
            'left': len(skills) - len(mastered),
            'subjects': [{
                'name': subject.name,
                'icon': subject.icon or 'school',
                'color': subject.color,
                'total': len(subject_skills),
                'mastered': len(subject_skills & mastered_skills),
            } for subject, subject_skills in skills.grouped('subject_id').items()],
            'record': [{
                'date': day(row.mastered_date) if row.mastered_date else "",
                'code': row.skill_id.code or "",
                'name': row.skill_id.name,
                'subject': row.subject_id.name,
            } for row in mastered.sorted(
                lambda row: (row.mastered_date or row.last_date or fields.Datetime.now(), row.id),
                reverse=True)],
            'in_progress': [{
                'code': row.skill_id.code or "",
                'name': row.skill_id.name,
                'score': row.smart_score,
                'left': row._right_answers_to_mastery(),
            } for row in (progress - mastered).filtered('answer_count').sorted(
                lambda row: (row.last_date or fields.Datetime.now(), row.id), reverse=True)],
        }

    def _register_practice(self, xp):
        self.ensure_one()
        today = fields.Date.context_today(self)
        if self.last_practice_date == today:
            streak = self.streak_days
        elif self.last_practice_date == today - timedelta(days=1):
            streak = self.streak_days + 1
        else:
            streak = 1
        self.write({
            'xp': self.xp + xp, 'streak_days': streak, 'last_practice_date': today})
