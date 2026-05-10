"""مساهمات الطلبة — Student Contributions Section."""
from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from database import (
    get_user_proposals, get_proposal_by_id,
    get_proposals_subjects_summary, get_proposals_in_course,
    save_report, get_reports_count,
)
from keyboards import (
    contributions_menu_kb, my_proposals_list_kb, my_proposal_detail_kb,
    contrib_subjects_kb, contrib_courses_kb, contrib_proposals_list_kb,
    contrib_proposal_view_kb, report_type_kb, back_main_kb,
    favorites_subjects_kb,
)
from utils import subject_name
from data.data_manager import SUBJECTS, COURSES

router = Router()

# ── Status labels ──────────────────────────────────────────────────────────────

STATUS_ICON = {
    "pending":           "⏳",
    "accepted":          "✅",
    "rejected":          "❌",
    "accepted_modified": "✅🔧",
}
STATUS_LABEL = {
    "pending":           "بانتظار المراجعة",
    "accepted":          "مقبولة ✅",
    "rejected":          "مرفوضة ❌",
    "accepted_modified": "مقبولة مع تعديل ✅🔧",
}

REPORT_LABELS = {
    "err":     "خطأ في المحتوى",
    "wrong":   "الإجابة الصحيحة غير صحيحة",
    "dup":     "سؤال مكرر",
    "unclear": "سؤال غير واضح",
    "other":   "سبب آخر",
}

SUBJECT_EMOJI = {
    "fiqh":    "📗",
    "sira":    "🌙",
    "nahw":    "✍️",
    "tajweed": "🎵",
    "aqeeda":  "☀️",
}
SUBJECT_SHORT = {
    "fiqh":    "الفقه",
    "sira":    "السيرة",
    "nahw":    "النحو",
    "tajweed": "التجويد",
    "aqeeda":  "العقيدة",
}

# ── Entry ─────────────────────────────────────────────────────────────────────

