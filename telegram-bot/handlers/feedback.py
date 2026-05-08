from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from database import save_feedback
from keyboards import student_corner_kb, corner_cancel_kb, main_menu_kb, back_main_kb

router = Router()

FEEDBACK_LABELS = {
    "problem":     "🚨 إبلاغ عن مشكلة",
    "improvement": "💡 اقتراح تحسين",
    "review":      "⭐ تقييم",
}


class FeedbackState(StatesGroup):
    waiting_text = State()


# ── فتح ركن الطالب ────────────────────────────────────────────────────────────

@router.callback_query(F.data == "menu_corner")
async def menu_corner(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text(
        "📬 ركن الطالب\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "هنا يمكنك التواصل مع إدارة الأكاديمية بكل حرية.\n\n"
        "اختر نوع رسالتك:",
        reply_markup=student_corner_kb()
    )


# ── اختيار نوع الملاحظة ───────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("corner_"))
async def corner_type_selected(callback: CallbackQuery, state: FSMContext):
    ftype = callback.data.replace("corner_", "")
    if ftype not in FEEDBACK_LABELS:
        await callback.answer("خيار غير صحيح.")
        return

    label = FEEDBACK_LABELS[ftype]
    await state.set_state(FeedbackState.waiting_text)
    await state.update_data(feedback_type=ftype)

    prompts = {
        "problem":     "صِف المشكلة التي واجهتها بأكبر قدر من التفاصيل:",
        "improvement": "شاركنا اقتراحك لتطوير الأكاديمية:",
        "review":      "اكتب تقييمك وانطباعك عن الأكاديمية:",
    }

    await callback.message.edit_text(
        f"{label}\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"✏️ {prompts[ftype]}\n\n"
        "اكتب رسالتك في الأسفل، أو اضغط على «أتراجع» للإلغاء.",
        reply_markup=corner_cancel_kb()
    )


# ── استقبال نص الملاحظة ───────────────────────────────────────────────────────

@router.message(FeedbackState.waiting_text)
async def receive_feedback_text(message: Message, state: FSMContext):
    text = message.text.strip() if message.text else ""
    if not text:
        await message.answer("⚠️ الرجاء كتابة رسالة نصية.")
        return

    if len(text) > 1000:
        await message.answer("⚠️ الرسالة طويلة جداً (الحد الأقصى 1000 حرف). اختصرها قليلاً.")
        return

    data = await state.get_data()
    ftype = data.get("feedback_type", "review")
    label = FEEDBACK_LABELS.get(ftype, ftype)

    await save_feedback(
        user_id=message.from_user.id,
        first_name=message.from_user.first_name or "",
        username=message.from_user.username or "",
        feedback_type=ftype,
        content=text,
    )

    await state.clear()
    await message.answer(
        f"✅ شكراً لك!\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"تم إرسال رسالتك ({label}) إلى إدارة الأكاديمية.\n"
        "سنأخذها بعين الاعتبار إن شاء الله.",
        reply_markup=back_main_kb()
    )
