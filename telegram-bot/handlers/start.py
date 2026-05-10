from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery
from database import get_user, create_user, update_user_gender
from keyboards import gender_kb, main_menu_kb, tutorial_nav_kb
import auth

router = Router()

TUTORIAL_PAGES = [
    (
        "📖 دليل استخدام البوت — الصفحة 1 من 3\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "🏛️ مرحباً بك في أكاديمية الإمام الباجي!\n\n"
        "📋 القائمة الرئيسية تحتوي على:\n\n"
        "📝 امتحان تجريبي\n"
        "   ← دخول مباشر للامتحان — الإجابات تظهر في النهاية\n\n"
        "🚀 تمارين تدريبية\n"
        "   ← الإجابة الصحيحة تظهر فوراً بعد كل سؤال\n\n"
        "📊 إحصائياتي\n"
        "   ← نتائجك ومستوى تمكنك بكل مادة\n\n"
        "📬 ركن التفاعل\n"
        "   ← أسئلة شائعة، اقتراحات، ملاحظات"
    ),
    (
        "📖 دليل استخدام البوت — الصفحة 2 من 3\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "🚀 كيف أبدأ تمريناً تدريبياً؟\n\n"
        "1️⃣ اختر المادة\n"
        "   1.الفقه / 2.السيرة / 3.النحو / 4.التجويد / 5.العقيدة\n\n"
        "2️⃣ اختر طريقة التنقل:\n"
        "   📚 حسب الموضوع — اختر مواضيع\n"
        "   🔢 حسب رقم الدرس — درس محدد أو نطاق\n"
        "   📘 الفصل الثاني كاملاً — كل أسئلة المادة\n\n"
        "3️⃣ اختر عدد الأسئلة (5 / 10 / 20 / الكل)\n\n"
        "4️⃣ اختر نوع الاختبار:\n"
        "   📘 تمارين تدريبية | ⏱️ التحدي بالتوقيت\n"
        "   ❌ مراجعة الأخطاء | 📝 امتحان تجريبي"
    ),
    (
        "📖 دليل استخدام البوت — الصفحة 3 من 3\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "📝 الامتحان التجريبي:\n"
        "   لا تظهر الإجابات أثناء الامتحان\n"
        "   يمكنك التنقل بين الأسئلة بحرية\n"
        "   ستحصل على نتيجتك في النهاية مع مراجعة كاملة\n\n"
        "⭐ أسئلتي المفضلة والأخطاء:\n"
        "   أضف أي سؤال للمفضلة أثناء الاختبار ⭐\n"
        "   أخطاؤك تُسجَّل تلقائياً — راجعها حسب المادة\n\n"
        "📬 ركن التفاعل:\n"
        "   ❓ أسئلة شائعة\n"
        "   ➕ اقترح سؤالاً جديداً للأكاديمية\n"
        "   🚨 أبلغ عن مشكلة في سؤال\n\n"
        "بالتوفيق في رحلتك العلمية! 🌟"
    ),
]


@router.message(CommandStart())
async def cmd_start(message: Message):
    user = await get_user(message.from_user.id)
    if not user:
        await create_user(
            message.from_user.id,
            message.from_user.first_name,
            message.from_user.username
        )
        await message.answer(
            "مرحباً بك في أكاديمية الإمام الباجي للعلوم الشرعية 👋\n\n"
            "نحن سعداء بانضمامك إلينا في رحلة طلب العلم الشرعي 📚\n\n"
            "هل أنت أخ أم أخت؟ 👇",
            reply_markup=gender_kb()
        )
    else:
        name = message.from_user.first_name
        is_admin = await auth.is_any_admin(message.from_user.id)
        await message.answer(
            f"أهلاً بعودتك {name}! 🌟\n\n"
            "اختر ما تريد من القائمة أدناه:",
            reply_markup=main_menu_kb(is_admin)
        )


@router.callback_query(F.data == "gender_male")
async def set_gender_male(callback: CallbackQuery):
    await update_user_gender(callback.from_user.id, "male")
    is_admin = await auth.is_any_admin(callback.from_user.id)
    await callback.message.edit_text(
        "جزاك الله خيراً يا أخي 🌟\n\n"
        "أهلاً بك في أكاديمية الإمام الباجي للعلوم الشرعية!\n"
        "اختر ما تريد من القائمة أدناه:",
        reply_markup=main_menu_kb(is_admin)
    )


@router.callback_query(F.data == "gender_female")
async def set_gender_female(callback: CallbackQuery):
    await update_user_gender(callback.from_user.id, "female")
    is_admin = await auth.is_any_admin(callback.from_user.id)
    await callback.message.edit_text(
        "جزاكِ الله خيراً يا أختي 🌟\n\n"
        "أهلاً بكِ في أكاديمية الإمام الباجي للعلوم الشرعية!\n"
        "اختاري ما تريدين من القائمة أدناه:",
        reply_markup=main_menu_kb(is_admin)
    )


@router.callback_query(F.data == "back_main")
async def back_main(callback: CallbackQuery):
    is_admin = await auth.is_any_admin(callback.from_user.id)
    # Visual indicator when returning from admin mode
    if is_admin:
        await callback.answer("👤 لقد عدت إلى وضع المستخدم", show_alert=False)
    await callback.message.edit_text(
        "🏛️ أكاديمية الإمام الباجي للعلوم الشرعية\n\n"
        "اختر ما تريد من القائمة أدناه:",
        reply_markup=main_menu_kb(is_admin)
    )


# ── الدرس التوجيهي ────────────────────────────────────────────────────────────

@router.callback_query(F.data == "menu_tutorial")
async def menu_tutorial(callback: CallbackQuery):
    await callback.message.edit_text(
        TUTORIAL_PAGES[0],
        reply_markup=tutorial_nav_kb(1)
    )


@router.callback_query(F.data.startswith("tutorial_p"))
async def tutorial_page(callback: CallbackQuery):
    page = int(callback.data.replace("tutorial_p", ""))
    if page < 1 or page > len(TUTORIAL_PAGES):
        await callback.answer()
        return
    await callback.message.edit_text(
        TUTORIAL_PAGES[page - 1],
        reply_markup=tutorial_nav_kb(page)
    )
