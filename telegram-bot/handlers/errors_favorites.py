from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from database import (
    get_user_errors, get_user_favorites, add_favorite,
    remove_favorite, get_exam_history
)
from keyboards import back_main_kb, favorites_list_kb, favorites_subjects_kb, main_menu_kb, end_exam_kb
from utils import subject_name, format_date
from question_pool import get_merged_pool, SOURCE_BADGE, SOURCE_LABEL

router = Router()


async def _build_q_map() -> dict:
    """Build an id→question dict from the full merged pool (official + proposals)."""
    pool = await get_merged_pool()
    return {q["id"]: q for q in pool}


# ── Erreurs — اختيار المادة أولاً ────────────────────────────────────────────

from aiogram.types import InlineKeyboardMarkup as IKM, InlineKeyboardButton as IKB
from data.data_manager import SUBJECTS as _SUBJECTS

_SUBJ_NUM = {"fiqh": "1", "sira": "2", "nahw": "3", "tajweed": "4", "aqeeda": "5"}
_SUBJ_SHORT = {"fiqh": "الفقه", "sira": "السيرة", "nahw": "النحو", "tajweed": "التجويد", "aqeeda": "العقيدة"}


def _errors_subjects_kb(subjects_with_counts: dict):
    keys = [s for s in _SUBJECTS.keys() if s in subjects_with_counts]
    rows = []
    for i in range(0, len(keys), 2):
        row = []
        for key in keys[i:i + 2]:
            count = subjects_with_counts[key]
            num   = _SUBJ_NUM.get(key, "•")
            name  = _SUBJ_SHORT.get(key, key)
            row.append(IKB(text=f"{num}. {name} ({count})", callback_data=f"err_subj_{key}"))
        rows.append(row)
    rows.append([IKB(text="🏠 القائمة الرئيسية", callback_data="back_main")])
    return IKM(inline_keyboard=rows)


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

    q_map = await _build_q_map()
    subjects_with_counts: dict = {}
    for qid in error_ids:
        q = q_map.get(qid)
        if q:
            subj = q["subject"]
            subjects_with_counts[subj] = subjects_with_counts.get(subj, 0) + 1

    if not subjects_with_counts:
        await callback.message.edit_text(
            "❌ لا توجد أخطاء مسجلة.",
            reply_markup=back_main_kb()
        )
        return

    await callback.message.edit_text(
        f"❌ أخطاؤك المسجلة ({len(error_ids)} سؤال)\n\n"
        "اختر المادة لعرض أخطائها:",
        reply_markup=_errors_subjects_kb(subjects_with_counts)
    )


@router.callback_query(F.data.startswith("err_subj_"))
async def errors_by_subject(callback: CallbackQuery):
    subject   = callback.data.replace("err_subj_", "")
    error_ids = await get_user_errors(callback.from_user.id)
    q_map     = await _build_q_map()

    questions = [q_map[qid] for qid in error_ids if qid in q_map and q_map[qid]["subject"] == subject]

    if not questions:
        await callback.message.edit_text(
            f"❌ لا توجد أخطاء مسجلة في {subject_name(subject)}.",
            reply_markup=back_main_kb()
        )
        return

    text  = f"❌ أخطاؤك في {subject_name(subject)} ({len(questions)} سؤال)\n━━━━━━━━━━━━━━━━━━━━━━\n"
    for i, q in enumerate(questions[:8], 1):
        badge = SOURCE_BADGE.get(q.get("source", "official"), "🏛️")
        text += f"\n{i}. {badge} {q['question'][:70]}{'...' if len(q['question']) > 70 else ''}\n"
    if len(questions) > 8:
        text += f"\n... و{len(questions) - 8} سؤال آخر"
    text += "\n\n💡 راجع أخطاءك عبر «مراجعة الأخطاء» في الاختبارات."

    kb = IKM(inline_keyboard=[
        [IKB(text="↩️ المواد", callback_data="menu_errors")],
        [IKB(text="🏠 القائمة الرئيسية", callback_data="back_main")],
    ])
    await callback.message.edit_text(text, reply_markup=kb)


@router.message(Command("errors"))
async def cmd_errors(message: Message):
    error_ids = await get_user_errors(message.from_user.id)
    if not error_ids:
        await message.answer("❌ لا توجد أخطاء مسجلة.\n\nأخطاؤك ستظهر هنا تلقائياً بعد الاختبارات.")
        return
    await message.answer(f"لديك {len(error_ids)} سؤال خاطئ. ابدأ اختبار 'مراجعة الأخطاء' لمراجعتها.")


