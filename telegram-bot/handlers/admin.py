import asyncio
import os
from aiogram import Router, F, Bot
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery
from database import (
    get_global_admin_stats, get_stats_by_gender, get_top_error_questions,
    get_all_users, get_pending_proposals, update_proposal_status, get_user_count,
    get_all_feedback, get_feedback_count_by_type, get_all_user_ids, get_leaderboard
)
from keyboards import admin_menu_kb, back_main_kb, proposal_action_kb, broadcast_confirm_kb
from utils import subject_name, score_percentage, format_date
from data.mock_data import QUESTIONS_OFFICIELLES, SUBJECTS

TOTAL_QUESTIONS = len(QUESTIONS_OFFICIELLES)

router = Router()


class BroadcastState(StatesGroup):
    typing   = State()
    confirm  = State()

ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "Janatlfirdaous").lstrip("@")


def is_admin(username: str) -> bool:
    if not username:
        return False
    return username.lstrip("@").lower() == ADMIN_USERNAME.lower()


@router.message(Command("admin"))
async def cmd_admin(message: Message):
    if not is_admin(message.from_user.username):
        await message.answer("⛔ ليس لديك صلاحية الوصول لهذا الأمر.")
        return
    await message.answer(
        "🧑‍🏫 لوحة الإدارة — أكاديمية الإمام الباجي\n\n"
        "اختر ما تريد:",
        reply_markup=admin_menu_kb()
    )


@router.callback_query(F.data == "admin_panel")
async def admin_panel(callback: CallbackQuery):
    if not is_admin(callback.from_user.username):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    await callback.message.edit_text(
        "🧑‍🏫 لوحة الإدارة — أكاديمية الإمام الباجي\n\nاختر ما تريد:",
        reply_markup=admin_menu_kb()
    )


