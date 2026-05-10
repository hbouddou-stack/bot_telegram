import random
from data.data_manager import (
    SUBJECTS, COURSES, QUESTIONS_OFFICIELLES,
    COURSE_BY_NUMBER, COURSES_BY_SUBJECT
)

_DAYS_AR   = ["الإثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]
_MONTHS_AR = [
    "يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
    "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر",
]


def get_gender_greeting(gender: str, male_msg: str, female_msg: str, neutral_msg: str) -> str:
    if gender == "male":
        return male_msg
    elif gender == "female":
        return female_msg
    return neutral_msg


def praise_message(gender: str) -> str:
    return get_gender_greeting(
        gender,
        "يا أخي 👏 أحسنت! إجابة صحيحة ✅",
        "يا أختي 👏 أحسنتِ! إجابة صحيحة ✅",
        "👏 أحسنت! إجابة صحيحة ✅"
    )


def wrong_message(gender: str, correct_letter: str, correct_text: str) -> str:
    base = get_gender_greeting(
        gender,
        "يا أخي، للأسف الإجابة خاطئة ❌",
        "يا أختي، للأسف الإجابة خاطئة ❌",
        "للأسف الإجابة خاطئة ❌"
    )
    return f"{base}\n✅ الإجابة الصحيحة: {correct_letter}. {correct_text}"


# ── Filtrage par course_number (règle critique) ──────────────────────────────

def get_questions_for_course(course_number: int) -> list:
    return [q for q in QUESTIONS_OFFICIELLES if q["course_number"] == course_number]


def get_questions_for_course_range(from_cn: int, to_cn: int) -> list:
    return [q for q in QUESTIONS_OFFICIELLES if from_cn <= q["course_number"] <= to_cn]


def get_questions_for_subject(subject: str) -> list:
    return [q for q in QUESTIONS_OFFICIELLES if q["subject"] == subject]


def get_questions_by_ids(qids: list) -> list:
    return [q for q in QUESTIONS_OFFICIELLES if q["id"] in qids]


def get_question_by_id(qid: int):
    for q in QUESTIONS_OFFICIELLES:
        if q["id"] == qid:
            return q
    return None


def get_questions_for_courses(course_numbers: list) -> list:
    cns = set(course_numbers)
    return [q for q in QUESTIONS_OFFICIELLES if q["course_number"] in cns]


# ── Helpers cours ─────────────────────────────────────────────────────────────

def get_course(course_number: int) -> dict | None:
    return COURSE_BY_NUMBER.get(course_number)


def get_courses_for_subject(subject: str) -> list:
    return COURSES_BY_SUBJECT.get(subject, [])


def course_question_count(course_number: int) -> int:
    return len(get_questions_for_course(course_number))


# ── Noms ─────────────────────────────────────────────────────────────────────

def subject_name(subject_key: str) -> str:
    return SUBJECTS.get(subject_key, subject_key)


def course_label(course_number: int) -> str:
    c = get_course(course_number)
    if not c:
        return f"درس {course_number}"
    return f"الدرس {course_number} — {c['name']}"


# ── Calculs ──────────────────────────────────────────────────────────────────

def score_percentage(correct: int, total: int) -> float:
    if total == 0:
        return 0.0
    return round((correct / total) * 100, 1)


def mastery_emoji(pct: float) -> str:
    if pct >= 90:
        return "🌟"
    elif pct >= 70:
        return "✅"
    elif pct >= 50:
        return "📈"
    elif pct > 0:
        return "⚠️"
    return "❓"


def parse_count(count_str: str, available: int) -> int:
    if count_str == "all":
        return available
    try:
        n = int(count_str)
        return min(n, available)
    except ValueError:
        return available


def format_arabic_date(iso_str: str) -> str:
    """تنسيق التاريخ بالعربية الكاملة: الجمعة 8 مايو 2026"""
    if not iso_str:
        return "غير معروف"
    try:
        from datetime import datetime
        dt = datetime.fromisoformat(iso_str)
        day_name = _DAYS_AR[dt.weekday()]
        month    = _MONTHS_AR[dt.month - 1]
        return f"{day_name} {dt.day} {month} {dt.year} — {dt.hour:02d}:{dt.minute:02d}"
    except Exception:
        return iso_str


def format_date(iso_str: str) -> str:
    return format_arabic_date(iso_str)
