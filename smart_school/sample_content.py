""" Activities created when the module is installed, so that it can be tried at once.

Each skill: (subject, stage, code, English name, Arabic name, questions). A question is
(type, difficulty, prompt, answer, explanation), the answer being, depending on the type:
the list of choices with the right one first, a boolean, or the accepted texts.

A map labelling question is (type, difficulty, prompt, spots, explanation, extra names), a
spot being (name, longitude, latitude) on the blank map of the Arab world. An explained
question is (type, difficulty, prompt, model answer, ideas), an idea being (name, keywords).
A country puzzle is (type, difficulty, prompt, puzzle key, explanation), the key naming a
puzzle of data/puzzle/puzzles.json, drawn by tools/make_arab_puzzles.py.
"""
import json

from odoo.tools.binary import BinaryBytes
from odoo.tools.misc import file_open

C, TF, IN, MAP, EX, PUZZLE = 'choice', 'true_false', 'input', 'map_label', 'explain', 'map_puzzle'
DIV = 'long_division'
LAB = 'lab'

# the area drawn by tools/make_arab_world_map.py: longitude min, max, latitude min, max
MAP_BOUNDS = (-18, 60, -5, 40)
MAP_IMAGE = 'smart_school/data/arab_world_map.png'
PUZZLE_DIR = 'smart_school/data/puzzle'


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


def _map_position(lon, lat):
    """ Return the place of a point on the blank map, in percent from its top-left corner. """
    lon_min, lon_max, lat_min, lat_max = MAP_BOUNDS
    return (
        round((lon - lon_min) / (lon_max - lon_min) * 100, 2),
        round((lat_max - lat) / (lat_max - lat_min) * 100, 2),
    )


SOCIAL_SKILLS = [
    ('subject_social', 'stage_grade_5', "S.1", "Map of the Arab world", "خريطة الوطن العربي", [
        (MAP, 1, "ضع اسم كل بحر أو محيط في مكانه على خريطة الوطن العربي", [
            ("البحر المتوسط", 18, 34), ("البحر الأحمر", 38, 20.5),
            ("الخليج العربي", 51, 27.3), ("بحر العرب", 58, 15),
            ("المحيط الأطلسي", -14, 32),
        ], "يطل الوطن العربي على البحر المتوسط شمالاً والمحيط الأطلسي غرباً، "
           "ويقع البحر الأحمر بين قارتي إفريقيا وآسيا.", ""),
        (MAP, 2, "ضع اسم كل نهر أو خليج في مكانه على الخريطة", [
            ("نهر النيل", 30.8, 28.1), ("نهر الفرات", 40.1, 35.3),
            ("نهر دجلة", 43.1, 36.3), ("خليج عدن", 48, 12.3),
        ], "يجري نهر النيل في مصر والسودان، ويجري دجلة والفرات في العراق وسوريا.",
         "نهر الأردن"),
        (MAP, 3, "ضع اسم كل سلسلة جبال أو صحراء في مكانها على الخريطة", [
            ("جبال أطلس", -5.8, 31.9), ("الصحراء الكبرى", 2, 26),
            ("صحراء الربع الخالي", 50.3, 20.2), ("جبال الحجاز", 37.8, 26.1),
        ], "تمتد جبال أطلس في المغرب والجزائر وتونس، والربع الخالي في جنوب شبه الجزيرة "
           "العربية.", "جبال الألب|صحراء جوبي"),
        (MAP, 3, "ضع اسم كل مضيق أو قناة في مكانه على الخريطة", [
            ("مضيق جبل طارق", -5.6, 35.95), ("قناة السويس", 32.35, 30.5),
            ("مضيق باب المندب", 43.4, 12.6), ("مضيق هرمز", 56.4, 26.6),
        ], "المضيق ممر مائي ضيق يصل بين بحرين، أما قناة السويس فممر حفره الإنسان.",
         "مضيق البوسفور"),
    ]),
    ('subject_social', 'stage_grade_5', "S.2", "Scientific terms", "المصطلحات العلمية", [
        (C, 1, "مسطح مائي واسع مالح يغطي معظم سطح الأرض:", ["المحيط", "النهر", "البحيرة"],
         "المحيط أكبر المسطحات المائية المالحة."),
        (C, 1, "أرض مرتفعة عمّا حولها لها قمة وسفوح:", ["الجبل", "السهل", "الوادي"],
         "الجبل أرض مرتفعة لها قمة وسفوح."),
        (C, 1, "أرض منبسطة قليلة الارتفاع تصلح للزراعة:", ["السهل", "الهضبة", "الصحراء"],
         "السهل أرض منبسطة قليلة الارتفاع."),
        (C, 2, "ممر مائي ضيق يصل بين بحرين:", ["المضيق", "الخليج", "الجزيرة"],
         "مثل مضيق باب المندب بين البحر الأحمر وخليج عدن."),
        (C, 2, "جزء من البحر يتوغل في اليابس:", ["الخليج", "الرأس", "المضيق"],
         "مثل الخليج العربي."),
        (C, 2, "أرض مرتفعة سطحها مستوٍ نسبياً:", ["الهضبة", "الجبل", "السهل"],
         "الهضبة مرتفعة كالجبل لكن سطحها مستوٍ."),
        (IN, 3, "اكتب المصطلح: أرض يحيط بها الماء من جميع الجهات", "جزيرة|الجزيرة",
         "الجزيرة أرض يحيط بها الماء من كل الجهات."),
        (IN, 3, "اكتب المصطلح: أرض يحيط بها الماء من ثلاث جهات", "شبه جزيرة|شبه الجزيرة",
         "مثل شبه الجزيرة العربية."),
        (IN, 3, "اكتب المصطلح: مجرى مائي عذب يجري من المنبع إلى المصب", "نهر|النهر",
         "النهر يجري من المنبع إلى المصب."),
    ]),
]


