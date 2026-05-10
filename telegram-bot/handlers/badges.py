"""
نظام الإنجازات (Badges) — Achievements system
"""
import asyncio
from aiogram import Router, F, Bot
from aiogram.types import CallbackQuery
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from database import (
    award_badge, has_badge, get_user_badges, get_user,
    get_user_total_answers, get_consecutive_high_scores,
    get_accepted_proposals_count, get_community_leaderboard_rank,
    get_unique_correct_count,
)
from keyboards import back_main_kb
from data.data_manager import QUESTIONS_OFFICIELLES, SUBJECTS
from utils import score_percentage

router = Router()

# ── Définitions des badges ────────────────────────────────────────────────────

BADGE_DEFINITIONS = {
    "first_exam": {
        "emoji": "🌱",
        "name_ar": "المبتدئ",
        "desc": "أنهيت أول اختبار لك",
    },
    "fifty_answers": {
        "emoji": "📚",
        "name_ar": "القارئ",
        "desc": "أجبت على 50 سؤالاً",
    },
    "hundred_answers": {
        "emoji": "📖",
        "name_ar": "المتعلم",
        "desc": "أجبت على 100 سؤال",
    },
    "perfect_score": {
        "emoji": "💯",
        "name_ar": "الكمال",
        "desc": "حصلت على 100% في اختبار (5 أسئلة أو أكثر)",
    },
    "three_streaks": {
        "emoji": "🎯",
        "name_ar": "المتقن",
        "desc": "حصلت على 90% أو أكثر في 3 اختبارات متتالية",
    },
    "contributor": {
        "emoji": "⭐",
        "name_ar": "المساهم",
        "desc": "تم قبول 3 أسئلة اقترحتها",
    },
    "challenge_champ": {
        "emoji": "🧠",
        "name_ar": "بطل التحدي",
        "desc": "من أفضل 3 في ترتيب تحدي المجتمع",
    },
    "subject_master": {
        "emoji": "🏆",
        "name_ar": "خبير المادة",
        "desc": "أجبت على جميع أسئلة مادة بشكل صحيح",
    },
    "speed_demon": {
        "emoji": "⚡",
        "name_ar": "البرق",
        "desc": "أنهيت تحدي كرونو (10+ أسئلة) بدون أي خطأ",
    },
}

TOTAL_QUESTIONS = len(QUESTIONS_OFFICIELLES)

# Count questions per subject
_QUESTIONS_PER_SUBJECT = {}
for _q in QUESTIONS_OFFICIELLES:
    subj = _q.get("subject", "")
    _QUESTIONS_PER_SUBJECT[subj] = _QUESTIONS_PER_SUBJECT.get(subj, 0) + 1


