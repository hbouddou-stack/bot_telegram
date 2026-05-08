from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from data.mock_data import SUBJECTS, TOPICS, LESSONS


def main_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📚 الاختبارات", callback_data="menu_exams")],
        [InlineKeyboardButton(text="📊 إحصائياتي", callback_data="menu_stats")],
        [InlineKeyboardButton(text="❌ أخطائي", callback_data="menu_errors"),
         InlineKeyboardButton(text="⭐ المفضلة", callback_data="menu_favorites")],
        [InlineKeyboardButton(text="📜 السجل", callback_data="menu_history")],
        [InlineKeyboardButton(text="➕ اقتراح سؤال", callback_data="menu_propose")],
    ])


def gender_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="👦 أخ", callback_data="gender_male"),
            InlineKeyboardButton(text="👧 أخت", callback_data="gender_female"),
        ]
    ])


def subjects_kb(prefix: str = "exam_subj"):
    buttons = []
    for key, name in SUBJECTS.items():
        buttons.append([InlineKeyboardButton(text=name, callback_data=f"{prefix}_{key}")])
    buttons.append([InlineKeyboardButton(text="🔙 رجوع", callback_data="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def exam_mode_kb(subject: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📖 حسب الدروس", callback_data=f"emode_lessons_{subject}")],
        [InlineKeyboardButton(text="🧩 حسب الموضوع", callback_data=f"emode_topic_{subject}")],
        [InlineKeyboardButton(text="🔙 رجوع", callback_data="menu_exams")],
    ])


def topics_kb(subject: str, prefix: str = "etopic"):
    topics = TOPICS.get(subject, [])
    buttons = []
    for t in topics:
        buttons.append([InlineKeyboardButton(text=t["name"], callback_data=f"{prefix}_{t['id']}")])
    buttons.append([InlineKeyboardButton(text="🔙 رجوع", callback_data=f"exam_subj_{subject}")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def lessons_kb(topic_id: str, subject: str, prefix: str = "elesson"):
    lessons = LESSONS.get(topic_id, [])
    buttons = []
    for l in lessons:
        buttons.append([InlineKeyboardButton(text=l["name"], callback_data=f"{prefix}_{l['id']}")])
    buttons.append([InlineKeyboardButton(text="📚 جميع الدروس", callback_data=f"elesson_all_{topic_id}")])
    buttons.append([InlineKeyboardButton(text="🔙 رجوع", callback_data=f"emode_lessons_{subject}")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def question_count_kb(context: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="5 أسئلة", callback_data=f"ecount_5_{context}"),
            InlineKeyboardButton(text="10 أسئلة", callback_data=f"ecount_10_{context}"),
        ],
        [
            InlineKeyboardButton(text="20 سؤالاً", callback_data=f"ecount_20_{context}"),
            InlineKeyboardButton(text="جميع الأسئلة", callback_data=f"ecount_all_{context}"),
        ],
        [InlineKeyboardButton(text="🔙 رجوع", callback_data="menu_exams")],
    ])


def exam_type_kb(context: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📘 عادي", callback_data=f"etype_normal_{context}")],
        [InlineKeyboardButton(text="⏱️ كرونو", callback_data=f"etype_chrono_{context}")],
        [InlineKeyboardButton(text="🎲 عشوائي", callback_data=f"etype_random_{context}")],
        [InlineKeyboardButton(text="❌ مراجعة الأخطاء", callback_data=f"etype_errors_{context}")],
        [InlineKeyboardButton(text="🔙 رجوع", callback_data="menu_exams")],
    ])


def answer_kb(q_id: int, choices: dict, show_fav: bool = False):
    rows = []
    for letter, text in choices.items():
        rows.append([InlineKeyboardButton(
            text=f"{letter}. {text}",
            callback_data=f"answer_{q_id}_{letter}"
        )])
    bottom = [InlineKeyboardButton(text="⭐ إضافة للمفضلة", callback_data=f"fav_add_{q_id}")]
    rows.append(bottom)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def next_question_kb(exam_session_key: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="▶️ السؤال التالي", callback_data=f"next_q_{exam_session_key}")],
        [InlineKeyboardButton(text="🚪 إنهاء الاختبار", callback_data="end_exam")],
    ])


def end_exam_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 إحصائياتي", callback_data="menu_stats")],
        [InlineKeyboardButton(text="🔄 اختبار جديد", callback_data="menu_exams")],
        [InlineKeyboardButton(text="🏠 القائمة الرئيسية", callback_data="back_main")],
    ])


def stats_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📈 إحصائيات عامة", callback_data="stats_general")],
        [InlineKeyboardButton(text="📚 التمكن بالمادة", callback_data="stats_mastery")],
        [InlineKeyboardButton(text="⚠️ تحليل تربوي", callback_data="stats_analysis")],
        [InlineKeyboardButton(text="❌ الأسئلة الصعبة", callback_data="stats_hard")],
        [InlineKeyboardButton(text="📊 حسب المادة", callback_data="stats_by_subject")],
        [InlineKeyboardButton(text="🔙 رجوع", callback_data="back_main")],
    ])


def back_main_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🏠 القائمة الرئيسية", callback_data="back_main")]
    ])


def back_stats_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 رجوع للإحصائيات", callback_data="menu_stats")],
        [InlineKeyboardButton(text="🏠 القائمة الرئيسية", callback_data="back_main")],
    ])


def admin_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📈 إحصائيات عامة", callback_data="admin_stats")],
        [InlineKeyboardButton(text="📚 المواد الصعبة", callback_data="admin_hard_subjects")],
        [InlineKeyboardButton(text="❌ أكثر الأسئلة خطأً", callback_data="admin_top_errors")],
        [InlineKeyboardButton(text="👤 متابعة الطلاب", callback_data="admin_students")],
        [InlineKeyboardButton(text="👥 إحصاء حسب الجنس", callback_data="admin_gender_stats")],
        [InlineKeyboardButton(text="📝 الأسئلة المقترحة", callback_data="admin_proposals")],
        [InlineKeyboardButton(text="🔙 رجوع", callback_data="back_main")],
    ])


def proposal_action_kb(proposal_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ قبول", callback_data=f"prop_accept_{proposal_id}"),
            InlineKeyboardButton(text="❌ رفض", callback_data=f"prop_reject_{proposal_id}"),
        ],
        [InlineKeyboardButton(text="⏭️ التالي", callback_data="admin_proposals")],
        [InlineKeyboardButton(text="🔙 لوحة الإدارة", callback_data="admin_panel")],
    ])


def favorites_list_kb(question_ids: list):
    buttons = []
    for qid in question_ids:
        buttons.append([
            InlineKeyboardButton(text=f"❓ سؤال #{qid}", callback_data=f"fav_view_{qid}"),
            InlineKeyboardButton(text="🗑️", callback_data=f"fav_del_{qid}"),
        ])
    buttons.append([InlineKeyboardButton(text="🏠 القائمة الرئيسية", callback_data="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def propose_subject_kb():
    buttons = []
    for key, name in SUBJECTS.items():
        buttons.append([InlineKeyboardButton(text=name, callback_data=f"propose_subj_{key}")])
    buttons.append([InlineKeyboardButton(text="🔙 رجوع", callback_data="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def propose_correct_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="A", callback_data="propose_correct_A"),
            InlineKeyboardButton(text="B", callback_data="propose_correct_B"),
            InlineKeyboardButton(text="C", callback_data="propose_correct_C"),
            InlineKeyboardButton(text="D", callback_data="propose_correct_D"),
        ]
    ])