EXPLAIN_SKILLS = [
    ('subject_social', 'stage_grade_5', "S.3", "Explain why", "علّل", [
        (EX, 1, "علّل: قلة الزراعة في الصحراء الكبرى.",
         "لأن مناخها جاف شديد الحرارة وأمطارها قليلة.",
         [("المناخ جاف وحار", "جاف|جفاف|حار|حرار"), ("قلة الأمطار", "مطر|امطار")]),
        (EX, 1, "علّل: تركّز السكان في مصر حول وادي النيل ودلتاه.",
         "لتوفر المياه العذبة من نهر النيل، وخصوبة التربة الصالحة للزراعة.",
         [("توفر المياه", "مياه|ماء|نهر|النيل"), ("خصوبة التربة والزراعة", "تربه|خصوب|خصب|زراع")]),
        (EX, 2, "علّل: أهمية موقع الوطن العربي.",
         "لأنه يتوسط قارات العالم القديم آسيا وإفريقيا وأوروبا، ويطل على بحار ومضايق مهمة "
         "للتجارة.",
         [("يتوسط القارات", "يتوسط|وسط|قارات|قاره"), ("يطل على بحار ومضايق", "بحار|بحر|مضايق|مضيق|ممر")]),
        (EX, 2, "علّل: أهمية قناة السويس.",
         "لأنها تربط البحر المتوسط بالبحر الأحمر، فتختصر طريق التجارة بين الشرق والغرب.",
         [("تربط بين بحرين", "تربط|يربط|تصل|ربط"), ("تختصر طريق التجارة", "تختصر|اختصار|تقصر|اقصر|تجار")]),
        (EX, 3, "بمَ تفسّر: شدة الحرارة في جنوب الوطن العربي؟",
         "لقربه من دائرة الاستواء، فتسقط عليه أشعة الشمس عمودية.",
         [("القرب من خط الاستواء", "استوا"), ("أشعة الشمس عمودية", "عمودي|اشعه|الشمس")]),
        (EX, 3, "علّل: انتشار حرفة الرعي في البوادي العربية.",
         "لنمو الحشائش بعد سقوط الأمطار القليلة، وقلة الأراضي الصالحة للزراعة.",
         [("نمو الحشائش", "حشائش|عشب|اعشاب|نبات|مراعي"), ("قلة الأراضي الزراعية", "زراع")]),
    ]),
]


