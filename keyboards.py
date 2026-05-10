from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from data.data_manager import SUBJECTS, COURSES_BY_SUBJECT, COURSES
from utils import course_question_count
import session_state
import student_buttons_state

# ── Shared subject labels ─────────────────────────────────────────────────────

SUBJECT_NUM = {
    "fiqh":    "1",
    "sira":    "2",
    "nahw":    "3",
    "tajweed": "4",
    "aqeeda":  "5",
}
SUBJECT_SHORT = {
    "fiqh":    "الفقه",
    "sira":    "السيرة",
    "nahw":    "النحو",
    "tajweed": "التجويد",
    "aqeeda":  "العقيدة",
}


def _subject_btn(key: str, prefix: str) -> InlineKeyboardButton:
    num  = SUBJECT_NUM.get(key, "•")
    name = SUBJECT_SHORT.get(key, SUBJECTS[key])
    return InlineKeyboardButton(text=f"{num}. {name}", callback_data=f"{prefix}_{key}")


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

def main_menu_kb(is_admin: bool = False):
    """Main menu with visibility filtering for hidden buttons."""
    hidden = student_buttons_state.get_hidden()
    buttons_config = student_buttons_state.AVAILABLE_BUTTONS
    
    # Build rows structure
    rows = [[], [], [], [], [], [], []]
    
    # Add buttons to their respective rows, skipping hidden ones
    if "menu_exam_direct" not in hidden:
        rows[0].append(InlineKeyboardButton(text=buttons_config["menu_exam_direct"]["text"], callback_data="menu_exam_direct"))
    if "menu_exams" not in hidden:
        rows[0].append(InlineKeyboardButton(text=buttons_config["menu_exams"]["text"], callback_data="menu_exams"))
    
    if "menu_stats" not in hidden:
        rows[1].append(InlineKeyboardButton(text=buttons_config["menu_stats"]["text"], callback_data="menu_stats"))
    if "menu_history" not in hidden:
        rows[1].append(InlineKeyboardButton(text=buttons_config["menu_history"]["text"], callback_data="menu_history"))
    
    if "menu_errors" not in hidden:
        rows[2].append(InlineKeyboardButton(text=buttons_config["menu_errors"]["text"], callback_data="menu_errors"))
    if "menu_favorites" not in hidden:
        rows[2].append(InlineKeyboardButton(text=buttons_config["menu_favorites"]["text"], callback_data="menu_favorites"))
    if "menu_community_challenge" not in hidden:
        rows[2].append(InlineKeyboardButton(text=buttons_config["menu_community_challenge"]["text"], callback_data="exam_community_start"))
    
    if "menu_leaderboard" not in hidden:
        rows[3].append(InlineKeyboardButton(text=buttons_config["menu_leaderboard"]["text"], callback_data="menu_leaderboard"))
    if "menu_corner" not in hidden:
        rows[3].append(InlineKeyboardButton(text=buttons_config["menu_corner"]["text"], callback_data="menu_corner"))
    
    if "corner_faq" not in hidden:
        rows[4].append(InlineKeyboardButton(text=buttons_config["corner_faq"]["text"], callback_data="corner_faq"))
    if "contrib_menu" not in hidden:
        rows[4].append(InlineKeyboardButton(text=buttons_config["contrib_menu"]["text"], callback_data="contrib_menu"))
    
    if "menu_tutorial" not in hidden:
        rows[5].append(InlineKeyboardButton(text=buttons_config["menu_tutorial"]["text"], callback_data="menu_tutorial"))
        
    if is_admin:
        rows[6].append(InlineKeyboardButton(text="👑 الدخول لوضع الإدارة", callback_data="admin_panel"))
    
    # Filter out empty rows
    filtered_rows = [row for row in rows if row]
    
    return InlineKeyboardMarkup(inline_keyboard=filtered_rows)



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
    rows.append([InlineKeyboardButton(text="رجوع ▶️", callback_data="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ── بعد اختيار المادة — 3 خيارات ─────────────────────────────────────────────

def exam_nav_mode_kb(subject: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📚 أختار حسب الموضوع",       callback_data=f"enav_topic_{subject}")],
        [InlineKeyboardButton(text="🔢 أختار حسب رقم الدرس",     callback_data=f"enav_number_{subject}")],
        [InlineKeyboardButton(text="📘 الفصل الثاني كاملاً",     callback_data=f"enav_s2_{subject}")],
        [InlineKeyboardButton(text="رجوع ▶️",                    callback_data="menu_exams")],
    ])


# ── حسب رقم الدرس — درس واحد أو نطاق ────────────────────────────────────────

def exam_number_mode_kb(subject: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📖 درس واحد محدد",            callback_data=f"enum_specific_{subject}")],
        [InlineKeyboardButton(text="📚 نطاق من الدروس",           callback_data=f"enum_range_{subject}")],
        [InlineKeyboardButton(text="رجوع ▶️",                    callback_data=f"exam_subj_{subject}")],
    ])


# ── حسب الموضوع — واحد أو متعدد ──────────────────────────────────────────────

def exam_topic_mode_kb(subject: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📖 موضوع واحد",               callback_data=f"etopic_single_{subject}")],
        [InlineKeyboardButton(text="📚 مواضيع متعددة",            callback_data=f"etopic_multi_{subject}")],
        [InlineKeyboardButton(text="رجوع ▶️",                    callback_data=f"exam_subj_{subject}")],
    ])


