""" Activities created when the module is installed, so that it can be tried at once.

Each skill: (subject, stage, code, English name, Arabic name, questions). A question is
(type, difficulty, prompt, answer, explanation), the answer being, depending on the type:
the list of choices with the right one first, a boolean, or the accepted texts.
"""

C, TF, IN = 'choice', 'true_false', 'input'


def _counting():
    items = [(1, "🍎", 3), (1, "⭐", 2), (1, "🐟", 4), (2, "🌸", 6), (2, "🚗", 5),
             (2, "🍌", 7), (3, "⚽", 9), (3, "🐤", 8), (3, "🎈", 10)]
    return [
        (IN, d, f"كم عددها؟ {emoji * n}", str(n), f"نعدّها واحدة واحدة: العدد {n}.")
        for d, emoji, n in items
    ]


def _addition():
    pairs = [(1, 2, 3), (1, 4, 1), (1, 5, 2), (2, 7, 6), (2, 8, 5), (2, 9, 4),
             (3, 9, 8), (3, 12, 7), (3, 11, 9)]
    return [
        (IN, d, f"{a} + {b} = ?", str(a + b), f"{a} + {b} = {a + b}")
        for d, a, b in pairs
    ]


def _subtraction():
    pairs = [(1, 15, 3), (1, 19, 7), (1, 28, 5), (2, 42, 18), (2, 55, 27), (2, 63, 36),
             (3, 81, 47), (3, 100, 58), (3, 74, 39)]
    return [
        (IN, d, f"{a} - {b} = ?", str(a - b), f"{a} - {b} = {a - b}")
        for d, a, b in pairs
    ]


def _multiplication():
    pairs = [(1, 2, 3), (1, 5, 4), (1, 10, 6), (2, 3, 7), (2, 4, 6), (2, 6, 5),
             (3, 7, 8), (3, 9, 6), (3, 8, 8)]
    return [
        (IN, d, f"{a} × {b} = ?", str(a * b), f"{a} × {b} = {a * b}")
        for d, a, b in pairs
    ]