@router.callback_query(F.data == "contrib_menu")
async def contrib_menu(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text(
        "🤝 مساهمات الطلبة\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "هنا مساحة الطلاب للمساهمة في إثراء البوت.\n\n"
        "📋 <b>مساهماتي</b> — أسئلتك التي اقترحتها مع حالتها\n"
        "👥 <b>مساهمات الطلبة</b> — أسئلة الطلاب المقبولة مرتبة بالمواد",
        reply_markup=contributions_menu_kb()
    )


# ── مساهماتي — grouped by subject ────────────────────────────────────────────

@router.callback_query(F.data == "contrib_mine")
async def contrib_mine(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    proposals = await get_user_proposals(callback.from_user.id)

    if not proposals:
        await callback.message.edit_text(
            "📋 مساهماتي\n"
            "━━━━━━━━━━━━━━━━━━━━━━\n"
            "لم تقترح أي سؤال بعد.\n\n"
            "💡 يمكنك اقتراح أسئلة عبر <b>ركن الطالب ← اقترح سؤالاً</b>",
            reply_markup=back_main_kb()
        )
        return

    # Group by subject to show subject picker first
    subjects_with_counts: dict = {}
    for p in proposals:
        subj = p["subject"]
        subjects_with_counts[subj] = subjects_with_counts.get(subj, 0) + 1

    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    keys = [s for s in SUBJECTS.keys() if s in subjects_with_counts]
    rows = []
    for i in range(0, len(keys), 2):
        row = []
        for key in keys[i:i + 2]:
            count = subjects_with_counts[key]
            emoji = SUBJECT_EMOJI.get(key, "📚")
            name  = SUBJECT_SHORT.get(key, key)
            row.append(InlineKeyboardButton(
                text=f"{emoji} {name} ({count})",
                callback_data=f"contrib_mine_subj_{key}"
            ))
        rows.append(row)
    rows.append([InlineKeyboardButton(text="🏠 القائمة الرئيسية", callback_data="back_main")])
    kb = InlineKeyboardMarkup(inline_keyboard=rows)

    await callback.message.edit_text(
        f"📋 مساهماتي ({len(proposals)} سؤال)\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "اختر المادة لعرض اقتراحاتك فيها:",
        reply_markup=kb
    )


@router.callback_query(F.data.startswith("contrib_mine_subj_"))
async def contrib_mine_by_subject(callback: CallbackQuery):
    subject   = callback.data.replace("contrib_mine_subj_", "")
    proposals = await get_user_proposals(callback.from_user.id)
    filtered  = [p for p in proposals if p["subject"] == subject]

    if not filtered:
        await callback.answer("لا توجد مساهمات في هذه المادة.")
        return

    await callback.message.edit_text(
        f"📋 مساهماتي في {subject_name(subject)} ({len(filtered)} سؤال)\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "اضغط على أي سؤال لرؤية تفاصيله وحالته:",
        reply_markup=my_proposals_list_kb(filtered)
    )


@router.callback_query(F.data.startswith("contrib_mine_p_"))
async def contrib_mine_detail(callback: CallbackQuery):
    pid = int(callback.data.replace("contrib_mine_p_", ""))
    p = await get_proposal_by_id(pid)
    if not p:
        await callback.answer("لم يعد هذا الاقتراح متاحاً.")
        return

    status = p["status"]
    icon   = STATUS_ICON.get(status, "❓")
    label  = STATUS_LABEL.get(status, status)
    subj   = subject_name(p["subject"])

    text = (
        f"{icon} <b>حالة الاقتراح: {label}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📚 المادة: {subj}\n"
        f"📖 الموضوع: {p['topic'] or '—'}\n"
        f"📌 الدرس: {p['lesson'] or '—'}\n"
        f"📅 تاريخ الإرسال: {(p['created_at'] or '')[:10]}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"❓ <b>سؤالك الأصلي:</b>\n{p['question']}\n\n"
        f"A. {p['choice_a']}\n"
        f"B. {p['choice_b']}\n"
        f"C. {p['choice_c']}\n"
        f"D. {p['choice_d']}\n"
        f"✅ الإجابة: {p['correct_answer']}\n"
    )

    if status == "accepted_modified":
        mod_q = p["modified_question"] or ""
        mod_a = p["modified_choice_a"] or ""
        mod_b = p["modified_choice_b"] or ""
        mod_c = p["modified_choice_c"] or ""
        mod_d = p["modified_choice_d"] or ""
        mod_correct = p["modified_correct_answer"] or ""
        if mod_q or mod_a or mod_b or mod_c or mod_d:
            text += "━━━━━━━━━━━━━━━━━━━━━━\n"
            text += "✏️ <b>النسخة المعدّلة من الإدارة:</b>\n"
            text += f"{mod_q or p['question']}\n\n"
            if mod_a: text += f"A. {mod_a}\n"
            if mod_b: text += f"B. {mod_b}\n"
            if mod_c: text += f"C. {mod_c}\n"
            if mod_d: text += f"D. {mod_d}\n"
            if mod_correct: text += f"✅ الإجابة: {mod_correct}\n"

    feedback = p["admin_feedback"] or ""
    if feedback:
        text += f"━━━━━━━━━━━━━━━━━━━━━━\n"
        text += f"💬 <b>ملاحظة الإدارة:</b>\n{feedback}\n"

    rejection = p["rejection_reason"] or ""
    if status == "rejected" and rejection:
        text += f"━━━━━━━━━━━━━━━━━━━━━━\n"
        text += f"📝 <b>سبب الرفض:</b>\n{rejection}\n"

    if p["is_starred"]:
        text += "━━━━━━━━━━━━━━━━━━━━━━\n"
        text += "⭐ <b>ممتاز جداً!</b> — ميّزت الإدارة هذا السؤال\n"

    await callback.message.edit_text(text, reply_markup=my_proposal_detail_kb(pid))


# ── مساهمات الطلبة (Browse) ───────────────────────────────────────────────────

@router.callback_query(F.data == "contrib_browse")
async def contrib_browse(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    summary = await get_proposals_subjects_summary()

    if not summary:
        await callback.message.edit_text(
            "👥 مساهمات الطلبة\n"
            "━━━━━━━━━━━━━━━━━━━━━━\n"
            "لا توجد مساهمات مقبولة بعد.\n\n"
            "💡 كن أول من يساهم! اضغط «اقترح سؤالاً» في ركن الطالب.",
            reply_markup=back_main_kb()
        )
        return

    total = sum(sum(c.values()) for c in summary.values())
    await callback.message.edit_text(
        f"👥 مساهمات الطلبة ({total} سؤال مقبول)\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "اختر المادة:",
        reply_markup=contrib_subjects_kb(summary)
    )


@router.callback_query(F.data.startswith("contrib_bs_"))
async def contrib_browse_subject(callback: CallbackQuery):
    subject = callback.data.replace("contrib_bs_", "")
    summary = await get_proposals_subjects_summary()
    subj_data = summary.get(subject, {})

    if not subj_data:
        await callback.answer("لا توجد مساهمات مقبولة لهذه المادة بعد.")
        return

    courses_with_counts = []
    courses_in_subject = [c for c in COURSES if c["subject"] == subject]
    for c in courses_in_subject:
        cn = c["course_number"]
        if cn in subj_data:
            courses_with_counts.append((cn, c["name"], subj_data[cn]))

    total = sum(subj_data.values())
    await callback.message.edit_text(
        f"👥 {subject_name(subject)} ({total} مساهمة مقبولة)\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "اختر الدرس:",
        reply_markup=contrib_courses_kb(subject, courses_with_counts)
    )


@router.callback_query(F.data.startswith("contrib_bc_"))
async def contrib_browse_course(callback: CallbackQuery):
    parts = callback.data.replace("contrib_bc_", "").rsplit("_", 1)
    subject = parts[0]
    cn = int(parts[1])

    proposals = await get_proposals_in_course(subject, cn, accepted_only=True)
    course_info = next((c for c in COURSES if c["course_number"] == cn), None)
    course_name = course_info["name"] if course_info else f"الدرس {cn}"

    if not proposals:
        await callback.answer("لا توجد مساهمات مقبولة لهذا الدرس.")
        return

    await callback.message.edit_text(
        f"📖 {course_name}\n"
        f"({len(proposals)} مساهمة مقبولة)\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "اختر سؤالاً للاطلاع عليه:",
        reply_markup=contrib_proposals_list_kb(proposals, subject, cn)
    )


@router.callback_query(F.data.startswith("contrib_vp_"))
async def contrib_view_proposal(callback: CallbackQuery):
    pid = int(callback.data.replace("contrib_vp_", ""))
    p = await get_proposal_by_id(pid)

    if not p or p["status"] not in ("accepted", "accepted_modified"):
        await callback.answer("هذا السؤال لم يعد متاحاً.")
        return

    subject = p["subject"]
    cn = p["course_number"]
    course_info = next((c for c in COURSES if c["course_number"] == cn), None)
    course_name = course_info["name"] if course_info else ""

    q_text   = p["modified_question"] or p["question"]
    choice_a = p["modified_choice_a"] or p["choice_a"]
    choice_b = p["modified_choice_b"] or p["choice_b"]
    choice_c = p["modified_choice_c"] or p["choice_c"]
    choice_d = p["modified_choice_d"] or p["choice_d"]
    correct  = p["modified_correct_answer"] or p["correct_answer"]

    author = p["first_name"] or "طالب"
    if p["username"]:
        author += f" (@{p['username']})"

    star_line = "⭐ <b>سؤال ممتاز</b> — اختارته الإدارة كمساهمة مميزة\n\n" if p["is_starred"] else ""
    feedback_line = f"💬 <i>{p['admin_feedback']}</i>\n\n" if p["admin_feedback"] else ""

    text = (
        f"{star_line}"
        f"📚 {subject_name(subject)}"
        + (f" — {course_name}" if course_name else "") + "\n"
        f"👤 بقلم: {author}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"{feedback_line}"
        f"❓ <b>{q_text}</b>\n\n"
        f"A. {choice_a}\n"
        f"B. {choice_b}\n"
        f"C. {choice_c}\n"
        f"D. {choice_d}\n\n"
        f"✅ الإجابة الصحيحة: <b>{correct}</b>"
    )

    await callback.message.edit_text(
        text,
        reply_markup=contrib_proposal_view_kb(pid, subject, cn)
    )


# ── نظام الإبلاغ ──────────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("report_q_"))
async def report_quick(callback: CallbackQuery):
    """In-quiz quick report button — redirects straight to type picker."""
    q_id = int(callback.data.replace("report_q_", ""))
    await callback.message.edit_text(
        "🚨 إبلاغ عن سؤال\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "اختر نوع المشكلة:",
        reply_markup=report_type_kb(q_id, "o")
    )


@router.callback_query(F.data.startswith("report_s_"))
async def report_start(callback: CallbackQuery):
    parts = callback.data.replace("report_s_", "").split("_", 1)
    target = parts[0]
    q_id   = int(parts[1])

    target_label = "سؤال رسمي" if target == "o" else "مساهمة طالب"
    await callback.message.edit_text(
        f"🚨 إبلاغ عن {target_label}\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "اختر نوع المشكلة:",
        reply_markup=report_type_kb(q_id, target)
    )


@router.callback_query(F.data.startswith("report_t_"))
async def report_type_selected(callback: CallbackQuery):
    parts = callback.data.replace("report_t_", "").split("_", 2)
    if len(parts) < 3:
        await callback.answer("خطأ في البيانات.")
        return
    rtype  = parts[0]
    target = parts[1]
    q_id   = int(parts[2])

    await save_report(
        user_id=callback.from_user.id,
        username=callback.from_user.username or "",
        first_name=callback.from_user.first_name or "",
        report_type=rtype,
        question_id=q_id,
        target="official" if target == "o" else "proposal",
        notes=""
    )

    label = REPORT_LABELS.get(rtype, rtype)
    await callback.answer(f"✅ تم إرسال الإبلاغ: {label}", show_alert=True)
    await callback.message.edit_text(
        "✅ شكراً على إبلاغك!\n"
        "سيراجع الفريق المشكلة المُبلَّغ عنها في أقرب وقت.",
        reply_markup=back_main_kb()
    )