def topic_multi_select_kb(subject: str, selected: set, courses: list):
    hidden = session_state.get_hidden()
    rows = []
    for c in courses:
        cn = c["course_number"]
        if cn in hidden:
            continue
        mark  = "✅" if cn in selected else "⬜"
        count = course_question_count(cn)
        label = f"{mark} {c['name']}  ({count}✦)"
        rows.append([InlineKeyboardButton(text=label, callback_data=f"etoggle_{subject}_{cn}")])
    if selected:
        rows.append([InlineKeyboardButton(
            text=f"✔️ تأكيد الاختيار ({len(selected)} موضوع)",
            callback_data=f"econfirm_multi_{subject}"
        )])
    rows.append([InlineKeyboardButton(text="رجوع ▶️", callback_data=f"enav_topic_{subject}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ── شبكة أرقام الدروس ────────────────────────────────────────────────────────

def course_number_grid_kb(subject: str):
    hidden  = session_state.get_hidden()
    numbers = [n for n in range(1, 21) if n not in hidden]
    rows = _number_grid(numbers, "egridcn", cols=5)
    rows.append([InlineKeyboardButton(text="رجوع ▶️", callback_data=f"enav_number_{subject}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ── اختيار النطاق ─────────────────────────────────────────────────────────────

def exam_scope_kb(subject: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📖 أختار درساً محدداً",       callback_data=f"escope_single_{subject}")],
        [InlineKeyboardButton(text="📚 أختار نطاق دروس",          callback_data=f"escope_range_{subject}")],
        [InlineKeyboardButton(text="🎓 أختبر في جميع دروس المادة",callback_data=f"escope_all_{subject}")],
        [InlineKeyboardButton(text="رجوع ▶️",                    callback_data="menu_exams")],
    ])


# ── قائمة الدروس ─────────────────────────────────────────────────────────────

def courses_kb(subject: str, prefix: str = "ecourse", back_cb: str = None):
    hidden  = session_state.get_hidden()
    courses = COURSES_BY_SUBJECT.get(subject, [])
    rows = []
    for c in courses:
        cn = c["course_number"]
        if cn in hidden:
            continue
        count = course_question_count(cn)
        label = f"درس {cn} — {c['name']}  ({count}✦)"
        rows.append([InlineKeyboardButton(text=label, callback_data=f"{prefix}_{cn}")])
    back = back_cb or f"exam_subj_{subject}"
    rows.append([InlineKeyboardButton(text="رجوع ▶️", callback_data=back)])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ── نطاق الدروس ──────────────────────────────────────────────────────────────

def courses_range_from_kb(subject: str, back_cb: str = None):
    hidden  = session_state.get_hidden()
    courses = COURSES_BY_SUBJECT.get(subject, [])
    numbers = [c["course_number"] for c in courses if c["course_number"] not in hidden]
    rows = _number_grid(numbers, f"erange_from_{subject}")
    back = back_cb or f"exam_subj_{subject}"
    rows.append([InlineKeyboardButton(text="رجوع ▶️", callback_data=back)])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def courses_range_to_kb(subject: str, from_cn: int):
    courses = COURSES_BY_SUBJECT.get(subject, [])
    rows = []
    row  = []
    for c in courses:
        n = c["course_number"]
        if n >= from_cn:
            label = f"✅ {n}" if n == from_cn else str(n)
            row.append(InlineKeyboardButton(
                text=label,
                callback_data=f"erange_to_{subject}_{from_cn}_{n}"
            ))
            if len(row) == 5:
                rows.append(row)
                row = []
    if row:
        rows.append(row)
    rows.append([InlineKeyboardButton(text="رجوع ▶️", callback_data=f"escope_range_{subject}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ── عدد الأسئلة ──────────────────────────────────────────────────────────────

def question_count_kb(context: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="5  أسئلة",     callback_data=f"ecount_5_{context}"),
            InlineKeyboardButton(text="10 أسئلة",     callback_data=f"ecount_10_{context}"),
            InlineKeyboardButton(text="20 سؤالاً",    callback_data=f"ecount_20_{context}"),
        ],
        [InlineKeyboardButton(text="📋 أحل جميع الأسئلة المتاحة", callback_data=f"ecount_all_{context}")],
        [InlineKeyboardButton(text="رجوع ▶️",                     callback_data="menu_exams")],
    ])


def quick_exam_count_kb(context: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="5  أسئلة",     callback_data=f"qdirect_5_{context}"),
            InlineKeyboardButton(text="10 أسئلة",     callback_data=f"qdirect_10_{context}"),
            InlineKeyboardButton(text="20 سؤالاً",    callback_data=f"qdirect_20_{context}"),
        ],
        [InlineKeyboardButton(text="📋 جميع الأسئلة", callback_data=f"qdirect_all_{context}")],
        [InlineKeyboardButton(text="رجوع ▶️",          callback_data="menu_exam_direct")],
    ])


# ── وقت الكرونو لكل سؤال ─────────────────────────────────────────────────────

def chrono_time_kb(context: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="⚡ 10 ثوانٍ",  callback_data=f"echrono_t_10_{context}"),
            InlineKeyboardButton(text="🕐 20 ثانية",  callback_data=f"echrono_t_20_{context}"),
        ],
        [
            InlineKeyboardButton(text="🕑 30 ثانية",  callback_data=f"echrono_t_30_{context}"),
            InlineKeyboardButton(text="🕔 60 ثانية",  callback_data=f"echrono_t_60_{context}"),
        ],
        [InlineKeyboardButton(text="رجوع ▶️",         callback_data="menu_exams")],
    ])


