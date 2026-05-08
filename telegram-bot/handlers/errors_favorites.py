from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from database import (
    get_user_errors, get_user_favorites, add_favorite,
    remove_favorite, get_exam_history
)
from keyboards import back_main_kb, favorites_list_kb, main_menu_kb, end_exam_kb
from utils import get_question_by_id, subject_name, format_date

router = Router()


@router.callback_query(F.data == "menu_errors")
async def menu_errors(callback: CallbackQuery):
    error_ids = await get_user_errors(callback.from_user.id)
    if not error_ids:
        await callback.message.edit_text(
            "❌ لا توجد أخطاء مسجلة.\n\n"
            "أخطاؤك ستظهر هنا تلقائياً بعد الاختبارات.",
            reply_markup=back_main_kb()
        )
        return

    from data.mock_data import QUESTIONS_OFFICIELLES
    text = f"❌ أخطاؤك المسجلة ({len(error_ids)} سؤال)\n━━━━━━━━━━━━━━━━━━━━━━\n"
    shown = 0
    for q in QUESTIONS_OFFICIELLES:
        if q["id"] in error_ids and shown < 8:
            text += f"\n🔴 {q['question']}\n   📚 {subject_name(q['subject'])}\n"
            shown += 1

    if len(error_ids) > 8:
        text += f"\n... و{len(error_ids) - 8} سؤال آخر"

    text += "\n\n💡 يمكنك مراجعة أخطائك عبر وضع 'مراجعة الأخطاء' في الاختبارات."

    await callback.message.edit_text(text, reply_markup=back_main_kb())


@router.message(Command("errors"))
async def cmd_errors(message: Message):
    error_ids = await get_user_errors(message.from_user.id)
    if not error_ids:
        await message.answer(
            "❌ لا توجد أخطاء مسجلة.\n\nأخطاؤك ستظهر هنا تلقائياً بعد الاختبارات."
        )
        return
    await message.answer(f"لديك {len(error_ids)} سؤال خاطئ. ابدأ اختبار 'مراجعة الأخطاء' لمراجعتها.")


@router.callback_query(F.data == "menu_favorites")
async def menu_favorites(callback: CallbackQuery):
    fav_ids = await get_user_favorites(callback.from_user.id)
    if not fav_ids:
        await callback.message.edit_text(
            "⭐ لا توجد أسئلة في المفضلة.\n\n"
            "يمكنك إضافة أسئلة للمفضلة أثناء الاختبار بالضغط على ⭐",
            reply_markup=back_main_kb()
        )
        return

    await callback.message.edit_text(
        f"⭐ أسئلتك المفضلة ({len(fav_ids)} سؤال)\n\nاختر سؤالاً لعرضه:",
        reply_markup=favorites_list_kb(fav_ids)
    )


@router.callback_query(F.data.startswith("fav_view_"))
async def view_favorite(callback: CallbackQuery):
    qid = int(callback.data.replace("fav_view_", ""))
    q = get_question_by_id(qid)
    if not q:
        await callback.answer("السؤال غير موجود.")
        return

    choices_text = "\n".join([f"  {k}. {v}" for k, v in q["choices"].items()])
    text = (
        f"⭐ سؤال مفضل\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"❓ {q['question']}\n\n"
        f"{choices_text}\n\n"
        f"✅ الإجابة الصحيحة: {q['correct']}. {q['choices'][q['correct']]}\n"
        f"💡 {q.get('explanation', '')}\n"
        f"📚 المادة: {subject_name(q['subject'])}"
    )
    from keyboards import back_main_kb
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🗑️ حذف من المفضلة", callback_data=f"fav_del_{qid}")],
        [InlineKeyboardButton(text="🔙 رجوع للمفضلة", callback_data="menu_favorites")],
        [InlineKeyboardButton(text="🏠 القائمة الرئيسية", callback_data="back_main")],
    ])
    await callback.message.edit_text(text, reply_markup=kb)


@router.callback_query(F.data.startswith("fav_add_"))
async def add_to_favorites(callback: CallbackQuery):
    qid = int(callback.data.replace("fav_add_", ""))
    q = get_question_by_id(qid)
    if not q:
        await callback.answer("السؤال غير موجود.")
        return

    added = await add_favorite(callback.from_user.id, qid, q["subject"])
    if added:
        await callback.answer("⭐ تمت الإضافة للمفضلة!")
    else:
        await callback.answer("السؤال موجود في المفضلة بالفعل.")


@router.callback_query(F.data.startswith("fav_del_"))
async def delete_favorite(callback: CallbackQuery):
    qid = int(callback.data.replace("fav_del_", ""))
    await remove_favorite(callback.from_user.id, qid)
    await callback.answer("🗑️ تم الحذف من المفضلة.")

    fav_ids = await get_user_favorites(callback.from_user.id)
    if not fav_ids:
        await callback.message.edit_text(
            "⭐ المفضلة فارغة الآن.",
            reply_markup=back_main_kb()
        )
    else:
        await callback.message.edit_text(
            f"⭐ أسئلتك المفضلة ({len(fav_ids)} سؤال):",
            reply_markup=favorites_list_kb(fav_ids)
        )


@router.callback_query(F.data == "menu_history")
async def menu_history(callback: CallbackQuery):
    history = await get_exam_history(callback.from_user.id, limit=10)
    if not history:
        await callback.message.edit_text(
            "📜 لا يوجد سجل اختبارات.\n\nابدأ اختبارك الأول!",
            reply_markup=back_main_kb()
        )
        return

    text = "📜 سجل اختباراتك الأخيرة\n━━━━━━━━━━━━━━━━━━━━━━\n"
    mode_names = {
        "normal": "عادي",
        "chrono": "كرونو",
        "random": "عشوائي",
        "errors": "مراجعة أخطاء",
    }
    for i, row in enumerate(history, 1):
        mode_label = mode_names.get(row["mode"], row["mode"])
        text += (
            f"\n{i}. {subject_name(row['subject'])}\n"
            f"   📅 {format_date(row['created_at'])}\n"
            f"   ✅ {row['correct']} | ❌ {row['wrong']} | 📊 {row['score']}%\n"
            f"   🎯 {mode_label} ({row['questions_count']} سؤال)\n"
        )

    await callback.message.edit_text(text, reply_markup=back_main_kb())