PUZZLE_SKILLS = [
    ('subject_social', 'stage_grade_5', "S.4", "Countries of the Arab world", "دول الوطن العربي", [
        (PUZZLE, 1, "ضع كل دولة من دول المغرب العربي في مكانها على الخريطة", 'maghreb',
         "دول المغرب العربي في شمال غرب إفريقيا: المغرب والجزائر وتونس وليبيا وموريتانيا."),
        (PUZZLE, 1, "ضع كل دولة من دول الشام والعراق في مكانها على الخريطة", 'levant',
         "تطل لبنان وسوريا وفلسطين على البحر المتوسط، والأردن والعراق شرقها."),
        (PUZZLE, 2, "ضع كل دولة من دول وادي النيل والقرن الإفريقي في مكانها", 'nile',
         "يجري النيل في مصر والسودان، وتقع الصومال وجيبوتي في القرن الإفريقي، وجزر القمر في "
         "المحيط الهندي."),
        (PUZZLE, 2, "ضع كل دولة من دول شبه الجزيرة العربية في مكانها على الخريطة", 'peninsula',
         "السعودية أكبر دول شبه الجزيرة العربية، والبحرين جزيرة في الخليج العربي."),
        (PUZZLE, 3, "أكمل خريطة الوطن العربي: ضع كل دولة في مكانها", 'full',
         "يمتد الوطن العربي من المحيط الأطلسي غرباً إلى الخليج العربي شرقاً."),
    ]),
    ('subject_social', 'stage_grade_5', "S.5", "Relief of the Arab world", "تضاريس الوطن العربي", [
        (MAP, 1, "ضع اسم كل هضبة في مكانها على خريطة الوطن العربي", [
            ("هضبة إفريقيا الشمالية", 8, 28), ("هضبة نجد", 44.5, 24.5),
            ("هضبة حضرموت", 49, 15.5), ("هضبة بادية الشام", 39, 33),
        ], "الهضاب أكثر مظاهر السطح انتشاراً في الوطن العربي، وأكبرها هضبة إفريقيا الشمالية.",
         ""),
        (MAP, 2, "ضع اسم كل سهل أو مرتفع في مكانه على الخريطة", [
            ("سهول نهر النيل", 32.6, 25.7), ("سهول دجلة والفرات", 45, 32.5),
            ("جبال طوروس", 35, 37.6), ("مرتفعات اليمن", 44, 15),
        ], "كوّنت الأنهار السهول الفيضية في مصر والسودان والعراق، وترتفع جبال اليمن في جنوب "
           "غرب شبه الجزيرة العربية.", ""),
        (MAP, 3, "ضع اسم كل واحة أو وادٍ أو جبل في مكانه على الخريطة", [
            ("واحة سيوة", 25.5, 29.2), ("واحة عين صالح", 2.5, 27.2),
            ("وادي العلاقي", 33.5, 22.5), ("وادي الدواسر", 45.5, 20.5),
            ("جبال أطلس", -5.5, 32),
        ], "سيوة واحة في صحراء مصر الغربية، وعين صالح في صحراء الجزائر، والعلاقي وادٍ جاف "
           "في جنوب مصر، والدواسر في السعودية.", "جبال الألب"),
        (C, 1, "أكثر مظاهر السطح انتشاراً في الوطن العربي:", ["الهضاب", "الجبال", "السهول"],
         "تغطي الهضاب معظم مساحة الوطن العربي."),
        (C, 1, "أرض منخفضة وسط الصحراء، فيها مياه جوفية يعيش حولها الناس:",
         ["الواحة", "الكثبان الرملية", "الوادي الجاف"],
         "الواحة أرض منخفضة يصل إليها الماء الجوفي فيزرعها السكان."),
        (TF, 1, "تقع هضبة نجد في وسط شبه الجزيرة العربية.", True,
         "نعم، هضبة نجد في الوسط، وبادية الشام في الشمال، وحضرموت في الجنوب."),
        (C, 2, "ما المصطلح: نحت الصخور ونقلها وإرسابها بفعل المياه؟",
         ["التعرية المائية", "التعرية الهوائية", "الحركات الالتوائية"],
         "التعرية المائية تقوم بها المياه، والهوائية تقوم بها الرياح."),
        (C, 2, "ما المصطلح: نحت الصخور ونقلها وإرسابها بفعل الرياح؟",
         ["التعرية الهوائية", "التعرية المائية", "الحركات الانكسارية"],
         "الرياح تنحت الصخور وتنقل الرمال، فتكوّن الكثبان الرملية."),
        (C, 2, "مجرى كانت تملؤه المياه قديماً ثم جفّ:", ["الوادي الجاف", "النهر", "المضيق"],
         "مثل وادي العلاقي في مصر ووادي الدواسر في السعودية."),
        (TF, 2, "نشأت جبال أطلس بفعل الحركات الانكسارية.", False,
         "جبال أطلس التوائية، أما جبال البحر الأحمر فانكسارية."),
        (C, 3, "سهول كوّنتها الأنهار بما ترسبه من طمي:",
         ["السهول الفيضية", "السهول الساحلية", "السهول الصحراوية"],
         "مثل سهول النيل في مصر والسودان، ودجلة والفرات في العراق."),
        (C, 3, "أكبر هضاب الوطن العربي مساحة:",
         ["هضبة إفريقيا الشمالية", "هضبة نجد", "هضبة حضرموت"],
         "تمتد من البحر الأحمر شرقاً إلى المحيط الأطلسي غرباً."),
        (IN, 3, "اكتب المصطلح: تجمعات من الرمال الخفيفة كوّنتها الرياح",
         "كثبان رملية|الكثبان الرملية|كثبان|الكثبان",
         "الكثبان الرملية تنتشر في الصحاري، مثل بحر الرمال العظيم بين مصر وليبيا."),
        (EX, 1, "بمَ تفسّر: قيام الزراعة في الواحات؟",
         "لوجود المياه الجوفية التي يروي بها السكان أرضهم.",
         [("وجود المياه الجوفية", "جوفي|ابار|بئر|عيون|مياه|ماء")]),
        (EX, 2, "علّل: أهمية الأودية الجافة.",
         "لأنها تُستخدم طرقاً للنقل والمواصلات، ويُستخرج منها الماء الجوفي.",
         [("طرق للنقل", "طرق|طريق|نقل|مواصلات"), ("استخراج المياه الجوفية", "جوفي|مياه|ماء|ابار|بئر")]),
        (EX, 2, "علّل: أهمية السهول الفيضية في الوطن العربي.",
         "لأن تربتها خصبة من رواسب الأنهار، فتصلح للزراعة ويتركز فيها السكان.",
         [("خصوبة التربة", "خصب|خصوب|تربه|طمي|رواسب"), ("الزراعة وتركز السكان", "زراع|سكان|يتركز|تركز")]),
        (EX, 3, "ما النتائج المترتبة على حدوث الحركات الالتوائية في الوطن العربي؟",
         "نشأت الجبال الالتوائية، مثل جبال أطلس.",
         [("نشأة جبال", "جبال|جبل"), ("مثال: جبال أطلس", "اطلس|طوروس|زاجروس")]),
        (EX, 3, "ما النتائج المترتبة على حدوث الحركات الانكسارية في الوطن العربي؟",
         "نشأت الجبال الانكسارية، مثل سلاسل جبال البحر الأحمر.",
         [("نشأة جبال", "جبال|جبل"), ("مثال: جبال البحر الأحمر", "الاحمر")]),
    ]),
]


