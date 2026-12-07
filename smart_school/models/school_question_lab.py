from odoo import api, fields, models
from odoo.exceptions import ValidationError

# The keys below are also those of static/src/practice/lab/lab_library.js, which draws the
# vessels and holds the reaction rules: add a key on both sides.
LAB_KINDS = [
    ('jar', "Glass Jar"),
    ('bag', "Plastic Bag"),
    ('test_tube', "Test Tube"),
]
LAB_CONTENTS = [
    ('oxygen', "Oxygen"),
    ('nitrogen', "Nitrogen"),
    ('carbon_dioxide', "Carbon Dioxide"),
    ('room_air', "Room Air"),
    ('empty', "Empty"),
]
LAB_ACTIONS = [
    ('collect_gas', "Collect the gas over water"),
    ('candle', "Lower a burning candle"),
    ('blow', "Blow into the bag"),
    ('limewater', "Add limewater and shake"),
]
# the vessel kinds each action can be done on
ACTION_KINDS = {
    'collect_gas': {'jar'},
    'candle': {'jar'},
    'blow': {'bag'},
    'limewater': {'jar', 'bag', 'test_tube'},
}


class SchoolQuestionLabVessel(models.Model):
    """ A vessel on the bench of an experiment, with what it holds at the start. """
    _name = 'school.question.lab.vessel'
    _description = "Experiment Vessel"
    _order = 'sequence, id'

    question_id = fields.Many2one(
        'school.question', required=True, index=True, ondelete='cascade')
    sequence = fields.Integer(default=10)
    kind = fields.Selection(LAB_KINDS, required=True, default='jar')
    content = fields.Selection(LAB_CONTENTS, required=True, default='room_air')
    label = fields.Char(help="Shown under the vessel; the name of its content when empty.")

    @api.depends('kind', 'content', 'label')
    def _compute_display_name(self):
        kinds, contents = dict(self._fields['kind']._description_selection(self.env)), \
            dict(self._fields['content']._description_selection(self.env))
        for vessel in self:
            vessel.display_name = vessel.label or (
                f"{kinds.get(vessel.kind, '')}: {contents.get(vessel.content, '')}")


class SchoolQuestionLabAction(models.Model):
    """ A step of an experiment: the student does the action on each of its vessels. """
    _name = 'school.question.lab.action'
    _description = "Experiment Action"
    _order = 'sequence, id'

    question_id = fields.Many2one(
        'school.question', required=True, index=True, ondelete='cascade')
    sequence = fields.Integer(default=10)
    action = fields.Selection(LAB_ACTIONS, required=True)
    vessel_ids = fields.Many2many(
        'school.question.lab.vessel', 'school_question_lab_action_vessel_rel',
        'action_id', 'vessel_id', string="Vessels",
        help="The vessels the action is done on; all those it can be done on when empty.")

    def _target_vessels(self):
        """ Return the vessels the student does the action on. """
        self.ensure_one()
        return self.vessel_ids or self.question_id.lab_vessel_ids.filtered(
            lambda vessel: vessel.kind in ACTION_KINDS[self.action])

    def _has_valid_targets(self):
        """ Return whether the action can be done on at least one vessel, and only on vessels
        of its experiment it can be done on. """
        self.ensure_one()
        vessels = self._target_vessels()
        return bool(vessels) and vessels.question_id == self.question_id and all(
            vessel.kind in ACTION_KINDS[self.action] for vessel in vessels)

    @api.constrains('action', 'vessel_ids', 'question_id')
    def _check_vessels(self):
        for action in self:
            if not action._has_valid_targets():
                raise ValidationError(self.env._(
                    "The action \"%(action)s\" of experiment \"%(question)s\" needs vessels of "
                    "this experiment it can be done on.",
                    action=dict(self._fields['action']._description_selection(self.env))[
                        action.action],
                    question=action.question_id.prompt))