async def check_and_award_badges(user_id: int, bot: Bot, session: dict = None):
    """
    Check all badge conditions and award any new badges.
    Called after _finalize_exam with the exam session data.
    """
    newly_awarded = []

    # 1. first_exam — premier examen terminé
    if not await has_badge(user_id, "first_exam"):
        user = await get_user(user_id)
        if user and (user["exams_count"] or 0) >= 1:
            if await award_badge(user_id, "first_exam"):
                newly_awarded.append("first_exam")

    # 2. fifty_answers — 50 réponses au total
    if not await has_badge(user_id, "fifty_answers"):
        total = await get_user_total_answers(user_id)
        if total >= 50:
            if await award_badge(user_id, "fifty_answers"):
                newly_awarded.append("fifty_answers")

    # 3. hundred_answers — 100 réponses au total
    if not await has_badge(user_id, "hundred_answers"):
        total = await get_user_total_answers(user_id)
        if total >= 100:
            if await award_badge(user_id, "hundred_answers"):
                newly_awarded.append("hundred_answers")

    # 4. perfect_score — 100% sur un examen (≥5 questions)
    if session and not await has_badge(user_id, "perfect_score"):
        correct = session.get("correct", 0)
        wrong = session.get("wrong", 0)
        total_q = correct + wrong
        if total_q >= 5 and wrong == 0:
            if await award_badge(user_id, "perfect_score"):
                newly_awarded.append("perfect_score")

    # 5. three_streaks — 3 examens consécutifs ≥ 90%
    if not await has_badge(user_id, "three_streaks"):
        if await get_consecutive_high_scores(user_id, threshold=90, count=3):
            if await award_badge(user_id, "three_streaks"):
                newly_awarded.append("three_streaks")

    # 6. contributor — 3 questions acceptées
    if not await has_badge(user_id, "contributor"):
        accepted = await get_accepted_proposals_count(user_id)
        if accepted >= 3:
            if await award_badge(user_id, "contributor"):
                newly_awarded.append("contributor")

    # 7. challenge_champ — Top 3 du leaderboard communautaire
    if not await has_badge(user_id, "challenge_champ"):
        rank = await get_community_leaderboard_rank(user_id)
        if 1 <= rank <= 3:
            if await award_badge(user_id, "challenge_champ"):
                newly_awarded.append("challenge_champ")

    # 8. subject_master — toutes les questions d'une matière correctes
    if not await has_badge(user_id, "subject_master"):
        unique = await get_unique_correct_count(user_id)
        # Check per subject (simplified: if unique correct >= questions in any subject)
        from database import get_user_correct_questions_by_subject
        try:
            subject_counts = await get_user_correct_questions_by_subject(user_id)
            for subj, count in subject_counts.items():
                needed = _QUESTIONS_PER_SUBJECT.get(subj, 999999)
                if needed > 0 and count >= needed:
                    if await award_badge(user_id, "subject_master"):
                        newly_awarded.append("subject_master")
                    break
        except Exception:
            pass

    # 9. speed_demon — chrono 10+ questions sans erreur
    if session and not await has_badge(user_id, "speed_demon"):
        mode = session.get("mode", "")
        correct = session.get("correct", 0)
        wrong = session.get("wrong", 0)
        total_q = correct + wrong
        if mode == "chrono" and total_q >= 10 and wrong == 0:
            if await award_badge(user_id, "speed_demon"):
                newly_awarded.append("speed_demon")

    # Send notifications for newly awarded badges
    for badge_key in newly_awarded:
        badge = BADGE_DEFINITIONS[badge_key]
        try:
            await bot.send_message(
                user_id,
                f"🎉 تهانينا! لقد حصلت على إنجاز جديد!\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n\n"
                f"{badge['emoji']} <b>{badge['name_ar']}</b>\n"
                f"{badge['desc']}\n\n"
                f"🏅 شاهد جميع إنجازاتك من القائمة الرئيسية!",
                parse_mode="HTML"
            )
        except Exception:
            pass

    return newly_awarded


# ── Menu handler ──────────────────────────────────────────────────────────────

@router.callback_query(F.data == "menu_badges")
async def menu_badges(callback: CallbackQuery):
    user_id = callback.from_user.id
    badges = await get_user_badges(user_id)
    earned_keys = {b["badge_key"] for b in badges}

    total = len(BADGE_DEFINITIONS)
    earned = len(earned_keys)

    text = (
        f"🏅 <b>إنجازاتي</b> — {earned}/{total}\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n\n"
    )

    for key, badge in BADGE_DEFINITIONS.items():
        if key in earned_keys:
            text += f"✅ {badge['emoji']} <b>{badge['name_ar']}</b> — {badge['desc']}\n\n"
        else:
            text += f"🔒 {badge['emoji']} <b>{badge['name_ar']}</b> — {badge['desc']}\n\n"

    if earned == 0:
        text += "💡 أنهِ اختباراً لتحصل على أول إنجاز!\n"
    elif earned == total:
        text += "🌟 مبروك! أنت حصلت على جميع الإنجازات! 🌟\n"

    await callback.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🏠 القائمة الرئيسية", callback_data="back_main")],
        ]),
        parse_mode="HTML"
    )