def _division():
    pairs = [(1, 84, 4), (1, 96, 3), (1, 75, 5), (2, 612, 3), (2, 824, 4), (2, 945, 9),
             (3, 1350, 25), (3, 987, 12), (3, 4536, 18)]
    return [(DIV, d, a, b) for d, a, b in pairs]


DIVISION_SCIENCE_SKILLS = [
    ('subject_math', 'stage_grade_4', "M.5", "Long division", "القسمة المطوّلة", _division()),
    ('subject_science', 'stage_grade_4', "SC.1", "Parts of a plant", "أجزاء النبات", [
        (C, 1, "أي جزء من النبات يمتص الماء من التربة؟", ["الجذر", "الورقة", "الزهرة"],
         "الجذر يثبّت النبات في التربة ويمتص منها الماء والأملاح."),
        (C, 1, "أي جزء من النبات يصنع الغذاء؟", ["الورقة", "الجذر", "الساق"],
         "الورقة الخضراء تصنع الغذاء من الماء وثاني أكسيد الكربون بضوء الشمس."),
        (TF, 1, "الساق تنقل الماء من الجذر إلى الأوراق.", True,
         "نعم، الساق تحمل النبات وتنقل الماء والغذاء بين أجزائه."),
        (C, 2, "من أي جزء تتكوّن البذور والثمار؟", ["الزهرة", "الجذر", "الساق"],
         "الزهرة عضو التكاثر في النبات، ومنها تتكوّن الثمار وبداخلها البذور."),
        (TF, 2, "يصنع النبات غذاءه في الظلام التام.", False,
         "يحتاج النبات إلى ضوء الشمس ليصنع غذاءه."),
        (C, 2, "ماذا يحتاج النبات ليصنع غذاءه؟",
         ["الماء وثاني أكسيد الكربون وضوء الشمس", "الملح والسكر", "التراب فقط"],
         "يصنع النبات غذاءه من الماء وثاني أكسيد الكربون في وجود ضوء الشمس."),
        (IN, 3, "اكتب اسم الصبغة الخضراء في أوراق النبات", "الكلوروفيل|كلوروفيل|اليخضور|يخضور",
         "الكلوروفيل (اليخضور) يمتص ضوء الشمس ليصنع النبات غذاءه."),
        (C, 3, "ما الغاز الذي يخرجه النبات وهو يصنع غذاءه؟",
         ["الأكسجين", "ثاني أكسيد الكربون", "النيتروجين"],
         "يخرج النبات الأكسجين الذي نتنفسه."),
        (TF, 3, "جذور بعض النباتات تخزّن الغذاء، مثل الجزر.", True,
         "الجزر جذر يخزّن فيه النبات الغذاء."),
    ]),
    ('subject_science', 'stage_grade_4', "SC.2", "States of matter", "حالات المادة", [
        (C, 1, "في أي حالة يكون الثلج؟", ["صلبة", "سائلة", "غازية"],
         "الثلج ماء في الحالة الصلبة."),
        (C, 1, "في أي حالة يكون العصير؟", ["سائلة", "صلبة", "غازية"],
         "العصير سائل: يأخذ شكل الإناء الذي نضعه فيه."),
        (TF, 1, "بخار الماء مادة في الحالة الغازية.", True,
         "نعم، عندما يغلي الماء يتحول إلى بخار، وهو غاز."),
        (C, 2, "ماذا نسمي تحوّل الماء من سائل إلى بخار بالتسخين؟", ["التبخر", "التجمد", "الانصهار"],
         "التبخر تحوّل السائل إلى غاز بالتسخين."),
        (C, 2, "ماذا نسمي تحوّل الثلج إلى ماء؟", ["الانصهار", "التكثف", "التبخر"],
         "الانصهار تحوّل المادة الصلبة إلى سائلة بالحرارة."),
        (TF, 2, "للمادة السائلة شكل ثابت.", False,
         "السائل يأخذ شكل الإناء، أما الصلب فشكله ثابت."),
        (IN, 3, "اكتب اسم تحوّل بخار الماء إلى قطرات ماء عندما يبرد",
         "التكثف|تكثف|التكاثف|تكاثف", "يتكثف بخار الماء على الزجاج البارد فيصير قطرات."),
        (C, 3, "عند أي درجة حرارة يغلي الماء النقي؟", ["100 درجة", "0 درجة", "50 درجة"],
         "يغلي الماء النقي عند 100 درجة مئوية، ويتجمد عند صفر."),
        (C, 3, "أي هذه المواد تأخذ شكل الإناء وحجمه معاً؟", ["الغاز", "السائل", "الصلب"],
         "الغاز يملأ الإناء كله، والسائل يأخذ شكله فقط، والصلب شكله ثابت."),
    ]),
    ('subject_science', 'stage_grade_4', "SC.3", "The digestive system", "الجهاز الهضمي", [
        (C, 1, "أين تبدأ عملية الهضم؟", ["في الفم", "في المعدة", "في الأمعاء"],
         "يبدأ الهضم في الفم: الأسنان تقطع الطعام واللعاب يبلّله."),
        (C, 1, "ما الأنبوب الذي ينقل الطعام من الفم إلى المعدة؟", ["المريء", "القصبة الهوائية", "الأمعاء"],
         "المريء أنبوب يصل الفم بالمعدة."),
        (TF, 1, "الأسنان تقطّع الطعام وتطحنه.", True, "نعم، الأسنان تقطّع الطعام وتطحنه ليسهل بلعه."),
        (C, 2, "في أي عضو يُمتص معظم الغذاء المهضوم إلى الدم؟",
         ["الأمعاء الدقيقة", "المعدة", "المريء"],
         "الأمعاء الدقيقة يُمتص فيها الغذاء المهضوم إلى الدم."),
        (C, 2, "ما ترتيب مرور الطعام في الجهاز الهضمي؟",
         ["الفم ثم المريء ثم المعدة ثم الأمعاء الدقيقة ثم الأمعاء الغليظة",
          "الفم ثم المعدة ثم المريء ثم الأمعاء الغليظة ثم الأمعاء الدقيقة",
          "المعدة ثم الفم ثم المريء ثم الأمعاء الدقيقة ثم الأمعاء الغليظة"],
         "يمر الطعام من الفم إلى المريء، ثم المعدة، ثم الأمعاء الدقيقة، ثم الأمعاء الغليظة."),
        (TF, 2, "المعدة تفرز عصارة تساعد على هضم الطعام.", True,
         "نعم، العصارة المعدية تهضم جزءاً من الطعام."),
        (IN, 3, "اكتب اسم السائل الذي تفرزه الغدد في الفم ليبلّل الطعام", "اللعاب|لعاب",
         "اللعاب يبلّل الطعام ويبدأ هضم بعضه."),
        (C, 3, "ماذا يُمتص في الأمعاء الغليظة؟", ["الماء", "البروتين", "الهواء"],
         "تمتص الأمعاء الغليظة الماء من بقايا الطعام."),
        (TF, 3, "الكبد من أعضاء الجهاز الهضمي، ويفرز العصارة الصفراء.", True,
         "الكبد يفرز العصارة الصفراء التي تساعد على هضم الدهون."),
    ]),
]


