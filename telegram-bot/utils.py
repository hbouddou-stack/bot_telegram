from data.mock_data import SUBJECTS, TOPICS, LESSONS, QUESTIONS_OFFICIELLES
import random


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


def get_questions_for_lesson(lesson_id: str, count: int = None) -> list:
    qs = [q for q in QUESTIONS_OFFICIELLES if q["lesson_id"] == lesson_id]
    if count and count < len(qs):
        qs = random.sample(qs, count)
    return qs


def get_questions_for_topic(topic_id: str, count: int = None) -> list:
    qs = [q for q in QUESTIONS_OFFICIELLES if q["topic_id"] == topic_id]
    if count and count < len(qs):
        qs = random.sample(qs, count)
    return qs


def get_questions_for_subject(subject: str, count: int = None) -> list:
    qs = [q for q in QUESTIONS_OFFICIELLES if q["subject"] == subject]
    if count and count < len(qs):
        qs = random.sample(qs, count)
    return qs


def get_question_by_id(qid: int):
    for q in QUESTIONS_OFFICIELLES:
        if q["id"] == qid:
            return q
    return None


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


def subject_name(subject_key: str) -> str:
    return SUBJECTS.get(subject_key, subject_key)


def topic_name(topic_id: str) -> str:
    for topics in TOPICS.values():
        for t in topics:
            if t["id"] == topic_id:
                return t["name"]
    return topic_id


def lesson_name(lesson_id: str) -> str:
    for lessons in LESSONS.values():
        for l in lessons:
            if l["id"] == lesson_id:
                return l["name"]
    return lesson_id


def parse_count(count_str: str, available: int) -> int:
    if count_str == "all":
        return available
    try:
        n = int(count_str)
        return min(n, available)
    except ValueError:
        return available


def format_date(iso_str: str) -> str:
    if not iso_str:
        return "غير معروف"
    try:
        from datetime import datetime
        dt = datetime.fromisoformat(iso_str)
        return dt.strftime("%Y-%m-%d %H:%M")
    except Exception:
        return iso_str


def get_questions_by_ids(qids: list) -> list:
    return [q for q in QUESTIONS_OFFICIELLES if q["id"] in qids]
