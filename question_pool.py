"""
Merged question pool: official questions + accepted student proposals.

ID convention:
  Official:  q["id"]  (1 – 99 999)
  Proposals: 200 000 + proposal["id"]

Source badges:
  🏛️  official      — questions created by academy staff
  👨‍🎓  contribution  — validated student proposals
  ⭐  remarkable    — starred (excellent) student contributions
"""
from data.data_manager import QUESTIONS_OFFICIELLES

PROPOSAL_ID_OFFSET = 200_000

SOURCE_BADGE: dict[str, str] = {
    "official":     "🏛️",
    "contribution": "👨‍🎓",
    "remarkable":   "⭐",
}
SOURCE_LABEL: dict[str, str] = {
    "official":     "سؤال رسمي",
    "contribution": "مساهمة طالب",
    "remarkable":   "مساهمة مميزة",
}

# Tag official questions once at import time
for _q in QUESTIONS_OFFICIELLES:
    _q.setdefault("source", "official")


def _proposal_to_question(p) -> dict:
    """Convert a DB proposal row to a unified question dict."""
    q_text   = p["modified_question"] or p["question"]
    choice_a = p["modified_choice_a"] or p["choice_a"]
    choice_b = p["modified_choice_b"] or p["choice_b"]
    choice_c = p["modified_choice_c"] or p["choice_c"]
    choice_d = p["modified_choice_d"] or p["choice_d"]
    correct  = p["modified_correct_answer"] or p["correct_answer"]
    source   = "remarkable" if p["is_starred"] else "contribution"
    return {
        "id":            PROPOSAL_ID_OFFSET + p["id"],
        "course_number": p["course_number"] or 0,
        "subject":       p["subject"],
        "question":      q_text,
        "choices":       {"A": choice_a, "B": choice_b, "C": choice_c, "D": choice_d},
        "correct":       correct,
        "explanation":   (p["admin_feedback"] or "") if p["admin_feedback"] else "",
        "source":        source,
        "_proposal_id":  p["id"],
    }


async def get_merged_pool() -> list:
    """All official questions + all accepted proposals as a unified list."""
    from database import get_accepted_proposals
    proposals = await get_accepted_proposals()
    pool = list(QUESTIONS_OFFICIELLES)
    for p in proposals:
        pool.append(_proposal_to_question(p))
    return pool


async def merged_for_course(course_number: int) -> list:
    pool = await get_merged_pool()
    return [q for q in pool if q.get("course_number") == course_number]


async def merged_for_courses(course_numbers: list) -> list:
    cns  = set(course_numbers)
    pool = await get_merged_pool()
    return [q for q in pool if q.get("course_number") in cns]


async def merged_for_course_range(from_cn: int, to_cn: int) -> list:
    pool = await get_merged_pool()
    return [q for q in pool if from_cn <= q.get("course_number", 0) <= to_cn]


async def merged_for_subject(subject: str) -> list:
    pool = await get_merged_pool()
    return [q for q in pool if q.get("subject") == subject]


async def merged_for_ids(qids: list) -> list:
    id_set = set(qids)
    pool   = await get_merged_pool()
    return [q for q in pool if q["id"] in id_set]
