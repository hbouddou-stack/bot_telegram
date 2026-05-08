import asyncio
import os
from aiogram import Router, F, Bot
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery
from database import (
    get_global_admin_stats, get_stats_by_gender, get_top_error_questions,
    get_all_users, get_pending_proposals, get_all_proposals_admin,
    update_proposal_full, get_proposal_by_id, get_proposals_count_by_status,
    update_proposal_status, get_user_count,
    get_all_feedback, get_feedback_count_by_type, get_all_user_ids,
    get_leaderboard, get_pending_reports, update_report_status,
    get_reports_count, log_moderation_action,
)
from keyboards import (
    admin_menu_kb, back_main_kb, admin_proposal_action_kb,
    admin_proposal_view_kb, broadcast_confirm_kb, admin_reports_list_kb,
)
from utils import subject_name, score_percentage, format_date
from data.mock_data import QUESTIONS_OFFICIELLES, SUBJECTS

TOTAL_QUESTIONS = len(QUESTIONS_OFFICIELLES)
router = Router()

ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "Janatlfirdaous").lstrip("@")


def is_admin(username: str) -> bool:
    if not username:
        return False
    return username.lstrip("@").lower() == ADMIN_USERNAME.lower()


# ── FSM States ────────────────────────────────────────────────────────────────

class BroadcastState(StatesGroup):
    typing  = State()
    confirm = State()


class AdminProposalState(StatesGroup):
    reject_reason = State()    # Rejection flow: waiting for reason text
    star_feedback = State()    # Star flow: waiting for feedback text
    mod_question  = State()    # Edit flow: waiting for modified question text
    mod_correct   = State()    # Edit flow: waiting for correct answer selection (callback)
    mod_feedback  = State()    # Edit flow: waiting for admin feedback (optional)


# ── Admin Panel Entry ─────────────────────────────────────────────────────────

@router.message(Command("admin"))
async def cmd_admin(message: Message):
    if not is_admin(message.from_user.username):
        await message.answer("⛔ ليس لديك صلاحية الوصول لهذا الأمر.")
        return
    await message.answer(
        "🧑‍🏫 لوحة الإدارة — أكاديمية الإمام الباجي\n\nاختر ما تريد:",
        reply_markup=admin_menu_kb()
    )


@router.callback_query(F.data == "admin_panel")
async def admin_panel(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.username):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    await state.clear()
    await callback.message.edit_text(
        "🧑‍🏫 لوحة الإدارة — أكاديمية الإمام الباجي\n\nاختر ما تريد:",
        reply_markup=admin_menu_kb()
    )


# ── Stats ─────────────────────────────────────────────────────────────────────

@router.callback_query(F.data == "admin_stats")
async def admin_stats(callback: CallbackQuery):
    if not is_admin(callback.from_user.username):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    stats = await get_global_admin_stats()
    total_users   = stats["total_users"] or 0
    total_exams   = stats["total_exams"] or 0
    total_correct = stats["total_correct"] or 0
    total_wrong   = stats["total_wrong"] or 0
    male   = stats["male_count"] or 0
    female = stats["female_count"] or 0
    success = score_percentage(total_correct, total_correct + total_wrong)
    text = (
        "📈 الإحصائيات العامة للأكاديمية\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"👥 إجمالي الطلاب: {total_users}\n"
        f"👦 ذكور: {male} | 👧 إناث: {female}\n"
        f"📝 إجمالي الاختبارات: {total_exams}\n"
        f"✅ إجابات صحيحة: {total_correct}\n"
        f"❌ إجابات خاطئة: {total_wrong}\n"
        f"📊 نسبة النجاح العامة: {success}%\n"
        f"📚 عدد الأسئلة في قاعدة البيانات: {len(QUESTIONS_OFFICIELLES)}\n"
    )
    await callback.message.edit_text(text, reply_markup=back_main_kb())