# ── نوع الاختبار (بدون وضع عشوائي) ──────────────────────────────────────────

def exam_type_kb(context: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📘 تمارين تدريبية",            callback_data=f"etype_normal_{context}")],
        [InlineKeyboardButton(text="⏱️ التحدي بالتوقيت",           callback_data=f"etype_chrono_{context}")],
        [InlineKeyboardButton(text="❌ مراجعة الأخطاء",            callback_data=f"etype_errors_{context}")],
        [InlineKeyboardButton(text="📝 امتحان تجريبي",             callback_data=f"etype_exam_{context}")],
        [InlineKeyboardButton(text="رجوع ▶️",                      callback_data="menu_exams")],
    ])


# ── عرض الأوضاع في شبكة 2x2 ──────────────────────────────────────────────────

def exam_modes_grid_kb(context: str = ""):
    """عرض أوضاع الاختبار في شبكة 2x2 مع شرح سريع."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📘 تمارين\nتدريبية", callback_data=f"mode_normal_{context}"),
            InlineKeyboardButton(text="📝 امتحان\nتجريبي",  callback_data=f"mode_exam_{context}"),
        ],
        [
            InlineKeyboardButton(text="⏱️ التحدي\nبالتوقيت", callback_data=f"mode_chrono_{context}"),
            InlineKeyboardButton(text="❌ مراجعة\nالأخطاء",  callback_data=f"mode_errors_{context}"),
        ],
        [InlineKeyboardButton(text="رجوع ▶️", callback_data="menu_exams")],
    ])


# ── تأكيد الوضع مع الشرح ──────────────────────────────────────────────────────

def exam_mode_confirm_kb(mode: str, context: str) -> InlineKeyboardMarkup:
    """زر التأكيد لبدء الامتحان مع الشرح."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ ابدأ الآن", callback_data=f"mode_confirm_{mode}_{context}")],
        [InlineKeyboardButton(text="◀️ اختر وضعاً آخر", callback_data=f"back_modes_{context}")],
    ])


# ── أوضاع الاختبار (بدون وضع عشوائي) ──────────────────────────────────────────

def exam_type_kb(context: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📘 تمارين تدريبية",            callback_data=f"etype_normal_{context}")],
        [InlineKeyboardButton(text="⏱️ التحدي بالتوقيت",           callback_data=f"etype_chrono_{context}")],
        [InlineKeyboardButton(text="❌ مراجعة الأخطاء",            callback_data=f"etype_errors_{context}")],
        [InlineKeyboardButton(text="📝 امتحان تجريبي",             callback_data=f"etype_exam_{context}")],
        [InlineKeyboardButton(text="رجوع ▶️",                      callback_data="menu_exams")],
    ])


# ── أثناء الاختبار (عادي/كرونو) — خيارات بعمودين + سطر إبلاغ/مفضلة ─────────

def answer_kb(q_id: int, choices: dict):
    rows = []
    items = list(choices.items())
    for i in range(0, len(items), 2):
        row = []
        for letter, text in items[i:i + 2]:
            row.append(InlineKeyboardButton(
                text=f"{letter}. {text}",
                callback_data=f"answer_{q_id}_{letter}"
            ))
        rows.append(row)
    rows.append([
        InlineKeyboardButton(text="📮 إبلاغ",             callback_data=f"report_q_{q_id}"),
        InlineKeyboardButton(text="⭐ أسئلتي المفضلة",    callback_data=f"fav_add_{q_id}"),
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ── Versions "question buttons only" pour utiliser avec make_question_display_kb ──

def _answer_buttons_only(q_id: int, choices: dict) -> list:
    """Retourne juste les boutons de réponse (liste de listes) sans InlineKeyboardMarkup."""
    rows = []
    items = list(choices.items())
    for i in range(0, len(items), 2):
        row = []
        for letter, text in items[i:i + 2]:
            row.append(InlineKeyboardButton(
                text=f"{letter}. {text}",
                callback_data=f"answer_{q_id}_{letter}"
            ))
        rows.append(row)
    rows.append([
        InlineKeyboardButton(text="📮 إبلاغ",             callback_data=f"report_q_{q_id}"),
        InlineKeyboardButton(text="⭐ أسئلتي المفضلة",    callback_data=f"fav_add_{q_id}"),
    ])
    return rows


def _exam_answer_buttons_only(q_id: int, choices: dict, current_idx: int, total: int,
                              answered_count: int, is_answered: bool = False, 
                              chosen: str = None) -> list:
    """Retourne juste les boutons de réponse pour le mode exam (liste de listes)."""
    rows = []
    items = list(choices.items())
    for i in range(0, len(items), 2):
        row = []
        for letter, text in items[i:i + 2]:
            if is_answered and letter == chosen:
                btn_text = f"✓ {letter}. {text}"
            else:
                btn_text = f"□ {letter}. {text}"
            row.append(InlineKeyboardButton(text=btn_text, callback_data=f"answer_{q_id}_{letter}"))
        rows.append(row)
    
    # Navigation dans l'examen (précédent/suivant)
    nav_row = []
    if current_idx > 0:
        nav_row.append(InlineKeyboardButton(text="◀️ السابق", callback_data="exam_nav_prev"))
    if current_idx < total - 1:
        nav_row.append(InlineKeyboardButton(text="التالي ▶️", callback_data="exam_nav_next"))
    else:
        nav_row.append(InlineKeyboardButton(text="✅ إنهاء الامتحان", callback_data="exam_submit"))
    
    if nav_row:
        rows.append(nav_row)
    
    # Bouton signaler (optionnel pour le mode exam)
    rows.append([InlineKeyboardButton(text="📮 إبلاغ عن مشكلة", callback_data=f"report_q_{q_id}")])
    
    return rows


def exam_question_nav_kb(q_id: int, choices: dict, current_idx: int, total: int,
                          answered_count: int, is_answered: bool = False, chosen: str = None):
    rows = []
    items = list(choices.items())
    for i in range(0, len(items), 2):
        row = []
        for letter, text in items[i:i + 2]:
            if is_answered and letter == chosen:
                btn_text = f"✓ {letter}. {text}"
            else:
                btn_text = f"□ {letter}. {text}"
            row.append(InlineKeyboardButton(text=btn_text, callback_data=f"answer_{q_id}_{letter}"))
        rows.append(row)

    rows.append([
        InlineKeyboardButton(text="📮 إبلاغ",             callback_data=f"report_q_{q_id}"),
        InlineKeyboardButton(text="⭐ أسئلتي المفضلة",    callback_data=f"fav_add_{q_id}"),
    ])

    nav = []
    if current_idx > 0:
        nav.append(InlineKeyboardButton(text="◀️ السابق", callback_data="exam_prev"))
    if current_idx < total - 1:
        nav.append(InlineKeyboardButton(text="التالي ▶️", callback_data="exam_next"))
    if nav:
        rows.append(nav)

    rows.append([InlineKeyboardButton(
        text=f"🏁 إنهاء وإظهار النتيجة ({answered_count}/{total})",
        callback_data="exam_submit"
    )])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def next_question_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="السؤال التالي ▶️",  callback_data="next_q")],
        [InlineKeyboardButton(text="🚪 أنهي الاختبار",  callback_data="end_exam")],
    ])


