from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery
from database import get_user, create_user, update_user_gender
from keyboards import gender_kb, main_menu_kb, tutorial_nav_kb

router = Router()

TUTORIAL_PAGES = [
    (
        "📖 دليل استخدام البوت — الصفحة 1 من 3\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "🏛️ مرحباً بك في أكاديمية الإمام الباجي!\n\n"
        "📋 القائمة الرئيسية تحتوي على:\n\n"
        "📝 أبدأ امتحاناً رسمياً\n"
        "   ← دخول مباشر للامتحان الرسمي\n\n"
        "🚀 أبدأ اختباراً عادياً\n"
        "   ← اختبار مع ظهور الإجابات فوراً\n\n"
        "📊 أرى إحصائياتي\n"
        "   ← نتائجك ومستوى تمكنك بكل مادة\n\n"
        "📬 ركن الطالب\n"
        "   ← أسئلة، اقتراحات، ملاحظات"
    ),
    (
        "📖 دليل استخدام البوت — الصفحة 2 من 3\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "🚀 كيف أبدأ اختباراً؟\n\n"
        "1️⃣ اختر المادة\n"
        "   (الفقه / السيرة / النحو / التجويد / العقيدة)\n\n"
        "2️⃣ اختر طريقة التنقل:\n"
        "   📚 حسب الموضوع — اختر ثيمات/مواضيع\n"
        "   🔢 حسب رقم الدرس — درس محدد أو نطاق\n"
        "   📘 المادة كاملاً — كل أسئلة المادة\n\n"
        "3️⃣ اختر عدد الأسئلة (5 / 10 / 20 / الكل)\n\n"
        "4️⃣ اختر نوع الاختبار:\n"
        "   📘 عادي | ⏱️ كرونو | 🎲 عشوائي\n"
        "   ❌ مراجعة أخطاء | 📝 امتحان رسمي"
    ),
    (
        "📖 دليل استخدام البوت — الصفحة 3 من 3\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "📝 الامتحان الرسمي:\n"
        "   لا تظهر الإجابات أثناء الامتحان\n"
        "   ستحصل على نتيجتك في النهاية\n"
        "   يمكنك مراجعة كل سؤال بإجابته بعدها\n\n"
        "⭐ المفضلة والأخطاء:\n"
        "   احفظ أي سؤال بالنجمة ⭐ أثناء الاختبار\n"
        "   أخطاؤك تُسجَّل تلقائياً للمراجعة لاحقاً\n\n"
        "📬 ركن الطالب:\n"
        "   ❓ أسئلة شائعة\n"
        "   ➕ اقترح سؤالاً جديداً\n"
        "   🚨 أبلغ عن مشكلة\n\n"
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
        await message.answer(
            f"أهلاً بعودتك {name}! 🌟\n\n"
            "اختر ما تريد من القائمة أدناه:",
            reply_markup=main_menu_kb()
        )


@router.callback_query(F.data == "gender_male")
async def set_gender_male(callback: CallbackQuery):
    await update_user_gender(callback.from_user.id, "male")
    await callback.message.edit_text(
        "جزاك الله خيراً يا أخي 🌟\n\n"
        "أهلاً بك في أكاديمية الإمام الباجي للعلوم الشرعية!\n"
        "اختر ما تريد من القائمة أدناه:",
        reply_markup=main_menu_kb()
    )


@router.callback_query(F.data == "gender_female")
async def set_gender_female(callback: CallbackQuery):
    await update_user_gender(callback.from_user.id, "female")
    await callback.message.edit_text(
        "جزاكِ الله خيراً يا أختي 🌟\n\n"
        "أهلاً بكِ في أكاديمية الإمام الباجي للعلوم الشرعية!\n"
        "اختاري ما تريدين من القائمة أدناه:",
        reply_markup=main_menu_kb()
    )


@router.callback_query(F.data == "back_main")
async def back_main(callback: CallbackQuery):
    await callback.message.edit_text(
        "🏛️ أكاديمية الإمام الباجي للعلوم الشرعية\n\n"
        "اختر ما تريد من القائمة أدناه:",
        reply_markup=main_menu_kb()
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