@router.callback_query(F.data == "admin_gender_stats")
async def admin_gender_stats(callback: CallbackQuery):
    if not is_admin(callback.from_user.username):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    rows = await get_stats_by_gender()
    text = "👥 الإحصائيات حسب الجنس\n━━━━━━━━━━━━━━━━━━━━━━\n"
    if not rows:
        text += "لا توجد بيانات كافية."
    else:
        for row in rows:
            gender_label = "👦 ذكور" if row["gender"] == "male" else "👧 إناث"
            avg = round(row["avg_success"] or 0, 1)
            text += (
                f"\n{gender_label}\n"
                f"  👤 عدد: {row['count']}\n"
                f"  ✅ إجابات صحيحة: {row['total_correct'] or 0}\n"
                f"  📊 متوسط النجاح: {avg}%\n"
            )
    await callback.message.edit_text(text, reply_markup=back_main_kb())


@router.callback_query(F.data == "admin_top_errors")
async def admin_top_errors(callback: CallbackQuery):
    if not is_admin(callback.from_user.username):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    rows  = await get_top_error_questions()
    if not rows:
        await callback.message.edit_text("❌ لا توجد أخطاء مسجلة حتى الآن.", reply_markup=back_main_kb())
        return
    text  = "❌ أكثر الأسئلة خطأً عند الطلاب\n━━━━━━━━━━━━━━━━━━━━━━\n"
    q_map = {q["id"]: q for q in QUESTIONS_OFFICIELLES}
    for i, row in enumerate(rows, 1):
        qid  = row["question_id"]
        q    = q_map.get(qid)
        q_text = q["question"] if q else f"سؤال #{qid}"
        text += f"\n{i}. {q_text}\n   ❌ عدد الأخطاء: {row['error_count']} | 📚 {subject_name(row['subject'])}\n"
    await callback.message.edit_text(text, reply_markup=back_main_kb())


@router.callback_query(F.data == "admin_hard_subjects")
async def admin_hard_subjects(callback: CallbackQuery):
    if not is_admin(callback.from_user.username):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    rows = await get_top_error_questions()
    subject_errors: dict = {}
    for row in rows:
        s = row["subject"]
        subject_errors[s] = subject_errors.get(s, 0) + row["error_count"]
    text = "📚 المواد الأصعب (حسب الأخطاء)\n━━━━━━━━━━━━━━━━━━━━━━\n"
    if not subject_errors:
        text += "لا توجد بيانات بعد."
    else:
        for i, (subj, count) in enumerate(
            sorted(subject_errors.items(), key=lambda x: x[1], reverse=True), 1
        ):
            text += f"{i}. {subject_name(subj)}: {count} خطأ\n"
    await callback.message.edit_text(text, reply_markup=back_main_kb())


@router.callback_query(F.data == "admin_students")
async def admin_students(callback: CallbackQuery):
    if not is_admin(callback.from_user.username):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    users = await get_all_users()
    if not users:
        await callback.message.edit_text("👤 لا يوجد طلاب مسجلون.", reply_markup=back_main_kb())
        return
    text = f"👤 قائمة الطلاب ({len(users)} طالب)\n━━━━━━━━━━━━━━━━━━━━━━\n"
    for i, u in enumerate(users[:15], 1):
        total = (u["correct_answers"] or 0) + (u["wrong_answers"] or 0)
        pct   = score_percentage(u["correct_answers"] or 0, total)
        gicon = "👦" if u["gender"] == "male" else "👧" if u["gender"] == "female" else "👤"
        text += (
            f"\n{i}. {gicon} {u['first_name']}\n"
            f"   📝 اختبارات: {u['exams_count'] or 0} | 📊 نجاح: {pct}%\n"
        )
    if len(users) > 15:
        text += f"\n... و{len(users) - 15} طالب آخر"
    await callback.message.edit_text(text, reply_markup=back_main_kb())


@router.callback_query(F.data == "admin_leaderboard")
async def admin_leaderboard(callback: CallbackQuery):
    if not is_admin(callback.from_user.username):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    rows   = await get_leaderboard(limit=15)
    medals = {1: "🥇", 2: "🥈", 3: "🥉"}
    text   = "🏆 لوحة المتصدرين\n━━━━━━━━━━━━━━━━━━━━━━\n"
    if not rows or all(r["unique_correct"] == 0 for r in rows):
        text += "لا توجد بيانات بعد."
    else:
        for i, r in enumerate(rows, 1):
            medal  = medals.get(i, f"{i}.")
            gender = "👦" if r["gender"] == "male" else "👧" if r["gender"] == "female" else "👤"
            name   = r["first_name"] or "مجهول"
            uname  = f" (@{r['username']})" if r["username"] else ""
            score  = r["unique_correct"]
            text  += f"{medal} {gender} {name}{uname} — {score} / {TOTAL_QUESTIONS}\n"
    await callback.message.edit_text(text, reply_markup=back_main_kb())


