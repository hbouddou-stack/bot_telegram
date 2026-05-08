from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from data.mock_data import SUBJECTS, COURSES_BY_SUBJECT
from utils import course_question_count

SUBJECT_EMOJI = {
    "fiqh":    "📗",
    "sira":    "🌙",
    "nahw":    "✍️",
    "tajweed": "🎵",
    "aqeeda":  "☀️",
}

SUBJECT_SHORT = {
    "fiqh":    "الفقه",
    "sira":    "السيرة",
    "nahw":    "النحو",
    "tajweed": "التجويد",
    "aqeeda":  "العقيدة",
}


def _subject_btn(key: str, prefix: str) -> InlineKeyboardButton:
    emoji = SUBJECT_EMOJI.get(key, "📚")
    name  = SUBJECT_SHORT.get(key, SUBJECTS[key])
    return InlineKeyboardButton(text=f"{emoji} {name}", callback_data=f"{prefix}_{key}")


def _number_grid(numbers: list, cb_prefix: str, cols: int = 5) -> list:
    rows = []
    row  = []
    for n in numbers:
        row.append(InlineKeyboardButton(text=str(n), callback_data=f"{cb_prefix}_{n}"))
        if len(row) == cols:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    return rows


# ── القائمة الرئيسية ──────────────────────────────────────────────────────────

def main_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📝 أبدأ امتحاناً رسمياً",       callback_data="menu_exam_direct")],
        [InlineKeyboardButton(text="🚀 أبدأ اختباراً عادياً",        callback_data="menu_exams")],
        [
            InlineKeyboardButton(text="📊 أرى إحصائياتي",            callback_data="menu_stats"),
            InlineKeyboardButton(text="📜 أطّلع على سجلي",           callback_data="menu_history"),
        ],
        [
            InlineKeyboardButton(text="❌ أراجع أخطائي",             callback_data="menu_errors"),
            InlineKeyboardButton(text="⭐ أتصفح مفضلتي",             callback_data="menu_favorites"),
        ],
        [InlineKeyboardButton(text="📬 ركن الطالب",                  callback_data="menu_corner")],
        [InlineKeyboardButton(text="📖 كيف أستخدم البوت؟",           callback_data="menu_tutorial")],
    ])


def gender_kb():
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="👦 أخ",   callback_data="gender_male"),
        InlineKeyboardButton(text="👧 أخت",  callback_data="gender_female"),
    ]])


# ── اختيار المادة ─────────────────────────────────────────────────────────────

def subjects_kb(prefix: str = "exam_subj"):
    keys = list(SUBJECTS.keys())
    rows = []
    for i in range(0, len(keys) - 1, 2):
        rows.append([_subject_btn(keys[i], prefix), _subject_btn(keys[i + 1], prefix)])
    if len(keys) % 2 == 1:
        rows.append([_subject_btn(keys[-1], prefix)])
    rows.append([InlineKeyboardButton(text="🔙 أعود للخلف", callback_data="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ── بعد اختيار المادة — 3 خيارات ─────────────────────────────────────────────

def exam_nav_mode_kb(subject: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📚 أختار حسب الموضوع",           callback_data=f"enav_topic_{subject}")],
        [InlineKeyboardButton(text="🔢 أختار حسب رقم الدرس",         callback_data=f"enav_number_{subject}")],
        [InlineKeyboardButton(text="📘 المادة كاملاً",               callback_data=f"enav_s2_{subject}")],
        [InlineKeyboardButton(text="🔙 أعود للمواد",                  callback_data="menu_exams")],
    ])


# ── حسب رقم الدرس — درس واحد أو نطاق ────────────────────────────────────────

def exam_number_mode_kb(subject: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📖 درس واحد محدد",               callback_data=f"enum_specific_{subject}")],
        [InlineKeyboardButton(text="📚 نطاق من الدروس",              callback_data=f"enum_range_{subject}")],
        [InlineKeyboardButton(text="🔙 أعود للخلف",                   callback_data=f"exam_subj_{subject}")],
    ])


# ── حسب الموضوع — واحد أو متعدد ──────────────────────────────────────────────

def exam_topic_mode_kb(subject: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📖 موضوع واحد",                  callback_data=f"etopic_single_{subject}")],
        [InlineKeyboardButton(text="📚 مواضيع متعددة",               callback_data=f"etopic_multi_{subject}")],
        [InlineKeyboardButton(text="🔙 أعود للخلف",                   callback_data=f"exam_subj_{subject}")],
    ])