def end_exam_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 أرى نتائجي",        callback_data="menu_stats")],
        [InlineKeyboardButton(text="🔄 اختبار جديد",       callback_data="menu_exams")],
        [InlineKeyboardButton(text="🏠 القائمة الرئيسية",  callback_data="back_main")],
    ])


def end_exam_with_review_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔍 مراجعة إجاباتي",    callback_data="review_start")],
        [
            InlineKeyboardButton(text="📊 إحصائياتي",      callback_data="menu_stats"),
            InlineKeyboardButton(text="🔄 اختبار جديد",    callback_data="menu_exams"),
        ],
        [InlineKeyboardButton(text="🏠 القائمة الرئيسية",  callback_data="back_main")],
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
        InlineKeyboardButton(text="🏁 النتيجة",           callback_data="review_result"),
        InlineKeyboardButton(text="🏠 القائمة",           callback_data="back_main"),
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ── وصف نوع الاختبار قبل البدء (تأكيد) ──────────────────────────────────────

def exam_confirm_kb(mode: str, rest: str):
    """Shown before starting an exam — gives a description and a confirm button."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ ابدأ الآن",         callback_data=f"estart_{mode}_{rest}")],
        [InlineKeyboardButton(text="↩️ تغيير النوع",      callback_data=f"ecount_{rest}")],
    ])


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
        [InlineKeyboardButton(text="📈 الإحصائيات العامة",        callback_data="stats_general")],
        [InlineKeyboardButton(text="📚 مستوى التمكن بكل مادة",   callback_data="stats_mastery")],
        [
            InlineKeyboardButton(text="⚠️ نقاط الضعف",           callback_data="stats_analysis"),
            InlineKeyboardButton(text="❌ الأسئلة الأصعب",        callback_data="stats_hard"),
        ],
        [InlineKeyboardButton(text="📊 الأداء حسب المادة",        callback_data="stats_by_subject")],
        [InlineKeyboardButton(text="🏆 لوحة المتصدرين",           callback_data="menu_leaderboard")],
        [InlineKeyboardButton(text="رجوع ▶️",                     callback_data="back_main")],
    ])


def admin_stats_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📈 إحصائيات عامة",          callback_data="admin_stats")],
        [InlineKeyboardButton(text="👥 إحصائيات حسب الجنس",      callback_data="admin_gender_stats")],
        [InlineKeyboardButton(text="📚 المواد الصعبة",          callback_data="admin_hard_subjects")],
        [InlineKeyboardButton(text="❌ أكثر الأخطاء",           callback_data="admin_top_errors")],
        [InlineKeyboardButton(text="👤 متابعة الطلاب",          callback_data="admin_students")],
        [InlineKeyboardButton(text="🏆 لوحة المتصدرين",         callback_data="admin_leaderboard")],
        [InlineKeyboardButton(text="↩️ لوحة الإدارة",            callback_data="admin_panel")],
    ])


def back_main_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🏠 أعود للقائمة الرئيسية", callback_data="back_main")]
    ])


def admin_back_kb():
    """Back button pointing to admin panel (used in admin-only screens)."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="↩️ لوحة الإدارة", callback_data="admin_panel")]
    ])


def back_stats_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="رجوع ▶️",               callback_data="menu_stats"),
            InlineKeyboardButton(text="🏠 الرئيسية",           callback_data="back_main"),
        ],
    ])


# ── ركن التفاعل ───────────────────────────────────────────────────────────────