@router.callback_query(F.data == "admin_feedback")
async def admin_feedback(callback: CallbackQuery):
    if not is_admin(callback.from_user.username):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    counts = await get_feedback_count_by_type()
    rows   = await get_all_feedback(limit=15)
    type_labels = {
        "problem":     "🚨 مشاكل",
        "improvement": "💡 تحسينات",
        "review":      "⭐ تقييمات",
    }
    summary = "".join(
        f"  {type_labels.get(r['feedback_type'], r['feedback_type'])}: {r['cnt']}\n"
        for r in counts
    ) or "  لا توجد ملاحظات بعد.\n"
    text = (
        "📬 ملاحظات الطلاب\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"{summary}"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
    )
    for r in rows:
        label = type_labels.get(r["feedback_type"], r["feedback_type"])
        name  = r["first_name"] or "مجهول"
        uname = f"@{r['username']}" if r["username"] else ""
        date  = (r["created_at"] or "")[:10]
        text += f"\n{label} — {name} {uname} [{date}]\n{r['content']}\n"
    if len(text) > 4000:
        text = text[:3990] + "\n..."
    await callback.message.edit_text(text, reply_markup=back_main_kb())


# ── Proposals Management ───────────────────────────────────────────────────────

_STATUS_ICONS = {
    "pending":           "⏳",
    "accepted":          "✅",
    "rejected":          "❌",
    "accepted_modified": "✅🔧",
}
_STATUS_LABELS = {
    "pending":           "بانتظار المراجعة",
    "accepted":          "مقبولة",
    "rejected":          "مرفوضة",
    "accepted_modified": "مقبولة مع تعديل",
}


def _proposal_text(p, idx: int = 0, total: int = 1) -> str:
    """Format a proposal for admin review (0-indexed idx)."""
    status    = p["status"]
    icon      = _STATUS_ICONS.get(status, "❓")
    label     = _STATUS_LABELS.get(status, status)
    author    = p["first_name"] or "مجهول"
    if p["username"]:
        author += f" (@{p['username']})"
    star_line = "⭐ <b>مساهمة مميزة</b>\n" if p["is_starred"] else ""
    text = (
        f"📝 اقتراح [{idx + 1}/{total}] — {icon} {label}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"{star_line}"
        f"👤 المقترِح: {author}\n"
        f"📚 المادة: {subject_name(p['subject'])}\n"
        f"📌 الموضوع: {p['topic'] or '—'}\n"
        f"📖 الدرس: {p['lesson'] or '—'}\n"
        f"📅 التاريخ: {(p['created_at'] or '')[:10]}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"❓ <b>السؤال:</b>\n{p['question']}\n\n"
        f"A. {p['choice_a']}\n"
        f"B. {p['choice_b']}\n"
        f"C. {p['choice_c']}\n"
        f"D. {p['choice_d']}\n\n"
        f"✅ الإجابة الصحيحة: <b>{p['correct_answer']}</b>\n"
    )
    if p["admin_feedback"]:
        text += f"\n💬 ملاحظة الإدارة: {p['admin_feedback']}\n"
    if p["rejection_reason"]:
        text += f"\n📝 سبب الرفض: {p['rejection_reason']}\n"
    if status == "accepted_modified" and p["modified_question"]:
        text += (
            f"\n✏️ <b>النسخة المعدّلة:</b>\n{p['modified_question']}\n"
            f"✅ الإجابة الصحيحة المعدّلة: <b>{p['modified_correct_answer']}</b>\n"
        )
    return text


async def _notify_student(bot: Bot, user_id: int, text: str):
    """Silently notify student — ignore if they blocked the bot."""
    try:
        await bot.send_message(user_id, text)
    except Exception:
        pass