def topic_multi_select_kb(subject: str, selected: set, courses: list):
    """Sélection multiple de thèmes avec cases à cocher."""
    rows = []
    for c in courses:
        cn   = c["course_number"]
        mark = "✅" if cn in selected else "⬜"
        count = course_question_count(cn)
        label = f"{mark} {c['name']}  ({count}✦)"
        rows.append([InlineKeyboardButton(text=label, callback_data=f"etoggle_{subject}_{cn}")])
    if selected:
        rows.append([InlineKeyboardButton(
            text=f"✔️ تأكيد الاختيار ({len(selected)} موضوع)",
            callback_data=f"econfirm_multi_{subject}"
        )])
    rows.append([InlineKeyboardButton(text="🔙 أعود للخلف", callback_data=f"enav_topic_{subject}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ── شبكة أرقام الدروس ────────────────────────────────────────────────────────

def course_number_grid_kb(subject: str):
    numbers = list(range(1, 16))
    rows = _number_grid(numbers, "egridcn", cols=5)
    rows.append([InlineKeyboardButton(text="🔙 أعود للخلف", callback_data=f"enav_number_{subject}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ── اختيار النطاق (موضوع واحد via topic) ─────────────────────────────────────

def exam_scope_kb(subject: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📖 أختار درساً محدداً",           callback_data=f"escope_single_{subject}")],
        [InlineKeyboardButton(text="📚 أختار نطاق دروس",             callback_data=f"escope_range_{subject}")],
        [InlineKeyboardButton(text="🎓 أختبر في جميع دروس المادة",   callback_data=f"escope_all_{subject}")],
        [InlineKeyboardButton(text="🔙 أعود للمواد",                  callback_data="menu_exams")],
    ])


# ── قائمة الدروس ─────────────────────────────────────────────────────────────

def courses_kb(subject: str, prefix: str = "ecourse", back_cb: str = None):
    courses = COURSES_BY_SUBJECT.get(subject, [])
    rows = []
    for c in courses:
        count = course_question_count(c["course_number"])
        label = f"درس {c['course_number']} — {c['name']}  ({count}✦)"
        rows.append([InlineKeyboardButton(text=label, callback_data=f"{prefix}_{c['course_number']}")])
    back = back_cb or f"exam_subj_{subject}"
    rows.append([InlineKeyboardButton(text="🔙 أعود للخلف", callback_data=back)])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ── نطاق الدروس ──────────────────────────────────────────────────────────────

def courses_range_from_kb(subject: str, back_cb: str = None):
    courses = COURSES_BY_SUBJECT.get(subject, [])
    numbers = [c["course_number"] for c in courses]
    rows = _number_grid(numbers, f"erange_from_{subject}")
    back = back_cb or f"exam_subj_{subject}"
    rows.append([InlineKeyboardButton(text="🔙 أعود للخلف", callback_data=back)])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def courses_range_to_kb(subject: str, from_cn: int):
    courses = COURSES_BY_SUBJECT.get(subject, [])
    numbers = [c["course_number"] for c in courses if c["course_number"] >= from_cn]
    rows = _number_grid(numbers, f"erange_to_{subject}_{from_cn}")
    rows.append([InlineKeyboardButton(text="🔙 أعود للخلف", callback_data=f"escope_range_{subject}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ── عدد الأسئلة ──────────────────────────────────────────────────────────────

def question_count_kb(context: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="5  أسئلة",      callback_data=f"ecount_5_{context}"),
            InlineKeyboardButton(text="10 أسئلة",      callback_data=f"ecount_10_{context}"),
            InlineKeyboardButton(text="20 سؤالاً",     callback_data=f"ecount_20_{context}"),
        ],
        [InlineKeyboardButton(text="📋 أحل جميع الأسئلة المتاحة", callback_data=f"ecount_all_{context}")],
        [InlineKeyboardButton(text="🔙 أعود للخلف",               callback_data="menu_exams")],
    ])


def quick_exam_count_kb(context: str):
    """Sélection du nombre pour l'accès direct au mode examen officiel."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="5  أسئلة",      callback_data=f"qdirect_5_{context}"),
            InlineKeyboardButton(text="10 أسئلة",      callback_data=f"qdirect_10_{context}"),
            InlineKeyboardButton(text="20 سؤالاً",     callback_data=f"qdirect_20_{context}"),
        ],
        [InlineKeyboardButton(text="📋 جميع الأسئلة",  callback_data=f"qdirect_all_{context}")],
        [InlineKeyboardButton(text="🔙 أعود للمواد",    callback_data="menu_exam_direct")],
    ])


# ── نوع الاختبار ──────────────────────────────────────────────────────────────

def exam_type_kb(context: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📘 أبدأ الاختبار العادي",          callback_data=f"etype_normal_{context}")],
        [InlineKeyboardButton(text="⏱️ أتحدى نفسي بالتوقيت",          callback_data=f"etype_chrono_{context}")],
        [InlineKeyboardButton(text="🎲 أختبر بترتيب عشوائي",          callback_data=f"etype_random_{context}")],
        [InlineKeyboardButton(text="❌ أراجع أخطائي فقط",             callback_data=f"etype_errors_{context}")],
        [InlineKeyboardButton(text="📝 أدخل وضع الامتحان الرسمي",     callback_data=f"etype_exam_{context}")],
        [InlineKeyboardButton(text="🔙 أعود للخلف",                    callback_data="menu_exams")],
    ])


# ── أثناء الاختبار ────────────────────────────────────────────────────────────

def answer_kb(q_id: int, choices: dict):
    rows = []
    for letter, text in choices.items():
        rows.append([InlineKeyboardButton(
            text=f"{letter}. {text}",
            callback_data=f"answer_{q_id}_{letter}"
        )])
    rows.append([InlineKeyboardButton(text="⭐ أحفظ هذا السؤال في مفضلتي", callback_data=f"fav_add_{q_id}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def next_question_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="▶️ أنتقل للسؤال التالي",  callback_data="next_q")],
        [InlineKeyboardButton(text="🚪 أنهي الاختبار الآن",   callback_data="end_exam")],
    ])


def end_exam_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 أرى نتائجي وإحصائياتي",    callback_data="menu_stats")],
        [InlineKeyboardButton(text="🔄 أبدأ اختباراً جديداً",     callback_data="menu_exams")],
        [InlineKeyboardButton(text="🏠 أعود للقائمة الرئيسية",    callback_data="back_main")],
    ])


def end_exam_with_review_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔍 أراجع إجاباتي سؤالاً بسؤال", callback_data="review_start")],
        [InlineKeyboardButton(text="📊 أرى إحصائياتي",               callback_data="menu_stats")],
        [InlineKeyboardButton(text="🔄 أبدأ اختباراً جديداً",        callback_data="menu_exams")],
        [InlineKeyboardButton(text="🏠 أعود للقائمة الرئيسية",       callback_data="back_main")],
    ])


def exam_review_nav_kb(current: int, total: int):
    nav = []
    if current > 0:
        nav.append(InlineKeyboardButton(text="◀️ السابق", callback_data="rev_prev"))
    if current < total - 1:
        nav.append(InlineKeyboardButton(text="التالي ▶️", callback_data="rev_next"))
    rows = []
    if nav:
        rows.append(nav)
    rows.append([
        InlineKeyboardButton(text="🏁 أعود للنتيجة",      callback_data="review_result"),
        InlineKeyboardButton(text="🏠 القائمة الرئيسية",  callback_data="back_main"),
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ── الدرس التوجيهي ────────────────────────────────────────────────────────────

def tutorial_nav_kb(page: int, total: int = 3):
    nav = []
    if page > 1:
        nav.append(InlineKeyboardButton(text="◀️ السابق",  callback_data=f"tutorial_p{page - 1}"))
    if page < total:
        nav.append(InlineKeyboardButton(text="التالي ▶️",  callback_data=f"tutorial_p{page + 1}"))
    rows = []
    if nav:
        rows.append(nav)
    rows.append([InlineKeyboardButton(text="🏠 القائمة الرئيسية", callback_data="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ── الإحصائيات ────────────────────────────────────────────────────────────────

def stats_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📈 أرى إحصائياتي العامة",      callback_data="stats_general")],
        [InlineKeyboardButton(text="📚 أعرف مستوى تمكني بكل مادة", callback_data="stats_mastery")],
        [InlineKeyboardButton(text="⚠️ أحلّل نقاط ضعفي",          callback_data="stats_analysis")],
        [InlineKeyboardButton(text="❌ أرى الأسئلة الأصعب عليّ",   callback_data="stats_hard")],
        [InlineKeyboardButton(text="📊 أقارن أداءي بكل مادة",      callback_data="stats_by_subject")],
        [InlineKeyboardButton(text="🔙 أعود للقائمة الرئيسية",     callback_data="back_main")],
    ])


def back_main_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🏠 أعود للقائمة الرئيسية", callback_data="back_main")]
    ])


def back_stats_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 أعود للإحصائيات",       callback_data="menu_stats")],
        [InlineKeyboardButton(text="🏠 أعود للقائمة الرئيسية", callback_data="back_main")],
    ])


# ── ركن الطالب ───────────────────────────────────────────────────────────────

def student_corner_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❓ لدي سؤال — الأسئلة الشائعة",  callback_data="corner_faq")],
        [InlineKeyboardButton(text="➕ أقترح سؤالاً",                callback_data="menu_propose")],
        [InlineKeyboardButton(text="🚨 أُبلّغ عن مشكلة",             callback_data="corner_problem")],
        [InlineKeyboardButton(text="💡 أقترح تحسيناً",               callback_data="corner_improvement")],
        [InlineKeyboardButton(text="⭐ أترك تقييماً",                callback_data="corner_review")],
        [InlineKeyboardButton(text="🔙 أعود للقائمة الرئيسية",       callback_data="back_main")],
    ])


def corner_cancel_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❌ أتراجع", callback_data="menu_corner")],
    ])


# ── الأسئلة الشائعة (FAQ) ─────────────────────────────────────────────────────

def faq_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🤖 كيف يعمل البوت؟",          callback_data="faq_bot")],
        [InlineKeyboardButton(text="📝 كيف أبدأ اختباراً؟",       callback_data="faq_exam")],
        [InlineKeyboardButton(text="📚 المواد والدروس المتاحة",    callback_data="faq_subjects")],
        [InlineKeyboardButton(text="🏆 الامتحان الرسمي",           callback_data="faq_official")],
        [InlineKeyboardButton(text="📊 الإحصائيات والمفضلة",      callback_data="faq_stats")],
        [InlineKeyboardButton(text="🔧 مشاكل تقنية",              callback_data="faq_tech")],
        [InlineKeyboardButton(text="🔙 أعود لركن الطالب",          callback_data="menu_corner")],
    ])


def faq_back_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 أعود للأسئلة الشائعة",     callback_data="corner_faq")],
        [InlineKeyboardButton(text="🏠 القائمة الرئيسية",         callback_data="back_main")],
    ])


# ── لوحة الإدارة ─────────────────────────────────────────────────────────────

def admin_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📈 أرى الإحصائيات العامة",       callback_data="admin_stats")],
        [InlineKeyboardButton(text="📚 أتعرف على المواد الصعبة",     callback_data="admin_hard_subjects")],
        [InlineKeyboardButton(text="❌ أرى أكثر الأسئلة خطأً",       callback_data="admin_top_errors")],
        [InlineKeyboardButton(text="👤 أتابع الطلاب",                callback_data="admin_students")],
        [InlineKeyboardButton(text="👥 أرى الإحصاء حسب الجنس",      callback_data="admin_gender_stats")],
        [InlineKeyboardButton(text="📝 أراجع الأسئلة المقترحة",      callback_data="admin_proposals")],
        [InlineKeyboardButton(text="📬 أرى ملاحظات الطلاب",         callback_data="admin_feedback")],
        [InlineKeyboardButton(text="📢 أبث رسالة لجميع الطلاب",     callback_data="admin_broadcast")],
        [InlineKeyboardButton(text="🔙 أعود للقائمة الرئيسية",       callback_data="back_main")],
    ])


def broadcast_confirm_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ أؤكد الإرسال",   callback_data="broadcast_confirm"),
            InlineKeyboardButton(text="❌ أتراجع",         callback_data="admin_panel"),
        ],
    ])


def proposal_action_kb(proposal_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ أقبل هذا السؤال",  callback_data=f"prop_accept_{proposal_id}"),
            InlineKeyboardButton(text="❌ أرفض هذا السؤال",  callback_data=f"prop_reject_{proposal_id}"),
        ],
        [InlineKeyboardButton(text="⏭️ أنتقل للتالي",        callback_data="admin_proposals")],
        [InlineKeyboardButton(text="🔙 أعود للوحة الإدارة",  callback_data="admin_panel")],
    ])


# ── المفضلة ───────────────────────────────────────────────────────────────────

def favorites_list_kb(question_ids: list):
    rows = []
    for qid in question_ids:
        rows.append([
            InlineKeyboardButton(text=f"❓ سؤال #{qid}",  callback_data=f"fav_view_{qid}"),
            InlineKeyboardButton(text="🗑️ أحذفه",         callback_data=f"fav_del_{qid}"),
        ])
    rows.append([InlineKeyboardButton(text="🏠 أعود للقائمة الرئيسية", callback_data="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ── اقتراح سؤال ──────────────────────────────────────────────────────────────

def propose_subject_kb():
    keys = list(SUBJECTS.keys())
    rows = []
    for i in range(0, len(keys) - 1, 2):
        rows.append([_subject_btn(keys[i], "propose_subj"), _subject_btn(keys[i + 1], "propose_subj")])
    if len(keys) % 2 == 1:
        rows.append([_subject_btn(keys[-1], "propose_subj")])
    rows.append([InlineKeyboardButton(text="🔙 أعود للخلف", callback_data="menu_corner")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def propose_correct_kb():
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="A", callback_data="propose_correct_A"),
        InlineKeyboardButton(text="B", callback_data="propose_correct_B"),
        InlineKeyboardButton(text="C", callback_data="propose_correct_C"),
        InlineKeyboardButton(text="D", callback_data="propose_correct_D"),
    ]])