# ── المفضلة — اختيار المادة أولاً ────────────────────────────────────────────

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

    q_map = await _build_q_map()
    subjects_with_counts: dict = {}
    for qid in fav_ids:
        q = q_map.get(qid)
        if q:
            subj = q["subject"]
            subjects_with_counts[subj] = subjects_with_counts.get(subj, 0) + 1

    if not subjects_with_counts:
        await callback.message.edit_text(
            "⭐ لا توجد أسئلة في المفضلة.",
            reply_markup=back_main_kb()
        )
        return

    await callback.message.edit_text(
        f"⭐ مفضلتك ({len(fav_ids)} سؤال)\n\nاختر المادة لعرض أسئلتها:",
        reply_markup=favorites_subjects_kb(subjects_with_counts)
    )


@router.callback_query(F.data.startswith("fav_subj_"))
async def favorites_by_subject(callback: CallbackQuery):
    subject = callback.data.replace("fav_subj_", "")
    fav_ids = await get_user_favorites(callback.from_user.id)
    q_map   = await _build_q_map()

    questions = [
        q_map[qid] for qid in fav_ids
        if qid in q_map and q_map[qid]["subject"] == subject
    ]

    if not questions:
        await callback.message.edit_text(
            f"⭐ لا توجد مفضلة في {subject_name(subject)}.",
            reply_markup=back_main_kb()
        )
        return

    await callback.message.edit_text(
        f"⭐ مفضلتك في {subject_name(subject)} ({len(questions)} سؤال)\n\n"
        "اختر سؤالاً لعرضه أو حذفه:",
        reply_markup=favorites_list_kb(questions, back_cb="menu_favorites")
    )


# ── عرض سؤال مفضل ────────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("fav_view_"))
async def view_favorite(callback: CallbackQuery):
    qid   = int(callback.data.replace("fav_view_", ""))
    q_map = await _build_q_map()
    q     = q_map.get(qid)
    if not q:
        await callback.answer("السؤال غير موجود.")
        return

    source      = q.get("source", "official")
    badge       = SOURCE_BADGE.get(source, "🏛️")
    source_line = f"{badge} {SOURCE_LABEL.get(source, '')}\n"
    choices_text = "\n".join([f"  {k}. {v}" for k, v in q["choices"].items()])
    cn_info      = f"📖 الدرس {q['course_number']}\n" if "course_number" in q else ""
    text = (
        f"⭐ سؤال مفضل\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"{source_line}"
        f"{cn_info}"
        f"📚 {subject_name(q['subject'])}\n\n"
        f"❓ {q['question']}\n\n"
        f"{choices_text}\n\n"
        f"✅ الإجابة الصحيحة: {q['correct']}. {q['choices'][q['correct']]}\n"
        f"💡 {q.get('explanation', '')}"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🗑️ حذف من المفضلة", callback_data=f"fav_del_{qid}")],
        [
            InlineKeyboardButton(text="رجوع ▶️",      callback_data=f"fav_subj_{q['subject']}"),
            InlineKeyboardButton(text="🏠 الرئيسية",   callback_data="back_main"),
        ],
    ])
    await callback.message.edit_text(text, reply_markup=kb)


# ── إضافة للمفضلة ─────────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("fav_add_"))
async def add_to_favorites(callback: CallbackQuery):
    qid   = int(callback.data.replace("fav_add_", ""))
    q_map = await _build_q_map()
    q     = q_map.get(qid)
    if not q:
        await callback.answer("السؤال غير موجود.")
        return
    added = await add_favorite(callback.from_user.id, qid, q["subject"])
    if added:
        await callback.answer("⭐ تمت الإضافة للمفضلة!")
    else:
        await callback.answer("السؤال موجود في المفضلة بالفعل.")


# ── حذف من المفضلة ───────────────────────────────────────────────────────────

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
        return

    q_map = await _build_q_map()
    subjects_with_counts: dict = {}
    for fid in fav_ids:
        q = q_map.get(fid)
        if q:
            subj = q["subject"]
            subjects_with_counts[subj] = subjects_with_counts.get(subj, 0) + 1

    await callback.message.edit_text(
        f"⭐ مفضلتك ({len(fav_ids)} سؤال)\n\nاختر المادة لعرض أسئلتها:",
        reply_markup=favorites_subjects_kb(subjects_with_counts)
    )


# ── السجل ─────────────────────────────────────────────────────────────────────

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
        "exam":   "امتحان رسمي",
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