async def _show_proposals(callback: CallbackQuery, state: FSMContext, offset: int = 0):
    """Core display helper: show all proposals with pagination (pending first)."""
    if not is_admin(callback.from_user.username):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    await state.clear()
    proposals = await get_all_proposals_admin()
    counts    = await get_proposals_count_by_status()

    pending  = counts.get("pending", 0)
    accepted = counts.get("accepted", 0) + counts.get("accepted_modified", 0)
    rejected = counts.get("rejected", 0)

    if not proposals:
        await callback.message.edit_text(
            "📝 مراجعة الاقتراحات\n"
            "━━━━━━━━━━━━━━━━━━━━━━\n"
            "لم يصل أي اقتراح بعد.",
            reply_markup=back_main_kb()
        )
        return

    total  = len(proposals)
    offset = max(0, min(offset, total - 1))
    p      = proposals[offset]
    status = p["status"]

    text  = _proposal_text(p, idx=offset, total=total)
    text += (
        f"\n━━━━━━━━━━━━━━━━━━━━━━\n"
        f"⏳ معلقة: {pending} | ✅ مقبولة: {accepted} | ❌ مرفوضة: {rejected}"
    )

    if status == "pending":
        kb = admin_proposal_action_kb(p["id"], bool(p["is_starred"]), idx=offset, total=total)
    else:
        kb = admin_proposal_view_kb(p["id"], idx=offset, total=total)

    await callback.message.edit_text(text, reply_markup=kb)


@router.callback_query(F.data == "admin_proposals")
async def admin_proposals(callback: CallbackQuery, state: FSMContext):
    await _show_proposals(callback, state, offset=0)


@router.callback_query(F.data.startswith("admin_prop_nav_"))
async def admin_proposals_nav(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.username):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    try:
        offset = int(callback.data.replace("admin_prop_nav_", ""))
    except ValueError:
        offset = 0
    await _show_proposals(callback, state, offset=offset)


# ── Accept ────────────────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("prop_accept_"))
async def accept_proposal(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.username):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    prop_id = int(callback.data.replace("prop_accept_", ""))
    p = await get_proposal_by_id(prop_id)
    if not p:
        await callback.answer("لم يعد هذا الاقتراح موجوداً.")
        return

    await update_proposal_full(prop_id, status="accepted")
    await log_moderation_action(
        callback.from_user.id, callback.from_user.username or "",
        "accept", "proposal", prop_id, ""
    )
    await _notify_student(
        callback.bot, p["user_id"],
        "🎉 تهانينا!\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"تم قبول سؤالك المقترح في مادة <b>{subject_name(p['subject'])}</b>:\n\n"
        f"❓ {p['question']}\n\n"
        "شكراً على مساهمتك في إثراء بوت الأكاديمية! 🌟"
    )
    await callback.answer("✅ تم قبول الاقتراح وإخطار الطالب!")
    await _show_proposals(callback, state, 0)


# ── Reject with Reason (FSM) ──────────────────────────────────────────────────

@router.callback_query(F.data.startswith("prop_reject_"))
async def reject_proposal_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.username):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    prop_id = int(callback.data.replace("prop_reject_", ""))
    p = await get_proposal_by_id(prop_id)
    if not p:
        await callback.answer("الاقتراح غير موجود.")
        return
    await state.set_state(AdminProposalState.reject_reason)
    await state.update_data(proposal_id=prop_id, user_id=p["user_id"],
                            question=p["question"], subject=p["subject"])

    HINT = (
        "أمثلة على أسباب الرفض:\n"
        "• خطأ في الإجابة الصحيحة\n"
        "• السؤال غير واضح أو مبهم\n"
        "• سؤال مكرر موجود بالفعل\n"
        "• هذا السؤال خارج نطاق المنهج\n"
        "• صياغة غير دقيقة\n"
    )
    await callback.message.edit_text(
        f"❌ رفض الاقتراح #{prop_id}\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "✏️ اكتب سبب الرفض (سيُرسَل للطالب):\n\n"
        f"{HINT}"
        "أو أرسل /skip لرفض بدون سبب."
    )


