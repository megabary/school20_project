import mimetypes
import random
import re
import unicodedata

from odoo import api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools.image import image_data_uri

ASCII_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "0123456789" * 2)
# the spellings children commonly mix up count as the same letter
AUDIO_MAX_SIZE = 2 * 1024 * 1024
ARABIC_LETTERS = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه"})


def normalize_answer(text):
    """ Return ``text`` as it is compared to the expected answers. """
    text = unicodedata.normalize('NFKC', text or "").translate(ASCII_DIGITS)
    # Arabic diacritics and the tatweel
    text = re.sub(r"[ً-ٰٟـ]", "", text).translate(ARABIC_LETTERS)
    return " ".join(text.casefold().split())


MAP_TYPES = ('map_label', 'map_puzzle')
MAX_DIVIDEND = 9_999_999

class SchoolQuestion(models.Model):
    _name = 'school.question'
    _description = "Question"
    _order = 'skill_id, difficulty, sequence, id'
    _rec_name = 'prompt'

    skill_id = fields.Many2one(
        'school.skill', string="Skill", required=True, index=True, ondelete='cascade')
    subject_id = fields.Many2one(related='skill_id.subject_id', store=True)
    stage_id = fields.Many2one(related='skill_id.stage_id', store=True)
    sequence = fields.Integer(default=10)
    question_type = fields.Selection([
        ('choice', "Multiple Choice"),
        ('true_false', "True or False"),
        ('input', "Typed Answer"),
        ('map_label', "Map Labelling"),
        ('map_puzzle', "Country Puzzle"),
        ('explain', "Explained Answer"),
        ('long_division', "Long Division"),
        ('lab', "Experiment"),
    ], string="Type", required=True, default='choice')
    prompt = fields.Text(string="Question", required=True)
    image = fields.Image(max_width=1024, max_height=1024)
    audio = fields.Binary(
        string="Recorded Audio", attachment=True,
        help="Played instead of the voice of the device when the student listens to the "
             "question: mp3, ogg, wav or m4a, at most 2 MB.")
    difficulty = fields.Selection([
        ('1', "Easy"),
        ('2', "Medium"),
        ('3', "Hard"),
    ], required=True, default='1', index=True)
    choice_ids = fields.One2many('school.question.choice', 'question_id', string="Choices")
    zone_ids = fields.One2many('school.question.zone', 'question_id', string="Spots")
    distractor_labels = fields.Char(
        string="Extra Names",
        help="Names given to the student that belong to no spot, separated by |.")
    model_answer = fields.Text(help="Shown to the student after they answered.")
    idea_ids = fields.One2many('school.question.idea', 'question_id', string="Ideas")
    dividend = fields.Integer(help="For a long division: the number divided.")
    divisor = fields.Integer(help="For a long division: the number it is divided by, 1 to 999.")
    correct_bool = fields.Boolean(string="The Statement is True")
    answer_text = fields.Char(
        string="Accepted Answers",
        help="The answers accepted for a typed question, separated by |. The comparison "
             "ignores the case, the Arabic diacritics and the forms of alef.")
    explanation = fields.Text(help="Shown to the student after the answer.")
    lab_vessel_ids = fields.One2many(
        'school.question.lab.vessel', 'question_id', string="Vessels", copy=True)
    lab_action_ids = fields.One2many(
        'school.question.lab.action', 'question_id', string="Actions",
        help="Done in this order: the student does each action on all its vessels.")
    lab_prediction = fields.Char(
        string="Prediction Question", help="Asked before the experiment; never graded.")
    lab_conclusion = fields.Char(
        string="Conclusion Question", help="Asked after the experiment; the graded answer.")
    lab_prediction_choice_ids = fields.One2many(
        'school.question.choice', 'question_id', string="Prediction Choices",
        domain=[('lab_step', '=', 'prediction')], context={'default_lab_step': 'prediction'})
    lab_conclusion_choice_ids = fields.One2many(
        'school.question.choice', 'question_id', string="Conclusion Choices",
        domain=[('lab_step', '=', 'conclusion')], context={'default_lab_step': 'conclusion'})
    active = fields.Boolean(default=True)

    @api.constrains('question_type', 'dividend', 'divisor')
    def _check_division(self):
        for question in self.filtered(lambda q: q.question_type == 'long_division'):
            if not (1 <= question.divisor <= 999
                    and question.divisor <= question.dividend <= MAX_DIVIDEND):
                raise ValidationError(self.env._(
                    "Long division \"%s\" needs a divisor from 1 to 999 and a dividend from "
                    "the divisor to 9,999,999.", question.prompt))

    @api.constrains('question_type', 'choice_ids', 'answer_text', 'zone_ids', 'image',
                    'model_answer', 'idea_ids', 'lab_vessel_ids', 'lab_action_ids',
                    'lab_prediction', 'lab_conclusion', 'lab_prediction_choice_ids',
                    'lab_conclusion_choice_ids')
    def _check_answer(self):
        for question in self:
            if question.question_type == 'choice' and (
                len(question.choice_ids) < 2
                or len(question.choice_ids.filtered('is_correct')) != 1
            ):
                raise ValidationError(self.env._(
                    "Multiple choice question \"%s\" needs at least two choices, one of them correct.",
                    question.prompt))
            if question.question_type == 'input' and not question._accepted_answers():
                raise ValidationError(self.env._(
                    "Typed question \"%s\" needs at least one accepted answer.", question.prompt))
            if question.question_type in MAP_TYPES and (
                not question.image or len(question.zone_ids) < 2
            ):
                raise ValidationError(self.env._(
                    "Map question \"%s\" needs an image and at least two spots.",
                    question.prompt))
            if question.question_type == 'map_puzzle' and not all(
                question.zone_ids.mapped('piece_image')
            ):
                raise ValidationError(self.env._(
                    "Every piece of puzzle \"%s\" needs its image.", question.prompt))
            if question.question_type == 'explain' and (
                not (question.model_answer or "").strip()
                or not question.idea_ids
                or not all(idea._keyword_list() for idea in question.idea_ids)
            ):
                raise ValidationError(self.env._(
                    "Explained question \"%s\" needs a model answer and ideas with keywords.",
                    question.prompt))
            if question.question_type == 'lab' and not question._lab_is_complete():
                raise ValidationError(self.env._(
                    "Experiment \"%s\" needs vessels, actions, a prediction and a conclusion "
                    "question, each with at least two choices, one of them correct.",
                    question.prompt))

    def _lab_is_complete(self):
        self.ensure_one()
        return bool(
            self.lab_vessel_ids and self.lab_action_ids
            and all(action._has_valid_targets() for action in self.lab_action_ids)
            and (self.lab_prediction or "").strip() and (self.lab_conclusion or "").strip()
            and all(
                len(choices) >= 2 and len(choices.filtered('is_correct')) == 1
                for choices in (self.lab_prediction_choice_ids, self.lab_conclusion_choice_ids)
            )
        )

    @api.constrains('audio')
    def _check_audio(self):
        for question in self.filtered('audio'):
            if question.audio.size > AUDIO_MAX_SIZE:
                raise ValidationError(self.env._(
                    "The audio of question \"%s\" is larger than 2 MB.", question.prompt))
            if not question._audio_mimetype().startswith('audio/'):
                raise ValidationError(self.env._(
                    "The audio of question \"%s\" must be an mp3, ogg, wav or m4a file.",
                    question.prompt))

    def _audio_mimetype(self):
        self.ensure_one()
        return mimetypes.guess_type(self.audio.filename)[0] or self.audio.mimetype

    def _accepted_answers(self):
        self.ensure_one()
        return [
            normalize_answer(answer) for answer in (self.answer_text or "").split("|")
            if normalize_answer(answer)
        ]

    def _distractor_list(self):
        self.ensure_one()
        return [label.strip() for label in (self.distractor_labels or "").split("|")
                if label.strip()]

    def _check_given_answer(self, answer):
        """ Return whether ``answer``, as the practice screen sends it, is right.

        :param answer: a choice id, a boolean or a text, depending on the type
        """
        self.ensure_one()
        if self.question_type == 'choice':
            return self.choice_ids.filtered('is_correct').id == answer
        if self.question_type == 'true_false':
            return isinstance(answer, bool) and answer == self.correct_bool
        if self.question_type == 'explain':
            results = self._idea_results(answer)
            return bool(results) and all(idea['found'] for idea in results)
        if self.question_type in MAP_TYPES:
            results = self._zone_results(answer)
            return bool(results) and all(zone['is_correct'] for zone in results)
        if self.question_type == 'long_division':
            return self._check_division_answer(answer)
        if self.question_type == 'lab':
            return self._lab_choice_id(answer, 'conclusion') in \
                self.lab_conclusion_choice_ids.filtered('is_correct').ids
        return isinstance(answer, str) and normalize_answer(answer) in self._accepted_answers()

    def _lab_choice_id(self, answer, step):
        """ Return the id of the choice ``answer`` gives for the ``step`` of an experiment
        (``prediction`` or ``conclusion``), or None when it is not one of its choices. """
        self.ensure_one()
        choice_id = answer.get(step) if isinstance(answer, dict) else None
        if isinstance(choice_id, bool) or not isinstance(choice_id, int):
            return None
        choices = self.choice_ids.filtered(lambda choice: choice.lab_step == step)
        return choice_id if choice_id in choices.ids else None

    def _lab_prediction_correct(self, answer):
        self.ensure_one()
        return self._lab_choice_id(answer, 'prediction') in \
            self.lab_prediction_choice_ids.filtered('is_correct').ids

    def _division_steps(self):
        """ Return the steps of the long division, as written on paper: for each digit of
        the quotient, the partial dividend, the digit, the product and the difference, and
        the column of the dividend's last digit used. """
        self.ensure_one()
        digits = str(self.dividend)
        end = 0
        while int(digits[:end + 1]) < self.divisor:
            end += 1
        partial = int(digits[:end + 1])
        steps = []
        while True:
            digit = partial // self.divisor
            product = digit * self.divisor
            steps.append({'partial': partial, 'digit': digit, 'product': product,
                          'difference': partial - product, 'end_col': end})
            if end + 1 == len(digits):
                return steps
            end += 1
            partial = (partial - product) * 10 + int(digits[end])

    @api.model
    def _parse_number(self, value):
        """ Return the number a student typed, or None. """
        if isinstance(value, bool) or not isinstance(value, (str, int)):
            return None
        text = normalize_answer(str(value))
        return int(text) if text.isdigit() else None

    def _check_division_step(self, index, values):
        """ Return which of the values typed for step ``index`` are right. """
        self.ensure_one()
        steps = self._division_steps()
        fields_ = ('digit', 'product', 'difference')
        if not isinstance(index, int) or not 0 <= index < len(steps) or not isinstance(values, dict):
            return dict.fromkeys(fields_, False)
        return {name: self._parse_number(values.get(name)) == steps[index][name] for name in fields_}

    def _check_division_answer(self, answer):
        if not isinstance(answer, dict) or not isinstance(answer.get('steps'), list):
            return False
        mistakes = answer.get('mistakes')
        if isinstance(mistakes, bool) or not isinstance(mistakes, int) or mistakes:
            return False
        steps = self._division_steps()
        given = answer['steps']
        return (
            len(given) == len(steps)
            and all(all(self._check_division_step(index, values).values())
                    for index, values in enumerate(given))
            and self._parse_number(answer.get('remainder')) == steps[-1]['difference']
        )

    def _format_division_result(self, quotient, remainder):
        return self.env._("Quotient %(quotient)s, remainder %(remainder)s",
                          quotient=quotient, remainder=remainder)

    def _idea_results(self, answer):
        """ Return, for each idea of an explained question, whether ``answer`` shows it. """
        self.ensure_one()
        text = normalize_answer(answer) if isinstance(answer, str) else ""
        return [{
            'name': idea.name,
            'found': bool(text) and any(word in text for word in idea._keyword_list()),
        } for idea in self.idea_ids]

    def _parse_zone_answer(self, answer):
        """ Return a map labelling answer as ``{zone id: card text}``: JSON turns the ids
        into strings, and anything that is not a spot id and a text is dropped. """
        if not isinstance(answer, dict):
            return {}
        parsed = {}
        for zone_id, text in answer.items():
            try:
                zone_id = int(zone_id)
            except (TypeError, ValueError):
                continue
            if isinstance(text, str):
                parsed[zone_id] = text
        return parsed

    def _zone_results(self, answer):
        """ Return, for each spot of a map labelling question, whether ``answer`` put the
        right name on it. """
        self.ensure_one()
        given = self._parse_zone_answer(answer)
        return [{
            'id': zone.id,
            'number': number,
            'label': zone.label,
            'is_correct': zone.id in given
                and normalize_answer(given[zone.id]) == normalize_answer(zone.label),
        } for number, zone in enumerate(self.zone_ids, start=1)]

    def _format_zone_labels(self, labels):
        """ Return ``"1: Nile، 2: Red Sea"`` for the labels of the spots, in order. """
        return "، ".join(f"{number}: {label}" for number, label in enumerate(labels, start=1))

    def _format_given_answer(self, answer):
        self.ensure_one()
        if self.question_type == 'choice':
            return self.choice_ids.filtered(lambda c: c.id == answer).text or ""
        if self.question_type == 'true_false':
            return self.env._("True") if answer else self.env._("False")
        if self.question_type in MAP_TYPES:
            given = self._parse_zone_answer(answer)
            return self._format_zone_labels(
                [given.get(zone.id, "-") for zone in self.zone_ids])[:200]
        if self.question_type == 'explain':
            return answer[:1000] if isinstance(answer, str) else ""
        if self.question_type == 'lab':
            def text(step):
                choice_id = self._lab_choice_id(answer, step)
                return self.choice_ids.filtered(lambda c: c.id == choice_id).text or "-"
            return self.env._("Prediction: %(prediction)s — Conclusion: %(conclusion)s",
                              prediction=text('prediction'), conclusion=text('conclusion'))[:200]
        if self.question_type == 'long_division':
            answer = answer if isinstance(answer, dict) else {}
            steps = answer.get('steps') if isinstance(answer.get('steps'), list) else []
            digits = [self._parse_number(step.get('digit')) if isinstance(step, dict) else None
                      for step in steps]
            quotient = "".join("?" if digit is None else str(digit) for digit in digits).lstrip("0")
            remainder = self._parse_number(answer.get('remainder'))
            return self._format_division_result(
                quotient or "0", "?" if remainder is None else remainder)[:200]
        return str(answer or "")[:200]

    def _format_correct_answer(self):
        self.ensure_one()
        if self.question_type == 'choice':
            return self.choice_ids.filtered('is_correct').text
        if self.question_type == 'true_false':
            return self.env._("True") if self.correct_bool else self.env._("False")
        if self.question_type in MAP_TYPES:
            return self._format_zone_labels(self.zone_ids.mapped('label'))
        if self.question_type == 'long_division':
            return self._format_division_result(
                self.dividend // self.divisor, self.dividend % self.divisor)
        if self.question_type == 'explain':
            return self.model_answer
        if self.question_type == 'lab':
            return self.lab_conclusion_choice_ids.filtered('is_correct').text
        return self.answer_text.split("|")[0].strip()

    def _format_for_practice(self):
        """ Return what the student sees of the question: never the answer. """
        self.ensure_one()
        choices = [{'id': choice.id, 'text': choice.text} for choice in self.choice_ids
                   ] if self.question_type != 'lab' else []
        zones, cards, pieces = [], [], []
        if self.question_type in MAP_TYPES:
            # the spots without their names: the student must not find them in the page
            zones = [
                {'id': zone.id, 'number': number, 'x': zone.pos_x, 'y': zone.pos_y}
                for number, zone in enumerate(self.zone_ids, start=1)
            ]
        if self.question_type == 'map_label':
            cards = self.zone_ids.mapped('label') + self._distractor_list()
            random.shuffle(cards)
        if self.question_type == 'map_puzzle':
            # the shape of a piece tells its place: never its zone id
            pieces = [{
                'label': zone.label,
                'image': f"data:image/png;base64,{zone.piece_image.to_base64()}",
                'width': zone.piece_width,
            } for zone in self.zone_ids]
            random.shuffle(pieces)
        return {
            'id': self.id,
            'type': self.question_type,
            'prompt': self.prompt,
            'image': self.image and image_data_uri(self.image),
            'audio': self.audio and f"data:{self._audio_mimetype()};base64,{self.audio.to_base64()}",
            'difficulty': int(self.difficulty),
            'choices': choices,
            'zones': zones,
            'cards': cards,
            'pieces': pieces,
            # the layout only: the digits are checked by the server, step by step
            'division': {
                'dividend': str(self.dividend),
                'divisor': str(self.divisor),
                'steps': [{'end_col': step['end_col']} for step in self._division_steps()],
            } if self.question_type == 'long_division' else {},
            'lab': self._format_lab() if self.question_type == 'lab' else {},
        }

    def _format_lab(self):
        """ Return the bench of an experiment and its two questions, without the answers. """
        self.ensure_one()

        def step(prompt, choices):
            return {'prompt': prompt,
                    'choices': [{'id': choice.id, 'text': choice.text} for choice in choices]}

        return {
            'vessels': [{'id': vessel.id, 'kind': vessel.kind, 'content': vessel.content,
                         'label': vessel.label or ""} for vessel in self.lab_vessel_ids],
            'actions': [{'action': action.action, 'vessel_ids': action._target_vessels().ids}
                        for action in self.lab_action_ids],
            'prediction': step(self.lab_prediction, self.lab_prediction_choice_ids),
            'conclusion': step(self.lab_conclusion, self.lab_conclusion_choice_ids),
        }
