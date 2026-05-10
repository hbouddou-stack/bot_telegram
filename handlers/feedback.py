from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from database import save_feedback, get_user_proposals
from keyboards import (
    student_corner_kb, corner_cancel_kb, back_main_kb,
    faq_menu_kb, faq_back_kb,
)

router = Router()

FEEDBACK_LABELS = {
    "problem":     "🚨 إبلاغ عن مشكلة",
    "improvement": "💡 اقتراح تحسين",
    "review":      "⭐ تقييم",
}

FAQ_ITEMS = {
    "faq_bot": (
        "🤖 كيف يعمل البوت؟",
        "البوت هو منصة تعليمية تفاعلية لأكاديمية الإمام الباجي للعلوم الشرعية.\n\n"
        "• يحتوي على 20 درساً موزعة على 5 مواد شرعية\n"
        "• يقدم 47 سؤالاً رسمياً تم اعتمادها من الأكاديمية\n"
        "• كل التفاعل يكون عبر الأزرار فقط — لا حاجة لكتابة أوامر\n"
        "• يحفظ تقدمك وإحصائياتك وأخطاءك تلقائياً"
    ),
    "faq_exam": (
        "📝 كيف أبدأ اختباراً؟",
        "لبدء اختبار عادي:\n"
        "1️⃣ اضغط «🚀 أبدأ اختباراً عادياً»\n"
        "2️⃣ اختر المادة\n"
        "3️⃣ اختر طريقة التنقل (موضوع / رقم الدرس / المادة كاملاً)\n"
        "4️⃣ اختر عدد الأسئلة\n"
        "5️⃣ اختر نوع الاختبار وابدأ!\n\n"
        "لبدء امتحان رسمي مباشرة:\n"
        "اضغط «📝 أبدأ امتحاناً رسمياً» من القائمة الرئيسية"
    ),
    "faq_subjects": (
        "📚 المواد والدروس المتاحة",
        "المواد الخمس المتاحة:\n\n"
        "📗 الفقه — 7 دروس (الدروس 1 إلى 7)\n"
        "🌙 السيرة النبوية — 5 دروس (الدروس 8 إلى 12)\n"
        "✍️ النحو — 3 دروس (الدروس 13 إلى 15)\n"
        "🎵 التجويد — 3 دروس (الدروس 16 إلى 18)\n"
        "☀️ التوحيد والعقيدة — 2 دروس (الدروس 19 و 20)\n\n"
        "إجمالي: 20 درساً — 47 سؤالاً رسمياً"
    ),
    "faq_official": (
        "🏆 ما وضع الامتحان الرسمي؟",
        "الامتحان الرسمي يختلف عن الاختبار العادي:\n\n"
        "• لا تظهر الإجابات الصحيحة أثناء الامتحان\n"
        "• تنتقل من سؤال لآخر مع تسجيل كل إجابة\n"
        "• عند الانتهاء تظهر نتيجتك الكاملة مع التقدير\n"
        "• يمكنك بعدها مراجعة كل سؤال بإجابته الصحيحة\n\n"
        "للوصول المباشر: اضغط «📝 أبدأ امتحاناً رسمياً» من القائمة الرئيسية"
    ),
    "faq_stats": (
        "📊 الإحصائيات والمفضلة",
        "📊 الإحصائيات:\n"
        "• إحصائياتك العامة (عدد الاختبارات، النسبة، آخر نشاط)\n"
        "• مستوى تمكنك في كل مادة\n"
        "• تحليل نقاط ضعفك ومواطن قوتك\n"
        "• أصعب الأسئلة عليك\n\n"
        "⭐ المفضلة:\n"
        "• احفظ أي سؤال أثناء الاختبار بضغط زر النجمة ⭐\n"
        "• راجع مفضلتك في أي وقت من القائمة الرئيسية\n\n"
        "❌ الأخطاء:\n"
        "• يتم تسجيل أخطائك تلقائياً للمراجعة لاحقاً"
    ),
    "faq_tech": (
        "🔧 مشاكل تقنية",
        "إذا واجهتك مشكلة:\n\n"
        "• اضغط /start لإعادة تشغيل البوت\n"
        "• إذا توقف الاختبار: انتظر لحظة ثم اضغط /start\n"
        "• الإحصائيات والسجلات محفوظة ولا تُفقد\n"
        "• إذا استمرت المشكلة: استخدم زر «🚨 أُبلّغ عن مشكلة» هنا في ركن الطالب\n\n"
        "سنتواصل معك في أقرب وقت إن شاء الله"
    ),
}