def student_corner_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="❓ أسئلة شائعة",          callback_data="corner_faq"),
            InlineKeyboardButton(text="➕ اقترح سؤالاً",         callback_data="menu_propose"),
        ],
        [
            InlineKeyboardButton(text="🚨 أبلّغ عن مشكلة",       callback_data="corner_problem"),
            InlineKeyboardButton(text="💡 اقترح تحسيناً",        callback_data="corner_improvement"),
        ],
        [
            InlineKeyboardButton(text="🤝 مساهماتي",            callback_data="contrib_mine"),
            InlineKeyboardButton(text="⭐ تقييم",                callback_data="corner_review"),
        ],
        [InlineKeyboardButton(text="رجوع ▶️",                    callback_data="back_main")],
    ])


def corner_cancel_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❌ أتراجع", callback_data="menu_corner")],
    ])


# ── الأسئلة الشائعة (FAQ) ─────────────────────────────────────────────────────

def faq_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🤖 كيف يعمل البوت؟",      callback_data="faq_bot"),
            InlineKeyboardButton(text="📝 كيف أبدأ اختباراً؟",   callback_data="faq_exam"),
        ],
        [
            InlineKeyboardButton(text="📚 المواد المتاحة",        callback_data="faq_subjects"),
            InlineKeyboardButton(text="🏆 الامتحان التجريبي",     callback_data="faq_official"),
        ],
        [
            InlineKeyboardButton(text="📊 الإحصائيات",           callback_data="faq_stats"),
            InlineKeyboardButton(text="🔧 مشاكل تقنية",          callback_data="faq_tech"),
        ],
        [InlineKeyboardButton(text="رجوع ▶️",                    callback_data="back_main")],
    ])


def faq_back_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="رجوع ▶️",                 callback_data="corner_faq"),
            InlineKeyboardButton(text="🏠 الرئيسية",             callback_data="back_main"),
        ],
    ])


# ── لوحة الإدارة ─────────────────────────────────────────────────────────────

def admin_menu_kb(role: str = "moderator", inbox_count: int = 0):
    """Role-aware admin menu. Moderators see proposals+reports only."""
    is_super = role in ("super_admin", "backup_admin")
    inbox_text = f"📮 البريد ({inbox_count})" if inbox_count > 0 else "📮 البريد"
    rows = [
        [InlineKeyboardButton(text=inbox_text,              callback_data="admin_inbox")],
    ]
    if is_super:
        rows += [
            [InlineKeyboardButton(text="📈 مركز الإحصائيات",      callback_data="admin_stats_menu")],
            [InlineKeyboardButton(text="📢 بث رسالة",            callback_data="admin_broadcast")],
            [InlineKeyboardButton(text="📋 سجل الإجراءات",         callback_data="admin_logs")],
            [
                InlineKeyboardButton(text="⚙️ الإعدادات والمشرفين", callback_data="admin_settings_menu"),
            ],
        ]
    rows.append([InlineKeyboardButton(text="👤 وضع المستخدم", callback_data="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_settings_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👑 إدارة المشرفين", callback_data="admin_manage")],
        [InlineKeyboardButton(text="⚙️ إظهار/إخفاء الجلسات", callback_data="admin_sessions")],
        [InlineKeyboardButton(text="🔘 إظهار/إخفاء الأزرار", callback_data="admin_buttons_menu")],
        [InlineKeyboardButton(text="📦 إدارة البيانات (CSV)", callback_data="admin_data_menu")],
        [InlineKeyboardButton(text="📦 نسخ احتياطي لقاعدة البيانات", callback_data="admin_backup_db")],
        [InlineKeyboardButton(text="↩️ لوحة الإدارة", callback_data="admin_panel")],
    ])

def admin_data_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📥 تحميل ملف الأسئلة (Exporter)", callback_data="admin_data_export")],
        [InlineKeyboardButton(text="📤 رفع ملف جديد (Importer)", callback_data="admin_data_import")],
        [InlineKeyboardButton(text="🔄 مزامنة Google Sheets", callback_data="admin_data_gsync")],
        [InlineKeyboardButton(text="↩️ الإعدادات", callback_data="admin_settings_menu")],
    ])


def admin_inbox_kb(counts: dict):
    """البريد submenu — each section shows its unread count."""
    proposals = counts.get("proposals", 0)
    reports   = counts.get("reports", 0)
    feedback  = counts.get("feedback", 0)
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text=f"📝 مراجعة الاقتراحات ({proposals})" if proposals else "📝 مراجعة الاقتراحات",
            callback_data="admin_proposals"
        )],
        [InlineKeyboardButton(
            text=f"🚨 الإبلاغات ({reports})" if reports else "🚨 الإبلاغات",
            callback_data="admin_reports"
        )],
        [InlineKeyboardButton(
            text=f"📬 ملاحظات الطلاب ({feedback})" if feedback else "📬 ملاحظات الطلاب",
            callback_data="admin_feedback"
        )],
        [InlineKeyboardButton(text="↩️ لوحة الإدارة",             callback_data="admin_panel")],
    ])


def admin_manage_kb(admins: list, current_admin_id: int):
    rows = []
    for a in admins:
        if a["telegram_id"] == current_admin_id:
            continue
        if a["role"] == "super_admin":
            continue
        name = a["first_name"] or f"ID {a['telegram_id']}"
        rows.append([
            InlineKeyboardButton(text=f"🔄 {name}", callback_data=f"amgmt_changerole_{a['telegram_id']}"),
            InlineKeyboardButton(text="🗑️ حذف",    callback_data=f"amgmt_remove_{a['telegram_id']}"),
        ])
    rows.append([InlineKeyboardButton(text="➕ إضافة مشرف", callback_data="amgmt_add")])
    rows.append([InlineKeyboardButton(text="↩️ لوحة الإدارة", callback_data="admin_panel")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def broadcast_options_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ إضافة زر «تجربة الأسئلة الجديدة»", callback_data="broadcast_send_with_btn")],
        [InlineKeyboardButton(text="❌ إرسال بدون زر", callback_data="broadcast_send_no_btn")],
        [InlineKeyboardButton(text="إلغاء", callback_data="admin_panel")]
    ])

