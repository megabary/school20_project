import base64

from odoo.tests import TransactionCase, new_test_user
from odoo.tools.binary import BinaryBytes

# a 1x1 transparent PNG
PNG_1PX = BinaryBytes(base64.b64decode(
    b'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII='))


class SchoolCommon(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, lang='en_US', tz='UTC'))
        group = 'smart_school.school_group_%s'
        cls.student_user, cls.other_student_user, cls.teacher = (
            new_test_user(cls.env, login, groups=group % role)
            for login, role in (
                ('school_student', 'student'), ('school_student_2', 'student'),
                ('school_teacher', 'teacher'))
        )
        cls.stage = cls.env.ref('smart_school.stage_grade_1')
        cls.other_stage = cls.env.ref('smart_school.stage_grade_2')
        cls.school_class = cls.env['school.class'].create(
            {'name': "1-A", 'stage_id': cls.stage.id, 'teacher_id': cls.teacher.id})
        cls.student, cls.other_student = cls.env['school.student'].create([
            {'name': "Sara", 'stage_id': cls.stage.id, 'class_id': cls.school_class.id,
             'user_id': cls.student_user.id},
            {'name': "Omar", 'stage_id': cls.stage.id, 'user_id': cls.other_student_user.id},
        ])
        cls.skill = cls.env['school.skill'].create({
            'name': "Test addition",
            'subject_id': cls.env.ref('smart_school.subject_math').id,
            'stage_id': cls.stage.id,
            'question_ids': [
                (0, 0, {'question_type': 'input', 'difficulty': '1', 'prompt': "1 + 1 = ?",
                        'answer_text': "2|two"}),
                (0, 0, {'question_type': 'choice', 'difficulty': '2', 'prompt': "2 + 2 = ?",
                        'choice_ids': [(0, 0, {'text': "4", 'is_correct': True}),
                                       (0, 0, {'text': "5"})]}),
                (0, 0, {'question_type': 'true_false', 'difficulty': '3',
                        'prompt': "3 + 3 = 6", 'correct_bool': True}),
            ],
        })
        cls.input_q, cls.choice_q, cls.bool_q = cls.skill.question_ids
        # on its own skill, so that the practice of cls.skill never picks it
        cls.map_skill = cls.env['school.skill'].create({
            'name': "Test map",
            'subject_id': cls.env.ref('smart_school.subject_math').id,
            'stage_id': cls.stage.id,
        })
        cls.map_q = cls.env['school.question'].create({
            'skill_id': cls.map_skill.id,
            'question_type': 'map_label',
            'difficulty': '1',
            'prompt': "Put the names on the map",
            'image': PNG_1PX,
            'zone_ids': [
                (0, 0, {'label': label, 'pos_x': x, 'pos_y': y, 'sequence': sequence})
                for sequence, (label, x, y) in enumerate(
                    [("Nile", 40, 50), ("Red Sea", 60, 45), ("نهر الفرات", 70, 20)])
            ],
            'distractor_labels': "Atlas | ",
        })

    def _practice(self, user=None):
        return self.env['school.student'].with_user(user or self.student_user)