def _division_question_vals(difficulty, dividend, divisor):
    return {
        'question_type': DIV,
        'difficulty': str(difficulty),
        'prompt': f"اقسم قسمة مطوّلة: {dividend} ÷ {divisor}",
        'dividend': dividend,
        'divisor': divisor,
        'explanation': f"{dividend} ÷ {divisor} = {dividend // divisor}، والباقي {dividend % divisor}. "
                       f"للتحقق: {dividend // divisor} × {divisor} + {dividend % divisor} = {dividend}.",
    }


def _puzzle_question_vals(difficulty, prompt, key, explanation):
    with file_open(f'{PUZZLE_DIR}/puzzles.json') as file:
        puzzle = json.load(file)[key]

    def read(name):
        with file_open(f'{PUZZLE_DIR}/{name}', 'rb') as file:
            return BinaryBytes(file.read())

    return {
        'question_type': PUZZLE,
        'difficulty': str(difficulty),
        'prompt': prompt,
        'explanation': explanation,
        'image': read(puzzle['map']),
        'zone_ids': [
            (0, 0, {'label': piece['label'], 'sequence': index, 'pos_x': piece['x'],
                    'pos_y': piece['y'], 'piece_width': piece['width'],
                    'piece_image': read(piece['file'])})
            for index, piece in enumerate(puzzle['pieces'])
        ],
    }