def community_challenge_play_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🚀 تجربة الأسئلة الجديدة", callback_data="exam_community_start")]
    ])


def admin_proposal_action_kb(proposal_id: int, idx: int = 0, total: int = 1):
    rows = [
        [
            InlineKeyboardButton(text="👨‍🎓 قبول عادي",  callback_data=f"prop_accept_normal_{proposal_id}"),
            InlineKeyboardButton(text="⭐ قبول مميز",   callback_data=f"prop_accept_star_{proposal_id}"),
        ],
        [
            InlineKeyboardButton(text="❌ رفض مع سبب", callback_data=f"prop_reject_{proposal_id}"),
            InlineKeyboardButton(text="✏️ تعديل وقبول", callback_data=f"prop_edit_{proposal_id}"),
        ],
    ]
    nav = []
    if idx > 0:
        nav.append(InlineKeyboardButton(text="◀️ السابق", callback_data=f"admin_prop_nav_{idx - 1}"))
    if idx < total - 1:
        nav.append(InlineKeyboardButton(text="التالي ▶️", callback_data=f"admin_prop_nav_{idx + 1}"))
    if nav:
        rows.append(nav)
    rows.append([InlineKeyboardButton(text="↩️ لوحة الإدارة", callback_data="admin_panel")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_proposal_view_kb(proposal_id: int, idx: int = 0, total: int = 1):
    rows = []
    nav = []
    if idx > 0:
        nav.append(InlineKeyboardButton(text="◀️ السابق", callback_data=f"admin_prop_nav_{idx - 1}"))
    if idx < total - 1:
        nav.append(InlineKeyboardButton(text="التالي ▶️", callback_data=f"admin_prop_nav_{idx + 1}"))
    if nav:
        rows.append(nav)
    rows.append([InlineKeyboardButton(text="↩️ لوحة الإدارة", callback_data="admin_panel")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_reports_list_kb(reports: list):
    rows = []
    for r in reports[:10]:
        rows.append([InlineKeyboardButton(
            text=f"✅ تمت مراجعة الإبلاغ #{r['id']}",
            callback_data=f"admin_rpt_done_{r['id']}"
        )])
    rows.append([InlineKeyboardButton(text="↩️ لوحة الإدارة", callback_data="admin_panel")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ── إدارة الجلسات — حسب المادة ───────────────────────────────────────────────

def admin_sessions_subject_kb():
    """Show subjects to pick from for session management."""
    keys = list(SUBJECTS.keys())
    rows = []
    for i in range(0, len(keys), 2):
        row = []
        for key in keys[i:i + 2]:
            num  = SUBJECT_NUM.get(key, "•")
            name = SUBJECT_SHORT.get(key, key)
            row.append(InlineKeyboardButton(
                text=f"{num}. {name}",
                callback_data=f"admin_sess_subj_{key}"
            ))
        rows.append(row)
    rows.append([InlineKeyboardButton(text="↩️ لوحة الإدارة", callback_data="admin_panel")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_sessions_courses_kb(subject: str, hidden_set: set):
    """Toggle-visibility buttons for courses of a given subject."""
    courses = COURSES_BY_SUBJECT.get(subject, [])
    rows = []
    for c in courses:
        cn   = c["course_number"]
        icon = "🚫" if cn in hidden_set else "👁️"
        name = c["name"][:26] + ("…" if len(c["name"]) > 26 else "")
        rows.append([InlineKeyboardButton(
            text=f"{icon} {cn}. {name}",
            callback_data=f"admin_sess_toggle_{subject}_{cn}"
        )])
    rows.append([
        InlineKeyboardButton(text="↩️ المواد",       callback_data="admin_sessions"),
        InlineKeyboardButton(text="🏠 لوحة الإدارة", callback_data="admin_panel"),
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# Keep old admin_sessions_kb as alias for backward compatibility
def admin_sessions_kb(hidden_set):
    return admin_sessions_subject_kb()


# ── إدارة أزرار القائمة الرئيسية للطلاب ───────────────────────────────────────

def admin_student_buttons_kb():
    """Show overview of student menu button visibility."""
    hidden = student_buttons_state.get_hidden()
    total = len(student_buttons_state.AVAILABLE_BUTTONS)
    visible_count = total - len(hidden)
    
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="📋 إدارة أزرار القائمة الرئيسية",
            callback_data="admin_edit_buttons"
        )],
        [InlineKeyboardButton(
            text=f"👁️ مرئي: {visible_count}  |  🚫 مخفي: {len(hidden)}",
            callback_data="admin_edit_buttons"
        )],
        [InlineKeyboardButton(text="↩️ لوحة الإدارة", callback_data="admin_panel")],
    ])


def admin_edit_student_buttons_kb(hidden_set: set):
    """Toggle visibility buttons for all student menu buttons."""
    buttons_config = student_buttons_state.AVAILABLE_BUTTONS
    rows = []
    
    for button_id, info in buttons_config.items():
        is_hidden = button_id in hidden_set
        status = "🚫 مخفي" if is_hidden else "👁️ مرئي"
        button_text = f"{status} — {info['text']}"
        rows.append([InlineKeyboardButton(
            text=button_text,
            callback_data=f"admin_toggle_button_{button_id}"
        )])
    
    rows.append([InlineKeyboardButton(text="↩️ لوحة الإدارة", callback_data="admin_panel")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ── المفضلة — اختيار المادة أولاً ────────────────────────────────────────────

def favorites_subjects_kb(subjects_with_counts: dict):
    keys = [s for s in SUBJECTS.keys() if s in subjects_with_counts]
    rows = []
    for i in range(0, len(keys), 2):
        row = []
        for key in keys[i:i + 2]:
            count = subjects_with_counts[key]
            num   = SUBJECT_NUM.get(key, "•")
            name  = SUBJECT_SHORT.get(key, key)
            row.append(InlineKeyboardButton(
                text=f"{num}. {name} ({count})",
                callback_data=f"fav_subj_{key}"
            ))
        rows.append(row)
    rows.append([InlineKeyboardButton(text="🏠 القائمة الرئيسية", callback_data="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def favorites_list_kb(questions: list, back_cb: str = "menu_favorites"):
    rows = []
    for i, q in enumerate(questions, 1):
        qid  = q["id"]
        cn   = q.get("course_number", "?")
        subj = SUBJECT_SHORT.get(q.get("subject", ""), "")
        info = f"درس {cn}" + (f" — {subj}" if subj else "")
        rows.append([
            InlineKeyboardButton(text="🗑️ حذف",            callback_data=f"fav_del_{qid}"),
            InlineKeyboardButton(text=f"📖 س{i} | {info}", callback_data=f"fav_view_{qid}"),
        ])
    rows.append([InlineKeyboardButton(text="رجوع ▶️", callback_data=back_cb)])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ── اقتراح سؤال ──────────────────────────────────────────────────────────────

def propose_subject_kb():
    keys = list(SUBJECTS.keys())
    rows = []
    for i in range(0, len(keys) - 1, 2):
        rows.append([_subject_btn(keys[i], "propose_subj"), _subject_btn(keys[i + 1], "propose_subj")])
    if len(keys) % 2 == 1:
        rows.append([_subject_btn(keys[-1], "propose_subj")])
    rows.append([InlineKeyboardButton(text="رجوع ▶️", callback_data="menu_corner")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def propose_correct_kb():
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="A", callback_data="propose_correct_A"),
        InlineKeyboardButton(text="B", callback_data="propose_correct_B"),
        InlineKeyboardButton(text="C", callback_data="propose_correct_C"),
        InlineKeyboardButton(text="D", callback_data="propose_correct_D"),
    ]])


# ── مساهمات الطلبة ────────────────────────────────────────────────────────────

def contributions_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📋 مساهماتي",           callback_data="contrib_mine")],
        [InlineKeyboardButton(text="👥 مساهمات الطلبة",     callback_data="contrib_browse")],
        [InlineKeyboardButton(text="🏠 القائمة الرئيسية",   callback_data="back_main")],
    ])


STATUS_ICON_KB = {
    "pending":           "⏳",
    "accepted":          "✅",
    "rejected":          "❌",
    "accepted_modified": "✅🔧",
}


def my_proposals_list_kb(proposals: list):
    rows = []
    for i, p in enumerate(proposals[:12], 1):
        icon   = STATUS_ICON_KB.get(p["status"], "❓")
        star   = " ⭐" if p["is_starred"] else ""
        q_text = (p["question"][:28] + "…") if len(p["question"]) > 28 else p["question"]
        rows.append([InlineKeyboardButton(
            text=f"{icon}{star} {i}. {q_text}",
            callback_data=f"contrib_mine_p_{p['id']}"
        )])
    if len(proposals) > 12:
        rows.append([InlineKeyboardButton(
            text=f"… و{len(proposals) - 12} اقتراح آخر",
            callback_data="contrib_mine"
        )])
    rows.append([InlineKeyboardButton(text="رجوع ▶️", callback_data="contrib_menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def my_proposal_detail_kb(proposal_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="◀️ قائمة مساهماتي", callback_data="contrib_mine"),
            InlineKeyboardButton(text="🏠 الرئيسية",        callback_data="back_main"),
        ],
    ])


def contrib_subjects_kb(summary: dict):
    keys = [s for s in SUBJECTS.keys() if s in summary]
    rows = []
    for i in range(0, len(keys), 2):
        row = []
        for key in keys[i:i + 2]:
            total = sum(summary[key].values())
            num   = SUBJECT_NUM.get(key, "•")
            name  = SUBJECT_SHORT.get(key, key)
            row.append(InlineKeyboardButton(
                text=f"{num}. {name} ({total})",
                callback_data=f"contrib_bs_{key}"
            ))
        rows.append(row)
    rows.append([InlineKeyboardButton(text="رجوع ▶️", callback_data="contrib_menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def contrib_courses_kb(subject: str, courses_with_counts: list):
    rows = []
    for cn, name, count in courses_with_counts:
        rows.append([InlineKeyboardButton(
            text=f"درس {cn} — {name}  ({count} مساهمة)",
            callback_data=f"contrib_bc_{subject}_{cn}"
        )])
    rows.append([InlineKeyboardButton(text="رجوع ▶️", callback_data="contrib_browse")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def contrib_proposals_list_kb(proposals: list, subject: str, cn: int):
    rows = []
    for i, p in enumerate(proposals[:10], 1):
        star   = "⭐ " if p["is_starred"] else ""
        q_text = p["modified_question"] or p["question"]
        short  = (q_text[:30] + "…") if len(q_text) > 30 else q_text
        rows.append([InlineKeyboardButton(
            text=f"{star}{i}. {short}",
            callback_data=f"contrib_vp_{p['id']}"
        )])
    if len(proposals) > 10:
        rows.append([InlineKeyboardButton(
            text=f"… و{len(proposals) - 10} سؤال آخر",
            callback_data=f"contrib_bc_{subject}_{cn}"
        )])
    rows.append([InlineKeyboardButton(
        text="رجوع ▶️", callback_data=f"contrib_bs_{subject}"
    )])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def contrib_proposal_view_kb(proposal_id: int, subject: str, cn: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="🚨 إبلاغ عن مشكلة في هذا السؤال",
            callback_data=f"report_s_p_{proposal_id}"
        )],
        [
            InlineKeyboardButton(text="◀️ العودة للقائمة", callback_data=f"contrib_bc_{subject}_{cn}"),
            InlineKeyboardButton(text="🏠 الرئيسية",       callback_data="back_main"),
        ],
    ])


def report_type_kb(q_id: int, target: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📝 خطأ في المحتوى",         callback_data=f"report_t_err_{target}_{q_id}")],
        [InlineKeyboardButton(text="❌ الإجابة الصحيحة خاطئة",  callback_data=f"report_t_wrong_{target}_{q_id}")],
        [InlineKeyboardButton(text="🔁 سؤال مكرر",             callback_data=f"report_t_dup_{target}_{q_id}")],
        [InlineKeyboardButton(text="❓ سؤال غير واضح",          callback_data=f"report_t_unclear_{target}_{q_id}")],
        [InlineKeyboardButton(text="📌 سبب آخر",               callback_data=f"report_t_other_{target}_{q_id}")],
        [InlineKeyboardButton(text="❌ إلغاء",                 callback_data="back_main")],
    ])


# ── عرض السؤال في زر غير قابل للنقر (عريض + عرض كامل) ──────────────────────

def make_question_display_kb(question_text: str, answer_buttons: list):
    """
    إنشاء لوحة مفاتيح مع عرض السؤال في زر غير قابل للنقر في الأعلى.
    الزر الأول يحتوي على نص السؤال مع التفاف تلقائي.
    
    Args:
        question_text: نص السؤال
        answer_buttons: قائمة صفوف الأزرار (الخيارات)
    
    Returns:
        InlineKeyboardMarkup مع السؤال في الأعلى
    """
    rows = []
    # إضافة السؤال كزر غير قابل للنقر (يستخدم callback_data="noop")
    rows.append([InlineKeyboardButton(
        text=question_text,
        callback_data="noop"
    )])
    # إضافة فاصل بصري
    rows.append([InlineKeyboardButton(
        text="━━━━━━━━━━━━━━━━━━━━━━",
        callback_data="noop"
    )])
    # إضافة أزرار الإجابات
    rows.extend(answer_buttons)
    
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_feedback_menu_kb(counts_dict: dict):
    prob_c = counts_dict.get("problem", 0)
    imp_c = counts_dict.get("improvement", 0)
    rev_c = counts_dict.get("review", 0)
    
    prob_text = f"🚨 مشاكل ({prob_c})" if prob_c > 0 else "🚨 مشاكل"
    imp_text = f"💡 تحسينات ({imp_c})" if imp_c > 0 else "💡 تحسينات"
    rev_text = f"⭐ تقييمات ({rev_c})" if rev_c > 0 else "⭐ تقييمات"
    
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=prob_text, callback_data="admin_fb_cat_problem")],
        [InlineKeyboardButton(text=imp_text, callback_data="admin_fb_cat_improvement")],
        [InlineKeyboardButton(text=rev_text, callback_data="admin_fb_cat_review")],
        [InlineKeyboardButton(text="↩️ لوحة الإدارة", callback_data="admin_panel")]
    ])


def admin_feedback_status_menu_kb(category: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📬 غير مقروءة (Non lu)", callback_data=f"admin_fb_nav_{category}_pending_0")],
        [InlineKeyboardButton(text="💬 مجاب عليها (Répondu)", callback_data=f"admin_fb_nav_{category}_replied_0")],
        [InlineKeyboardButton(text="📁 مؤرشفة (Archivé)", callback_data=f"admin_fb_nav_{category}_reviewed_0")],
        [InlineKeyboardButton(text="↩️ رجوع للتصنيفات", callback_data="admin_feedback")]
    ])


def admin_feedback_action_kb(feedback_id: int, idx: int = 0, total: int = 1, category: str = "", msg_status: str = "pending", list_status: str = "pending"):
    rows = []
    if msg_status == "pending":
        rows.append([
            InlineKeyboardButton(text="💬 الرد على الطالب", callback_data=f"admin_fb_reply_{feedback_id}_{list_status}"),
            InlineKeyboardButton(text="✅ علامة كمقروء", callback_data=f"admin_fb_read_{feedback_id}_{list_status}")
        ])
    
    nav = []
    if idx > 0:
        nav.append(InlineKeyboardButton(text="◀️ السابق", callback_data=f"admin_fb_nav_{category}_{list_status}_{idx - 1}"))
    if idx < total - 1:
        nav.append(InlineKeyboardButton(text="التالي ▶️", callback_data=f"admin_fb_nav_{category}_{list_status}_{idx + 1}"))
    
    if nav:
        rows.append(nav)
    
    rows.append([InlineKeyboardButton(text="↩️ رجوع للقائمة", callback_data=f"admin_fb_cat_{category}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)
