from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from database import (
    get_user, get_stats_by_subject, get_exam_history,
    get_user_errors, get_top_error_questions,
    get_leaderboard, get_unique_correct_count
)
from keyboards import stats_menu_kb, back_stats_kb, back_main_kb
from utils import score_percentage, mastery_emoji, subject_name, format_date
from data.mock_data import QUESTIONS_OFFICIELLES, SUBJECTS

TOTAL_QUESTIONS = len(QUESTIONS_OFFICIELLES)

router = Router()


@router.message(Command("stats"))
async def cmd_stats(message: Message):
    await message.answer(
        "📊 إحصائياتك في أكاديمية الإمام الباجي\n\nاختر نوع الإحصائيات:",
        reply_markup=stats_menu_kb()
    )


@router.callback_query(F.data == "menu_stats")
async def menu_stats(callback: CallbackQuery):
    await callback.message.edit_text(
        "📊 إحصائياتك في أكاديمية الإمام الباجي\n\nاختر نوع الإحصائيات:",
        reply_markup=stats_menu_kb()
    )


@router.callback_query(F.data == "stats_general")
async def stats_general(callback: CallbackQuery):
    user = await get_user(callback.from_user.id)
    if not user:
        await callback.answer("لم يتم العثور على بياناتك.")
        return

    total_answers = (user["correct_answers"] or 0) + (user["wrong_answers"] or 0)
    success_rate = score_percentage(user["correct_answers"] or 0, total_answers)

    text = (
        "📈 الإحصائيات العامة\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📝 عدد الاختبارات: {user['exams_count'] or 0}\n"
        f"❓ إجمالي الأسئلة: {total_answers}\n"
        f"✅ الإجابات الصحيحة: {user['correct_answers'] or 0}\n"
        f"❌ الإجابات الخاطئة: {user['wrong_answers'] or 0}\n"
        f"📊 نسبة النجاح: {success_rate}%\n"
        f"🕐 آخر نشاط: {format_date(user['last_active'])}\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
    )

    if success_rate >= 80:
        text += "🌟 أداء ممتاز، أكمل هكذا!"
    elif success_rate >= 60:
        text += "📈 أداء جيد، واصل التحسن!"
    elif success_rate > 0:
        text += "💪 لا تيأس، الاستمرار هو المفتاح!"
    else:
        text += "🚀 ابدأ اختبارك الأول الآن!"

    await callback.message.edit_text(text, reply_markup=back_stats_kb())


@router.callback_query(F.data == "stats_mastery")
async def stats_mastery(callback: CallbackQuery):
    subject_stats = await get_stats_by_subject(callback.from_user.id)

    if not subject_stats:
        await callback.message.edit_text(
            "📚 لم تكمل أي اختبار بعد.\n\nابدأ اختباراً لترى مستوى تمكنك!",
            reply_markup=back_stats_kb()
        )
        return

    text = "📚 مستوى التمكن حسب المادة\n━━━━━━━━━━━━━━━━━━━━━━\n"
    stats_map = {row["subject"]: row for row in subject_stats}

    for key in SUBJECTS:
        name = subject_name(key)
        if key in stats_map:
            row = stats_map[key]
            total = (row["total_correct"] or 0) + (row["total_wrong"] or 0)
            pct = score_percentage(row["total_correct"] or 0, total)
            emoji = mastery_emoji(pct)
            text += f"{emoji} {name}: {pct}% ({row['exams']} اختبار)\n"
        else:
            text += f"❓ {name}: لم تُختبر بعد\n"

    await callback.message.edit_text(text, reply_markup=back_stats_kb())