def _explain_question_vals(difficulty, prompt, model_answer, ideas):
    return {
        'question_type': EX,
        'difficulty': str(difficulty),
        'prompt': prompt,
        'model_answer': model_answer,
        'idea_ids': [
            (0, 0, {'name': name, 'keywords': keywords, 'sequence': index})
            for index, (name, keywords) in enumerate(ideas)
        ],
    }


def _map_question_vals(difficulty, prompt, spots, explanation, extra_names, image):
    return {
        'question_type': MAP,
        'difficulty': str(difficulty),
        'prompt': prompt,
        'explanation': explanation,
        'image': BinaryBytes(image),
        'distractor_labels': extra_names,
        'zone_ids': [
            (0, 0, {'label': label, 'sequence': index,
                    **dict(zip(('pos_x', 'pos_y'), _map_position(lon, lat)))})
            for index, (label, lon, lat) in enumerate(spots)
        ],
    }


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


def _create_skills(env, skills, first_sequence=0):
    Skill = env['school.skill'].with_context(lang='en_US', mail_create_nolog=True)
    image = None
    for sequence, (subject, stage, code, name, arabic_name, questions) in enumerate(
        skills, start=first_sequence,
    ):
        question_vals = []
        for question_type, *question in questions:
            if question_type == MAP:
                if image is None:
                    with file_open(MAP_IMAGE, 'rb') as file:
                        image = file.read()
                question_vals.append(_map_question_vals(*question, image))
            elif question_type == EX:
                question_vals.append(_explain_question_vals(*question))
            elif question_type == PUZZLE:
                question_vals.append(_puzzle_question_vals(*question))
            elif question_type == DIV:
                question_vals.append(_division_question_vals(*question))
            else:
                question_vals.append(_question_vals(question_type, *question))
        skill = Skill.create({
            'subject_id': env.ref(f'smart_school.{subject}').id,
            'stage_id': env.ref(f'smart_school.{stage}').id,
            'code': code,
            'name': name,
            'sequence': sequence,
            'question_ids': [(0, 0, vals) for vals in question_vals],
        })
        skill.update_field_translations('name', {'ar_001': arabic_name})