@router.message(AdminProposalState.reject_reason)
async def reject_proposal_reason(message: Message, state: FSMContext):
    if not is_admin(message.from_user.username):
        return
    data    = await state.get_data()
    prop_id = data["proposal_id"]
    reason  = "" if message.text.strip() == "/skip" else message.text.strip()

    await update_proposal_full(prop_id, status="rejected", rejection_reason=reason)
    await log_moderation_action(
        message.from_user.id, message.from_user.username or "",
        "reject", "proposal", prop_id, reason
    )

    notify_text = (
        "😔 نأسف لإخبارك أنه تم رفض سؤالك المقترح:\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"❓ {data['question']}\n\n"
    )
    if reason:
        notify_text += (
            f"📝 <b>سبب الرفض:</b>\n{reason}\n\n"
            "هذا الملاحظة لمساعدتك على تحسين اقتراحاتك القادمة. "
            "نشجعك على الاستمرار في المساهمة! 💪"
        )
    else:
        notify_text += "نشجعك على مواصلة الاقتراحات — كل محاولة تُحسّن الأخرى! 💪"

    await _notify_student(message.bot, data["user_id"], notify_text)
    await state.clear()
    await message.answer(
        f"✅ تم رفض الاقتراح #{prop_id}"
        + (f" مع إرسال السبب للطالب." if reason else "."),
        reply_markup=admin_menu_kb()
    )


# ── Star & Accept (FSM) ───────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("prop_star_"))
async def star_proposal_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.username):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    prop_id = int(callback.data.replace("prop_star_", ""))
    p = await get_proposal_by_id(prop_id)
    if not p:
        await callback.answer("الاقتراح غير موجود.")
        return

    # Toggle: if already starred → remove star
    if p["is_starred"]:
        await update_proposal_full(prop_id, is_starred=0, admin_feedback="")
        await callback.answer("⭐ تم إلغاء التمييز.")
        await _show_proposals(callback, state, 0)
        return

    await state.set_state(AdminProposalState.star_feedback)
    await state.update_data(proposal_id=prop_id, user_id=p["user_id"],
                            question=p["question"], subject=p["subject"])
    await callback.message.edit_text(
        f"⭐ تمييز السؤال #{prop_id} كمساهمة ممتازة\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "✏️ اكتب ملاحظتك التشجيعية للطالب:\n\n"
        "مثال: «سؤال ممتاز يقيس الفهم العميق للمادة!»\n\n"
        "أو أرسل /skip لقبول بدون ملاحظة."
    )


@router.message(AdminProposalState.star_feedback)
async def star_proposal_feedback(message: Message, state: FSMContext):
    if not is_admin(message.from_user.username):
        return
    data     = await state.get_data()
    prop_id  = data["proposal_id"]
    feedback = "" if message.text.strip() == "/skip" else message.text.strip()

    await update_proposal_full(
        prop_id, status="accepted", is_starred=1, admin_feedback=feedback
    )
    await log_moderation_action(
        message.from_user.id, message.from_user.username or "",
        "star_accept", "proposal", prop_id, feedback
    )

    notify_text = (
        "⭐ تهانينا! سؤالك المقبول نال تمييزاً خاصاً!\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"❓ {data['question']}\n\n"
    )
    if feedback:
        notify_text += f"💬 <b>ملاحظة الإدارة:</b>\n{feedback}\n\n"
    notify_text += "أنت نموذج يُحتذى به في المساهمة التعليمية! 🌟🌟"

    await _notify_student(message.bot, data["user_id"], notify_text)
    await state.clear()
    await message.answer(
        f"⭐ تم تمييز وقبول الاقتراح #{prop_id} وإخطار الطالب.",
        reply_markup=admin_menu_kb()
    )


# ── Edit & Accept (FSM: modify question text then correct answer) ─────────────

@router.callback_query(F.data.startswith("prop_edit_"))
async def edit_proposal_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.username):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    prop_id = int(callback.data.replace("prop_edit_", ""))
    p = await get_proposal_by_id(prop_id)
    if not p:
        await callback.answer("الاقتراح غير موجود.")
        return
    await state.set_state(AdminProposalState.mod_question)
    await state.update_data(
        proposal_id=prop_id,
        user_id=p["user_id"],
        orig_question=p["question"],
        subject=p["subject"],
        choice_a=p["choice_a"], choice_b=p["choice_b"],
        choice_c=p["choice_c"], choice_d=p["choice_d"],
        correct_answer=p["correct_answer"],
    )
    await callback.message.edit_text(
        f"✏️ تعديل وقبول السؤال #{prop_id}\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"<b>السؤال الأصلي:</b>\n{p['question']}\n\n"
        "✏️ أرسل نص السؤال المعدّل:\n"
        "(أو أرسل /keep للاحتفاظ بالنص الأصلي)"
    )