@router.callback_query(F.data == "stats_analysis")
async def stats_analysis(callback: CallbackQuery):
    subject_stats = await get_stats_by_subject(callback.from_user.id)

    if not subject_stats:
        await callback.message.edit_text(
            "⚠️ لا توجد بيانات كافية للتحليل.\n\nأكمل بعض الاختبارات أولاً!",
            reply_markup=back_stats_kb()
        )
        return

    weak = []
    strong = []
    for row in subject_stats:
        total = (row["total_correct"] or 0) + (row["total_wrong"] or 0)
        if total == 0:
            continue
        pct = score_percentage(row["total_correct"] or 0, total)
        name = subject_name(row["subject"])
        if pct < 60:
            weak.append((name, pct))
        elif pct >= 80:
            strong.append((name, pct))

    text = "⚠️ التحليل التربوي\n━━━━━━━━━━━━━━━━━━━━━━\n"

    if strong:
        text += "\n🌟 مواد متميزة:\n"
        for name, pct in strong:
            text += f"  ✅ {name}: {pct}%\n"

    if weak:
        text += "\n⚠️ مواد تحتاج تحسيناً:\n"
        for name, pct in weak:
            text += f"  ❌ {name}: {pct}%\n"
        text += "\n💡 نصيحة: ركز على المواد الضعيفة وراجع دروسها!"
    else:
        text += "\n💪 لا توجد مواد ضعيفة، أداؤك متوازن!"

    await callback.message.edit_text(text, reply_markup=back_stats_kb())


@router.callback_query(F.data == "stats_hard")
async def stats_hard_questions(callback: CallbackQuery):
    error_qids = await get_user_errors(callback.from_user.id)

    if not error_qids:
        await callback.message.edit_text(
            "❌ لا توجد أسئلة خاطئة مسجلة.\n\nابدأ اختباراً لتتبع أخطائك!",
            reply_markup=back_stats_kb()
        )
        return

    from data.mock_data import QUESTIONS_OFFICIELLES
    text = "❌ أصعب الأسئلة عليك\n━━━━━━━━━━━━━━━━━━━━━━\n"
    shown = 0
    for q in QUESTIONS_OFFICIELLES:
        if q["id"] in error_qids and shown < 5:
            text += f"\n❓ {q['question']}\n"
            text += f"   📚 المادة: {subject_name(q['subject'])}\n"
            shown += 1

    if shown == 0:
        text += "لا توجد أسئلة متاحة."

    await callback.message.edit_text(text, reply_markup=back_stats_kb())


@router.callback_query(F.data == "stats_by_subject")
async def stats_by_subject_menu(callback: CallbackQuery):
    subject_stats = await get_stats_by_subject(callback.from_user.id)

    if not subject_stats:
        await callback.message.edit_text(
            "📊 لا توجد بيانات بعد.\n\nأكمل اختباراً لترى إحصائياتك!",
            reply_markup=back_stats_kb()
        )
        return

    text = "📊 الإحصائيات حسب المادة\n━━━━━━━━━━━━━━━━━━━━━━\n"
    for row in subject_stats:
        name = subject_name(row["subject"])
        total = (row["total_correct"] or 0) + (row["total_wrong"] or 0)
        pct = score_percentage(row["total_correct"] or 0, total)
        emoji = mastery_emoji(pct)
        text += (
            f"\n{emoji} {name}\n"
            f"  📝 اختبارات: {row['exams']}\n"
            f"  ✅ صح: {row['total_correct'] or 0} | ❌ خطأ: {row['total_wrong'] or 0}\n"
            f"  📊 نسبة النجاح: {pct}%\n"
        )

    await callback.message.edit_text(text, reply_markup=back_stats_kb())


@router.callback_query(F.data == "menu_leaderboard")
async def menu_leaderboard(callback: CallbackQuery):
    user_id  = callback.from_user.id
    rows     = await get_leaderboard(limit=10)
    my_count = await get_unique_correct_count(user_id)

    medals = {1: "🥇", 2: "🥈", 3: "🥉"}
    text = (
        "🏆 لوحة المتصدرين\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "الترتيب حسب عدد الإجابات الصحيحة الفريدة\n"
        "(كل سؤال يُحسب مرة واحدة فقط)\n\n"
    )

    if not rows or all(r["unique_correct"] == 0 for r in rows):
        text += "لا توجد بيانات بعد. ابدأ اختبارك الأول! 🚀"
    else:
        for i, r in enumerate(rows, 1):
            medal  = medals.get(i, f"{i}.")
            name   = r["first_name"] or "مجهول"
            score  = r["unique_correct"]
            marker = " ◄ أنت" if r["telegram_id"] == user_id else ""
            text  += f"{medal} {name} — {score} / {TOTAL_QUESTIONS}{marker}\n"

    text += f"\n━━━━━━━━━━━━━━━━━━━━━━\n"
    text += f"📊 نتيجتك: {my_count} / {TOTAL_QUESTIONS} إجابة صحيحة"

    await callback.message.edit_text(text, reply_markup=back_stats_kb())