def create_social_studies_content(env):
    """ Create the social studies activities, added in 1.1.0, unless they exist. """
    if env['school.skill'].with_context(active_test=False).search_count([('code', '=', 'S.1')]):
        return
    _create_skills(env, SOCIAL_SKILLS, first_sequence=len(SKILLS))


def create_explain_content(env):
    """ Create the explained questions, added in 1.3.0, unless they exist. """
    if env['school.skill'].with_context(active_test=False).search_count([('code', '=', 'S.3')]):
        return
    _create_skills(env, EXPLAIN_SKILLS, first_sequence=len(SKILLS) + len(SOCIAL_SKILLS))


def create_puzzle_content(env):
    """ Create the country puzzles and the relief lesson, added in 1.4.0, unless they exist. """
    if env['school.skill'].with_context(active_test=False).search_count([('code', '=', 'S.4')]):
        return
    _create_skills(env, PUZZLE_SKILLS, first_sequence=len(SKILLS) + len(SOCIAL_SKILLS)
                   + len(EXPLAIN_SKILLS))


def create_division_science_content(env):
    """ Create the long division and the science skills, added in 1.7.0, unless they exist. """
    if env['school.skill'].with_context(active_test=False).search_count([('code', '=', 'M.5')]):
        return
    _create_skills(env, DIVISION_SCIENCE_SKILLS, first_sequence=len(SKILLS) + len(SOCIAL_SKILLS)
                   + len(EXPLAIN_SKILLS) + len(PUZZLE_SKILLS))


# Experiments: (difficulty, introduction, vessels as (kind, content, label),
# actions as (action, indexes of the target vessels or None for all), prediction question,
# prediction choices (the right one first), conclusion question, conclusion choices (the
# right one first), explanation).
LAB_EXPERIMENTS = [
    (1, "نضع شمعة مشتعلة في ثلاثة أوعية، في كل وعاء غاز مختلف جمعناه فوق الماء.",
     [('jar', 'oxygen', "أكسجين"), ('jar', 'nitrogen', "نيتروجين"),
      ('jar', 'carbon_dioxide', "ثاني أكسيد الكربون")],
     [('collect_gas', None), ('candle', None)],
     "في أي وعاء تظن أن الشمعة ستشتعل بشدة أكبر؟",
     ["وعاء الأكسجين", "وعاء النيتروجين", "وعاء ثاني أكسيد الكربون"],
     "ماذا تستنتج من التجربة؟",
     ["غاز الأكسجين يساعد على الاشتعال، والنيتروجين وثاني أكسيد الكربون لا يساعدان عليه.",
      "غاز النيتروجين يساعد على الاشتعال أكثر من الأكسجين.",
      "الغازات الثلاثة تساعد على الاشتعال بالدرجة نفسها."],
     "اشتعلت الشمعة بشدة أكبر في الأكسجين حتى نفد الأكسجين فانطفأت، وانطفأت فوراً في النيتروجين وثاني أكسيد الكربون."),
    (2, "وعاءان فيهما هواء الغرفة: نُشعل شمعة داخل الوعاء الأول ونغلقه حتى تنطفئ، "
        "ثم نضع ماء الجير الرائق في الوعاءين ونرجّهما.",
     [('jar', 'room_air', "الوعاء ١"), ('jar', 'room_air', "الوعاء ٢")],
     [('candle', [0]), ('limewater', None)],
     "في أي وعاء تظن أن ماء الجير سيتعكّر؟",
     ["الوعاء ١ الذي احترقت فيه الشمعة", "الوعاء ٢", "الوعاءان معاً"],
     "ماذا تستنتج من التجربة؟",
     ["الاحتراق يُنتج غاز ثاني أكسيد الكربون الذي يعكّر ماء الجير.",
      "الاحتراق يُنتج غاز الأكسجين الذي يعكّر ماء الجير.",
      "ماء الجير يتعكّر دائماً عند رجّه."],
     "تعكّر ماء الجير في الوعاء الذي احترقت فيه الشمعة فقط، لأن الاحتراق أنتج ثاني أكسيد الكربون."),
    (3, "كيسان بلاستيكيان: الأول فيه هواء الغرفة، والثاني فارغ ننفخ فيه هواء الزفير. "
        "ثم نضع قليلاً من ماء الجير في كل كيس ونرجّه.",
     [('bag', 'room_air', "هواء الغرفة"), ('bag', 'empty', "كيس الزفير")],
     [('blow', [1]), ('limewater', None)],
     "في أي كيس تظن أن ماء الجير سيتعكّر أكثر؟",
     ["كيس هواء الزفير", "كيس هواء الغرفة", "سيتعكّر بالدرجة نفسها في الكيسين"],
     "ماذا تستنتج من التجربة؟",
     ["هواء الزفير يحتوي على ثاني أكسيد الكربون أكثر من هواء الغرفة.",
      "هواء الغرفة يحتوي على ثاني أكسيد الكربون أكثر من هواء الزفير.",
      "هواء الزفير لا يحتوي على ثاني أكسيد الكربون."],
     "تعكّر ماء الجير في كيس الزفير أكثر بكثير، لأن هواء الزفير غنيّ بثاني أكسيد الكربون."),
]