SKILLS = [
    ('subject_arabic', 'stage_kg', "A.1", "First letter of a word", "الحرف الأول من الكلمة", [
        (C, 1, "ما الحرف الأول في كلمة (بطة) 🦆؟", ["ب", "ت", "ن"], "بطة تبدأ بحرف الباء."),
        (C, 1, "ما الحرف الأول في كلمة (شمس) ☀️؟", ["ش", "س", "ص"], "شمس تبدأ بحرف الشين."),
        (C, 1, "ما الحرف الأول في كلمة (قمر) 🌙؟", ["ق", "ف", "ك"], "قمر تبدأ بحرف القاف."),
        (C, 2, "أي كلمة تبدأ بحرف (ت)؟", ["تفاحة", "برتقالة", "موزة"], "تفاحة تبدأ بالتاء."),
        (C, 2, "أي كلمة تبدأ بحرف (ج)؟", ["جمل", "حصان", "خروف"], "جمل تبدأ بالجيم."),
        (C, 2, "أي كلمة تبدأ بحرف (ع)؟", ["عصفور", "غزال", "نمر"], "عصفور تبدأ بالعين."),
        (IN, 3, "اكتب الحرف الأول من كلمة (نخلة) 🌴", "ن", "نخلة تبدأ بحرف النون."),
        (IN, 3, "اكتب الحرف الأول من كلمة (ورقة) 🍃", "و", "ورقة تبدأ بحرف الواو."),
        (IN, 3, "اكتب الحرف الأول من كلمة (سمكة) 🐟", "س", "سمكة تبدأ بحرف السين."),
    ]),
    ('subject_arabic', 'stage_grade_1', "A.2", "Singular and plural", "المفرد والجمع", [
        (C, 1, "ما جمع كلمة (كتاب)؟", ["كتب", "كاتب", "مكتبة"], "جمع كتاب: كتب."),
        (C, 1, "ما جمع كلمة (قلم)؟", ["أقلام", "قلمان", "قالم"], "جمع قلم: أقلام."),
        (C, 1, "ما مفرد كلمة (أولاد)؟", ["ولد", "والد", "مولود"], "مفرد أولاد: ولد."),
        (C, 2, "ما جمع كلمة (بيت)؟", ["بيوت", "بيتان", "مبيت"], "جمع بيت: بيوت."),
        (TF, 2, "جمع كلمة (شجرة) هو (أشجار).", True, "نعم، جمع شجرة: أشجار."),
        (TF, 2, "جمع كلمة (نجمة) هو (نجمتان).", False, "نجمتان مثنى، والجمع: نجوم."),
        (IN, 3, "اكتب جمع كلمة (باب)", "أبواب|ابواب", "جمع باب: أبواب."),
        (IN, 3, "اكتب مفرد كلمة (أطفال)", "طفل", "مفرد أطفال: طفل."),
        (IN, 3, "اكتب جمع كلمة (مدرسة)", "مدارس", "جمع مدرسة: مدارس."),
    ]),
    ('subject_arabic', 'stage_grade_2', "A.3", "Opposites", "الأضداد", [
        (C, 1, "ما عكس كلمة (كبير)؟", ["صغير", "طويل", "جميل"], "عكس كبير: صغير."),
        (C, 1, "ما عكس كلمة (حار)؟", ["بارد", "دافئ", "مالح"], "عكس حار: بارد."),
        (C, 1, "ما عكس كلمة (ليل)؟", ["نهار", "مساء", "قمر"], "عكس ليل: نهار."),
        (C, 2, "ما عكس كلمة (سريع)؟", ["بطيء", "قوي", "خفيف"], "عكس سريع: بطيء."),
        (C, 2, "ما عكس كلمة (فرح)؟", ["حزن", "ضحك", "لعب"], "عكس فرح: حزن."),
        (TF, 2, "عكس كلمة (قريب) هو (بعيد).", True, "نعم، عكس قريب: بعيد."),
        (IN, 3, "اكتب عكس كلمة (طويل)", "قصير", "عكس طويل: قصير."),
        (IN, 3, "اكتب عكس كلمة (نظيف)", "متسخ|وسخ|قذر", "عكس نظيف: متسخ."),
        (IN, 3, "اكتب عكس كلمة (يفتح)", "يغلق|يقفل", "عكس يفتح: يغلق."),
    ]),
    ('subject_arabic', 'stage_grade_3', "A.4", "Noun, verb or particle", "اسم أم فعل أم حرف", [
        (C, 1, "كلمة (يكتب) هي:", ["فعل", "اسم", "حرف"], "يكتب فعل: يدل على عمل."),
        (C, 1, "كلمة (مدرسة) هي:", ["اسم", "فعل", "حرف"], "مدرسة اسم: تدل على مكان."),
        (C, 1, "كلمة (في) هي:", ["حرف", "اسم", "فعل"], "في حرف جر."),
        (C, 2, "كلمة (لعبَ) هي:", ["فعل", "اسم", "حرف"], "لعب فعل ماض."),
        (C, 2, "كلمة (عصفور) هي:", ["اسم", "فعل", "حرف"], "عصفور اسم حيوان."),
        (TF, 2, "كلمة (على) فعل.", False, "على حرف جر وليست فعلاً."),
        (C, 3, "ما الفعل في جملة (يقرأ أحمد القصة)؟", ["يقرأ", "أحمد", "القصة"],
         "يقرأ هو الفعل."),
        (C, 3, "ما الاسم في جملة (ذهب الولد إلى السوق)؟", ["الولد", "ذهب", "إلى"],
         "الولد اسم."),
        (C, 3, "ما الحرف في جملة (جلست على الكرسي)؟", ["على", "جلست", "الكرسي"],
         "على حرف جر."),
    ]),
    ('subject_english', 'stage_kg', "E.1", "Colors", "الألوان", [
        (C, 1, "ما معنى كلمة Red؟", ["أحمر", "أزرق", "أخضر"], "Red = أحمر"),
        (C, 1, "ما معنى كلمة Blue؟", ["أزرق", "أصفر", "أسود"], "Blue = أزرق"),
        (C, 1, "ما معنى كلمة Green؟", ["أخضر", "أحمر", "أبيض"], "Green = أخضر"),
        (C, 2, "What color is the sun ☀️?", ["Yellow", "Blue", "Black"],
         "The sun is yellow: أصفر."),
        (C, 2, "What color is a leaf 🍃?", ["Green", "Red", "White"], "A leaf is green."),
        (C, 2, "What color is the sky 🌤️?", ["Blue", "Green", "Brown"], "The sky is blue."),
        (IN, 3, "اكتب بالإنجليزية: أحمر", "red", "أحمر = red"),
        (IN, 3, "اكتب بالإنجليزية: أسود", "black", "أسود = black"),
        (IN, 3, "اكتب بالإنجليزية: أبيض", "white", "أبيض = white"),
    ]),
    ('subject_english', 'stage_grade_1', "E.2", "Animals", "الحيوانات", [
        (C, 1, "🐱 is a ...", ["cat", "dog", "cow"], "🐱 = cat = قطة"),
        (C, 1, "🐶 is a ...", ["dog", "cat", "fish"], "🐶 = dog = كلب"),
        (C, 1, "🐟 is a ...", ["fish", "bird", "horse"], "🐟 = fish = سمكة"),
        (C, 2, "ما معنى كلمة Camel؟", ["جمل", "حصان", "خروف"], "Camel = جمل 🐪"),
        (C, 2, "ما معنى كلمة Bird؟", ["طائر", "قطة", "أسد"], "Bird = طائر 🐦"),
        (TF, 2, "Lion 🦁 means أسد.", True, "Lion = أسد"),
        (IN, 3, "Write in English: 🐄", "cow", "🐄 = cow"),
        (IN, 3, "Write in English: 🐎", "horse", "🐎 = horse"),
        (IN, 3, "Write in English: 🐪", "camel", "🐪 = camel"),
    ]),
    ('subject_english', 'stage_grade_2', "E.3", "Numbers in words", "الأعداد بالكلمات", [
        (C, 1, "three = ?", ["3", "5", "8"], "three = 3"),
        (C, 1, "five = ?", ["5", "2", "9"], "five = 5"),
        (C, 1, "eight = ?", ["8", "6", "3"], "eight = 8"),
        (C, 2, "12 = ?", ["twelve", "twenty", "two"], "12 = twelve"),
        (C, 2, "15 = ?", ["fifteen", "fifty", "five"], "15 = fifteen"),
        (TF, 2, "twenty = 20", True, "twenty = 20"),
        (IN, 3, "Write the number in words: 7", "seven", "7 = seven"),
        (IN, 3, "Write the number in words: 10", "ten", "10 = ten"),
        (IN, 3, "Write the number in words: 11", "eleven", "11 = eleven"),
    ]),
    ('subject_english', 'stage_grade_3', "E.4", "English opposites", "الأضداد بالإنجليزية", [
        (C, 1, "The opposite of big is ...", ["small", "tall", "long"], "big ≠ small"),
        (C, 1, "The opposite of hot is ...", ["cold", "warm", "sunny"], "hot ≠ cold"),
        (C, 1, "The opposite of happy is ...", ["sad", "funny", "good"], "happy ≠ sad"),
        (C, 2, "The opposite of fast is ...", ["slow", "quick", "strong"], "fast ≠ slow"),
        (TF, 2, "The opposite of open is close.", True, "open ≠ close"),
        (TF, 2, "The opposite of day is morning.", False, "day ≠ night"),
        (IN, 3, "Write the opposite of: up", "down", "up ≠ down"),
        (IN, 3, "Write the opposite of: old", "new|young", "old ≠ new / young"),
        (IN, 3, "Write the opposite of: full", "empty", "full ≠ empty"),
    ]),
    ('subject_math', 'stage_kg', "M.1", "Counting to 10", "العد حتى 10", _counting()),
    ('subject_math', 'stage_grade_1', "M.2", "Addition within 20", "الجمع حتى 20", _addition()),
    ('subject_math', 'stage_grade_2', "M.3", "Subtraction within 100", "الطرح حتى 100",
     _subtraction()),
    ('subject_math', 'stage_grade_3', "M.4", "Multiplication tables", "جدول الضرب",
     _multiplication()),
]


def _question_vals(question_type, difficulty, prompt, answer, explanation):
    vals = {
        'question_type': question_type,
        'difficulty': str(difficulty),
        'prompt': prompt,
        'explanation': explanation,
    }
    if question_type == C:
        vals['choice_ids'] = [
            (0, 0, {'text': text, 'is_correct': index == 0, 'sequence': index})
            for index, text in enumerate(answer)
        ]
    elif question_type == TF:
        vals['correct_bool'] = answer
    else:
        vals['answer_text'] = answer
    return vals


def create_sample_content(env):
    Skill = env['school.skill'].with_context(lang='en_US', mail_create_nolog=True)
    for sequence, (subject, stage, code, name, arabic_name, questions) in enumerate(SKILLS):
        skill = Skill.create({
            'subject_id': env.ref(f'smart_school.{subject}').id,
            'stage_id': env.ref(f'smart_school.{stage}').id,
            'code': code,
            'name': name,
            'sequence': sequence,
            'question_ids': [(0, 0, _question_vals(*question)) for question in questions],
        })
        skill.update_field_translations('name', {'ar_001': arabic_name})