@router.message(AdminProposalState.mod_question)
async def edit_proposal_question(message: Message, state: FSMContext):
    if not is_admin(message.from_user.username):
        return
    data = await state.get_data()
    text = message.text.strip()

    if text == "/keep":
        mod_q = data["orig_question"]
    else:
        mod_q = text

    await state.update_data(mod_question=mod_q)
    await state.set_state(AdminProposalState.mod_correct)

    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    kb = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="A", callback_data="prop_mod_c_A"),
        InlineKeyboardButton(text="B", callback_data="prop_mod_c_B"),
        InlineKeyboardButton(text="C", callback_data="prop_mod_c_C"),
        InlineKeyboardButton(text="D", callback_data="prop_mod_c_D"),
    ]])

    choices_text = (
        f"A. {data['choice_a']}\n"
        f"B. {data['choice_b']}\n"
        f"C. {data['choice_c']}\n"
        f"D. {data['choice_d']}\n"
    )
    await message.answer(
        f"<b>السؤال المعدّل:</b>\n{mod_q}\n\n"
        f"{choices_text}\n"
        "اختر الإجابة الصحيحة:",
        reply_markup=kb
    )


@router.callback_query(F.data.startswith("prop_mod_c_"), AdminProposalState.mod_correct)
async def edit_proposal_correct(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.username):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    letter = callback.data.replace("prop_mod_c_", "")
    await state.update_data(mod_correct=letter)
    await state.set_state(AdminProposalState.mod_feedback)
    await callback.message.edit_text(
        f"✅ الإجابة الصحيحة المختارة: <b>{letter}</b>\n\n"
        "💬 هل تريد إضافة ملاحظة تشجيعية للطالب؟\n"
        "(أرسل النص أو /skip للتخطي)"
    )


@router.message(AdminProposalState.mod_feedback)
async def edit_proposal_feedback(message: Message, state: FSMContext):
    if not is_admin(message.from_user.username):
        return
    data     = await state.get_data()
    prop_id  = data["proposal_id"]
    feedback = "" if message.text.strip() == "/skip" else message.text.strip()
    mod_q    = data["mod_question"]
    mod_c    = data["mod_correct"]

    await update_proposal_full(
        prop_id,
        status="accepted_modified",
        modified_question=mod_q,
        modified_correct_answer=mod_c,
        admin_feedback=feedback,
    )
    await log_moderation_action(
        message.from_user.id, message.from_user.username or "",
        "accept_modified", "proposal", prop_id,
        f"Q: {mod_q[:80]} | Correct: {mod_c}"
    )

    notify_text = (
        "🎉 تهانينا! تم قبول سؤالك المقترح مع بعض التعديلات:\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"❓ <b>النسخة المعدّلة:</b>\n{mod_q}\n\n"
        f"✅ الإجابة الصحيحة: <b>{mod_c}</b>\n"
    )
    if feedback:
        notify_text += f"\n💬 <b>ملاحظة الإدارة:</b>\n{feedback}\n"
    notify_text += "\nشكراً على مساهمتك القيّمة! 🌟"

    await _notify_student(message.bot, data["user_id"], notify_text)
    await state.clear()
    await message.answer(
        f"✅ تم قبول الاقتراح #{prop_id} بتعديل وإخطار الطالب.",
        reply_markup=admin_menu_kb()
    )


# ── Reports (Moderation) ──────────────────────────────────────────────────────