class FeedbackState(StatesGroup):
    waiting_text = State()


# ── فتح ركن الطالب ────────────────────────────────────────────────────────────

STATUS_ICONS  = {"pending": "⏳", "accepted": "✅", "rejected": "❌"}
STATUS_LABELS = {"pending": "بانتظار المراجعة", "accepted": "مقبول ✅", "rejected": "مرفوض ❌"}


@router.callback_query(F.data == "menu_corner")
async def menu_corner(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text(
        "📬 ركن التفاعل\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "هنا يمكنك التواصل مع إدارة الأكاديمية بكل حرية.\n\n"
        "اختر ما تريد:",
        reply_markup=student_corner_kb()
    )


# ── الأسئلة الشائعة (FAQ) ────────────────────────────────────────────────────

@router.callback_query(F.data == "corner_faq")
async def corner_faq(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text(
        "❓ الأسئلة الشائعة\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "اختر الموضوع الذي تريد معرفة المزيد عنه:",
        reply_markup=faq_menu_kb()
    )


@router.callback_query(F.data.startswith("faq_"))
async def faq_answer(callback: CallbackQuery):
    key  = callback.data
    item = FAQ_ITEMS.get(key)
    if not item:
        await callback.answer("هذا الموضوع غير متوفر حالياً.")
        return
    title, answer = item
    await callback.message.edit_text(
        f"{title}\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"{answer}",
        reply_markup=faq_back_kb()
    )


# ── اقتراحاتي ────────────────────────────────────────────────────────────────

@router.callback_query(F.data == "corner_my_proposals")
async def corner_my_proposals(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    proposals = await get_user_proposals(callback.from_user.id)

    if not proposals:
        await callback.message.edit_text(
            "📋 لم تقترح أي سؤال بعد.\n\n"
            "💡 يمكنك اقتراح أسئلة جديدة من ركن الطالب — سيتمّ مراجعتها من قِبل الإدارة.",
            reply_markup=back_main_kb()
        )
        return

    text = f"📋 اقتراحاتك ({len(proposals)} سؤال)\n━━━━━━━━━━━━━━━━━━━━━━\n"
    for i, p in enumerate(proposals[:10], 1):
        status = p["status"]
        icon   = STATUS_ICONS.get(status, "❓")
        label  = STATUS_LABELS.get(status, status)
        q_text = p["question"][:60] + ("..." if len(p["question"]) > 60 else "")
        text  += f"\n{i}. {q_text}\n   {icon} {label}\n"

    if len(proposals) > 10:
        text += f"\n... و{len(proposals) - 10} اقتراح آخر"

    await callback.message.edit_text(text, reply_markup=back_main_kb())


# ── اختيار نوع الملاحظة ──────────────────────────────────────────────────────

@router.callback_query(F.data.in_({"corner_problem", "corner_improvement", "corner_review"}))
async def corner_type_selected(callback: CallbackQuery, state: FSMContext):
    ftype = callback.data.replace("corner_", "")
    label = FEEDBACK_LABELS[ftype]

    prompts = {
        "problem":     "صِف المشكلة التي واجهتها بأكبر قدر من التفاصيل:",
        "improvement": "شاركنا اقتراحك لتطوير الأكاديمية:",
        "review":      "اكتب تقييمك وانطباعك عن الأكاديمية:",
    }

    await state.set_state(FeedbackState.waiting_text)
    await state.update_data(feedback_type=ftype)
    await callback.message.edit_text(
        f"{label}\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"✏️ {prompts[ftype]}\n\n"
        "اكتب رسالتك في الأسفل، أو اضغط «أتراجع» للإلغاء.",
        reply_markup=corner_cancel_kb()
    )


# ── استقبال نص الملاحظة ──────────────────────────────────────────────────────

@router.message(FeedbackState.waiting_text)
async def receive_feedback_text(message: Message, state: FSMContext):
    text = message.text.strip() if message.text else ""
    if not text:
        await message.answer("⚠️ الرجاء كتابة رسالة نصية.")
        return
    if len(text) > 1000:
        await message.answer("⚠️ الرسالة طويلة جداً (الحد الأقصى 1000 حرف). اختصرها قليلاً.")
        return

    data  = await state.get_data()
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