LAB_SKILLS = [
    ('subject_science', 'stage_grade_7', "SC.4", "Air and burning", "الهواء والاحتراق", [
        (TF, 2, "غاز النيتروجين يساعد على الاشتعال.", False,
         "النيتروجين لا يساعد على الاشتعال: الشمعة تنطفئ فيه."),
        (TF, 1, "غاز ثاني أكسيد الكربون يعكّر ماء الجير الرائق.", True,
         "نعم، لذلك نستخدم ماء الجير للكشف عن ثاني أكسيد الكربون."),
        (EX, 2, "علّل: يتعكّر ماء الجير عندما ننفخ فيه.",
         "لأن هواء الزفير يحتوي على غاز ثاني أكسيد الكربون، وهو يعكّر ماء الجير.",
         [("هواء الزفير فيه ثاني أكسيد الكربون", "ثاني اكسيد الكربون|ثاني أكسيد|كربون|co2")]),
    ]),
]


def _create_lab_question(skill, sequence, difficulty, prompt, vessels, actions, prediction,
                         prediction_choices, conclusion, conclusion_choices, explanation):
    def choices(texts, step):
        return [(0, 0, {'text': text, 'is_correct': index == 0, 'sequence': index,
                        'lab_step': step}) for index, text in enumerate(texts)]

    question = skill.env['school.question'].create({
        'skill_id': skill.id,
        'question_type': LAB,
        'sequence': sequence,
        'difficulty': str(difficulty),
        'prompt': prompt,
        'explanation': explanation,
        'lab_vessel_ids': [(0, 0, {'kind': kind, 'content': content, 'label': label,
                                   'sequence': index})
                           for index, (kind, content, label) in enumerate(vessels)],
        'lab_action_ids': [(0, 0, {'action': action, 'sequence': index})
                           for index, (action, _targets) in enumerate(actions)],
        'lab_prediction': prediction,
        'lab_conclusion': conclusion,
        'lab_prediction_choice_ids': choices(prediction_choices, 'prediction'),
        'lab_conclusion_choice_ids': choices(conclusion_choices, 'conclusion'),
    })
    # the targets are vessels of the question: they exist only once it is created
    for action, (_name, targets) in zip(question.lab_action_ids, actions):
        if targets:
            action.vessel_ids = question.lab_vessel_ids.browse(
                [question.lab_vessel_ids[i].id for i in targets])
    return question


def create_lab_content(env):
    """ Create the Grade 7 science skill with experiments, added in 1.10.0, unless it exists. """
    if env['school.skill'].with_context(active_test=False).search_count([('code', '=', 'SC.4')]):
        return
    _create_skills(env, LAB_SKILLS, first_sequence=len(SKILLS) + len(SOCIAL_SKILLS)
                   + len(EXPLAIN_SKILLS) + len(PUZZLE_SKILLS) + len(DIVISION_SCIENCE_SKILLS))
    skill = env['school.skill'].search([('code', '=', 'SC.4')])
    for sequence, experiment in enumerate(LAB_EXPERIMENTS):
        _create_lab_question(skill, sequence, *experiment)


def create_sample_content(env):
    _create_skills(env, SKILLS)
    create_social_studies_content(env)
    create_explain_content(env)
    create_puzzle_content(env)
    create_division_science_content(env)
    create_lab_content(env)