@router.callback_query(F.data == "admin_reports")
async def admin_reports(callback: CallbackQuery):
    if not is_admin(callback.from_user.username):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    reports = await get_pending_reports(limit=20)
    counts  = await get_reports_count()
    pending = counts.get("pending", 0)
    done    = counts.get("reviewed", 0)

    REPORT_TYPES = {
        "err":     "خطأ في المحتوى",
        "wrong":   "إجابة خاطئة",
        "dup":     "سؤال مكرر",
        "unclear": "سؤال غير واضح",
        "other":   "أخرى",
    }
    TARGET_LABELS = {"official": "سؤال رسمي", "proposal": "مساهمة طالب"}

    text = (
        "🚨 مركز الإبلاغات\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"⏳ معلق: {pending} | ✅ تمت مراجعته: {done}\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
    )
    if not reports:
        text += "لا توجد إبلاغات جديدة. 🎉"
    else:
        for r in reports:
            rtype  = REPORT_TYPES.get(r["report_type"], r["report_type"])
            target = TARGET_LABELS.get(r["target"], r["target"])
            name   = r["first_name"] or "مجهول"
            uname  = f"@{r['username']}" if r["username"] else ""
            date   = (r["created_at"] or "")[:10]
            qid    = r["question_id"]
            text  += (
                f"\n🔴 #{r['id']} — {rtype}\n"
                f"   {target} #{qid} | {name} {uname} [{date}]\n"
            )

    await callback.message.edit_text(
        text, reply_markup=admin_reports_list_kb(reports)
    )


@router.callback_query(F.data.startswith("admin_rpt_done_"))
async def admin_report_done(callback: CallbackQuery):
    if not is_admin(callback.from_user.username):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    report_id = int(callback.data.replace("admin_rpt_done_", ""))
    await update_report_status(report_id, "reviewed")
    await log_moderation_action(
        callback.from_user.id, callback.from_user.username or "",
        "review_report", "report", report_id, ""
    )
    await callback.answer("✅ تم وضع علامة «تمت المراجعة» على هذا الإبلاغ.")
    await admin_reports(callback)


# ── Broadcast ─────────────────────────────────────────────────────────────────

@router.callback_query(F.data == "admin_broadcast")
async def admin_broadcast_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.username):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    await state.set_state(BroadcastState.typing)
    user_count = await get_user_count()
    await callback.message.edit_text(
        f"📢 بث رسالة لجميع الطلاب\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"👥 عدد المستلمين: {user_count} طالب\n\n"
        "✏️ اكتب الرسالة التي تريد إرسالها:",
        reply_markup=back_main_kb()
    )


@router.message(BroadcastState.typing)
async def admin_broadcast_preview(message: Message, state: FSMContext):
    if not is_admin(message.from_user.username):
        return
    text = message.text.strip() if message.text else ""
    if not text:
        await message.answer("⚠️ الرجاء كتابة رسالة نصية.")
        return
    if len(text) > 3000:
        await message.answer("⚠️ الرسالة طويلة جداً (الحد الأقصى 3000 حرف).")
        return
    await state.update_data(broadcast_text=text)
    await state.set_state(BroadcastState.confirm)
    await message.answer(
        f"📋 معاينة الرسالة:\n━━━━━━━━━━━━━━━━━━━━━━\n"
        f"{text}\n━━━━━━━━━━━━━━━━━━━━━━\n"
        "هل تؤكد الإرسال لجميع الطلاب؟",
        reply_markup=broadcast_confirm_kb()
    )


@router.callback_query(F.data == "broadcast_confirm")
async def admin_broadcast_send(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.username):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    data = await state.get_data()
    text = data.get("broadcast_text", "")
    if not text:
        await callback.answer("لا توجد رسالة.")
        return
    await state.clear()
    user_ids = await get_all_user_ids()
    bot: Bot = callback.bot
    sent = failed = 0
    await callback.message.edit_text(f"⏳ جاري الإرسال إلى {len(user_ids)} طالب...")
    for uid in user_ids:
        try:
            await bot.send_message(
                uid,
                f"📢 رسالة من أكاديمية الإمام الباجي\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n{text}"
            )
            sent += 1
        except Exception:
            failed += 1
        await asyncio.sleep(0.05)
    await callback.message.edit_text(
        f"✅ اكتمل البث\n━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📨 تم الإرسال: {sent}\n❌ فشل الإرسال: {failed}",
        reply_markup=admin_menu_kb()
    )