@router.callback_query(F.data == "admin_stats")
async def admin_stats(callback: CallbackQuery):
    if not is_admin(callback.from_user.username):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return

    stats = await get_global_admin_stats()
    total_users = stats["total_users"] or 0
    total_exams = stats["total_exams"] or 0
    total_correct = stats["total_correct"] or 0
    total_wrong = stats["total_wrong"] or 0
    male = stats["male_count"] or 0
    female = stats["female_count"] or 0
    total_ans = total_correct + total_wrong
    success = score_percentage(total_correct, total_ans)

    text = (
        "📈 الإحصائيات العامة للأكاديمية\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"👥 إجمالي الطلاب: {total_users}\n"
        f"👦 ذكور: {male} | 👧 إناث: {female}\n"
        f"📝 إجمالي الاختبارات: {total_exams}\n"
        f"✅ إجابات صحيحة: {total_correct}\n"
        f"❌ إجابات خاطئة: {total_wrong}\n"
        f"📊 نسبة النجاح العامة: {success}%\n"
        f"📚 عدد الأسئلة في الباز: {len(QUESTIONS_OFFICIELLES)}\n"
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

    rows = await get_top_error_questions()
    if not rows:
        await callback.message.edit_text(
            "❌ لا توجد أخطاء مسجلة حتى الآن.",
            reply_markup=back_main_kb()
        )
        return

    text = "❌ أكثر الأسئلة خطأً عند الطلاب\n━━━━━━━━━━━━━━━━━━━━━━\n"
    q_map = {q["id"]: q for q in QUESTIONS_OFFICIELLES}

    for i, row in enumerate(rows, 1):
        qid = row["question_id"]
        q = q_map.get(qid)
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
        sorted_subjects = sorted(subject_errors.items(), key=lambda x: x[1], reverse=True)
        for i, (subj, count) in enumerate(sorted_subjects, 1):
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
        pct = score_percentage(u["correct_answers"] or 0, total)
        gender_icon = "👦" if u["gender"] == "male" else "👧" if u["gender"] == "female" else "👤"
        text += (
            f"\n{i}. {gender_icon} {u['first_name']}\n"
            f"   📝 اختبارات: {u['exams_count'] or 0} | 📊 نجاح: {pct}%\n"
        )

    if len(users) > 15:
        text += f"\n... و{len(users) - 15} طالب آخر"

    await callback.message.edit_text(text, reply_markup=back_main_kb())


@router.callback_query(F.data == "admin_proposals")
async def admin_proposals(callback: CallbackQuery):
    if not is_admin(callback.from_user.username):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return

    proposals = await get_pending_proposals()
    if not proposals:
        await callback.message.edit_text(
            "📝 لا توجد اقتراحات معلقة.",
            reply_markup=back_main_kb()
        )
        return

    p = proposals[0]
    text = (
        f"📝 اقتراح سؤال (معلق)\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📚 المادة: {subject_name(p['subject'])}\n"
        f"📌 الموضوع: {p['topic']}\n"
        f"📖 الدرس: {p['lesson']}\n\n"
        f"❓ السؤال: {p['question']}\n\n"
        f"A. {p['choice_a']}\n"
        f"B. {p['choice_b']}\n"
        f"C. {p['choice_c']}\n"
        f"D. {p['choice_d']}\n\n"
        f"✅ الإجابة الصحيحة: {p['correct_answer']}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📌 تبقى {len(proposals)} اقتراح معلق"
    )
    await callback.message.edit_text(text, reply_markup=proposal_action_kb(p["id"]))


@router.callback_query(F.data.startswith("prop_accept_"))
async def accept_proposal(callback: CallbackQuery):
    if not is_admin(callback.from_user.username):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return

    prop_id = int(callback.data.replace("prop_accept_", ""))
    await update_proposal_status(prop_id, "accepted")
    await callback.answer("✅ تم قبول الاقتراح!")
    await admin_proposals(callback)


@router.callback_query(F.data.startswith("prop_reject_"))
async def reject_proposal(callback: CallbackQuery):
    if not is_admin(callback.from_user.username):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return

    prop_id = int(callback.data.replace("prop_reject_", ""))
    await update_proposal_status(prop_id, "rejected")
    await callback.answer("❌ تم رفض الاقتراح.")
    await admin_proposals(callback)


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
        f"📋 معاينة الرسالة:\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"{text}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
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
    sent = 0
    failed = 0
    await callback.message.edit_text(
        f"⏳ جاري الإرسال إلى {len(user_ids)} طالب..."
    )
    for uid in user_ids:
        try:
            await bot.send_message(
                uid,
                f"📢 رسالة من أكاديمية الإمام الباجي\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"{text}"
            )
            sent += 1
        except Exception:
            failed += 1
        await asyncio.sleep(0.05)
    await callback.message.edit_text(
        f"✅ اكتمل البث\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📨 تم الإرسال: {sent}\n"
        f"❌ فشل الإرسال: {failed}",
        reply_markup=admin_menu_kb()
    )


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
    rows = await get_all_feedback(limit=15)

    type_labels = {
        "problem":     "🚨 مشاكل",
        "improvement": "💡 تحسينات",
        "review":      "⭐ تقييمات",
    }

    summary = ""
    for row in counts:
        label = type_labels.get(row["feedback_type"], row["feedback_type"])
        summary += f"  {label}: {row['cnt']}\n"

    if not summary:
        summary = "  لا توجد ملاحظات بعد.\n"

    text = (
        "📬 ملاحظات الطلاب\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"{summary}"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
    )

    if not rows:
        text += "لا توجد رسائل حتى الآن."
    else:
        for r in rows:
            label = type_labels.get(r["feedback_type"], r["feedback_type"])
            name = r["first_name"] or "مجهول"
            uname = f"@{r['username']}" if r["username"] else ""
            date = r["created_at"][:10] if r["created_at"] else ""
            text += f"\n{label} — {name} {uname} [{date}]\n{r['content']}\n"

    # Telegram limit: 4096 chars
    if len(text) > 4000:
        text = text[:3990] + "\n..."

    await callback.message.edit_text(text, reply_markup=back_main_kb())
