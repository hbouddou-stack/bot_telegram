"""
نظام الأسئلة الشائعة (FAQ)
"""
from aiogram import Router, F
from aiogram.types import CallbackQuery
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from keyboards import main_menu_kb

router = Router()

FAQ_ITEMS = [
    {
        "title": "🤔 كيف أستخدم البوت؟",
        "answer": (
            "📖 <b>دليل الاستخدام السريع:</b>\n\n"
            "1️⃣ اختر نوع الاختبار:\n"
            "   • <b>امتحان تجريبي</b>: تعرف النتائج في النهاية فقط\n"
            "   • <b>تمارين تدريبية</b>: اعرف النتيجة فوراً بعد كل سؤال\n\n"
            "2️⃣ اختر المادة ثم الدرس\n"
            "3️⃣ أجب عن الأسئلة\n"
            "4️⃣ شاهد نتائجك وإحصائياتك\n\n"
            "💡 يمكنك حفظ أسئلتك المفضلة ومراجعة أخطاؤك"
        )
    },
    {
        "title": "📊 كيف أعرف إحصائياتي؟",
        "answer": (
            "📈 <b>الإحصائيات توضح:</b>\n\n"
            "✓ عدد الاختبارات التي أجريتها\n"
            "✓ نسبة الإجابات الصحيحة\n"
            "✓ المواد الصعبة بالنسبة لك\n"
            "✓ الأسئلة التي أخطأت بها أكثر\n"
            "✓ مستوى تمكنك من كل مادة\n\n"
            "اضغط على <b>📊 إحصائياتي</b> من القائمة الرئيسية"
        )
    },
    {
        "title": "⭐ كيف أحفظ أسئلتي المفضلة؟",
        "answer": (
            "💾 <b>حفظ الأسئلة المفضلة:</b>\n\n"
            "أثناء الإجابة على سؤال:\n"
            "اضغط على 💛 <b>حفظ</b>\n\n"
            "لمراجعتها لاحقاً:\n"
            "اضغط على <b>⭐ أسئلتي المفضلة</b> من القائمة\n\n"
            "يمكنك حفظ عدد غير محدود من الأسئلة"
        )
    },
    {
        "title": "❌ كيف أراجع أخطائي؟",
        "answer": (
            "🔍 <b>مراجعة الأخطاء:</b>\n\n"
            "اضغط على <b>❌ أخطائي</b> من القائمة\n\n"
            "ستظهر جميع الأسئلة التي أجبت عليها بشكل خاطئ\n"
            "مع توضيح الإجابة الصحيحة\n"
            "والإجابة التي اخترتها\n\n"
            "نصيحة: راجع هذه الأسئلة بانتظام! 📚"
        )
    },
    {
        "title": "🏆 كيف يعمل الترتيب (التصنيف)؟",
        "answer": (
            "🥇 <b>نظام الترتيب:</b>\n\n"
            "<b>ترتيب الإجابات الصحيحة:</b>\n"
            "يتم ترتيبك حسب عدد الإجابات الصحيحة التي أجبت عليها\n\n"
            "<b>ترتيب الدعاية (التفاعل):</b>\n"
            "يعتمد على مساهماتك المقبولة من الإدارة\n"
            "✅ = تصويت عادي\n"
            "⭐ = تصويت ذهبي (أهمية أكبر)\n\n"
            "اضغط على <b>🏆 الترتيب</b> لمشاهدة الترتيب"
        )
    },
    {
        "title": "💡 هل يمكنني المساهمة بأسئلة؟",
        "answer": (
            "🤝 <b>نعم! يمكنك المساهمة!</b>\n\n"
            "اضغط على <b>🤝 مساهمات الطلبة</b>\n\n"
            "<b>ما المطلوب:</b>\n"
            "• رقم الدرس (إجباري)\n"
            "• المادة (إجباري)\n"
            "• السؤال والخيارات الأربعة\n"
            "• الإجابة الصحيحة\n\n"
            "✅ إذا تمت الموافقة عليها، تُضاف للبوت\n"
            "⭐ أسئلة مميزة تحصل على تصويت ذهبي!"
        )
    },
    {
        "title": "⚙️ كيف يختلف الامتحان عن التمارين؟",
        "answer": (
            "📝 <b>الفرق بين الوضعين:</b>\n\n"
            "<b>امتحان تجريبي 📝:</b>\n"
            "• لا ترى الإجابات الصحيحة إلا في النهاية\n"
            "• اختبر معارفك الحقيقية\n"
            "• النتيجة النهائية فقط\n\n"
            "<b>تمارين تدريبية 🚀:</b>\n"
            "• تعرف الإجابة فوراً بعد كل سؤال\n"
            "• تعلم مباشرة من أخطاؤك\n"
            "• الأفضل للدراسة والتحضير"
        )
    },
    {
        "title": "🆘 هناك مشكلة في السؤال، كيف أبلغ؟",
        "answer": (
            "📢 <b>تقارير المشاكل:</b>\n\n"
            "إذا وجدت خطأ في سؤال أو خيار:\n"
            "اضغط على <b>📢 بلّغ عن مشكلة</b> أثناء الامتحان\n\n"
            "<b>يمكنك الإبلاغ عن:</b>\n"
            "• خطأ في صيغة السؤال\n"
            "• خطأ في الخيارات\n"
            "• الإجابة الصحيحة غير صحيحة\n"
            "• خطأ إملائي أو لغوي\n\n"
            "شكراً لمساهمتك في تحسين البوت! 🙏"
        )
    },
]

FAQ_TEXT = "<b>❓ الأسئلة الشائعة</b>\n━━━━━━━━━━━━━━━━━━━━━━\n\n"
FAQ_TEXT += "اختر سؤالاً من الأسئلة الشائعة:\n"


@router.callback_query(F.data == "corner_faq")
async def show_faq_menu(query: CallbackQuery):
    """عرض قائمة الأسئلة الشائعة"""
    
    rows = []
    for i, item in enumerate(FAQ_ITEMS):
        rows.append([InlineKeyboardButton(
            text=item["title"],
            callback_data=f"faq_item_{i}"
        )])
    rows.append([InlineKeyboardButton(text="رجوع ▶️", callback_data="back_main")])
    
    await query.edit_message_text(
        FAQ_TEXT,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
        parse_mode="HTML"
    )


@router.callback_query(F.data.startswith("faq_item_"))
async def show_faq_item(query: CallbackQuery):
    """عرض إجابة السؤال"""
    idx = int(query.data.split("_")[2])
    item = FAQ_ITEMS[idx]
    
    rows = [
        [InlineKeyboardButton(text="◀️ سابق", callback_data=f"faq_item_{idx-1}")]
        if idx > 0 else [InlineKeyboardButton(text="⬜", callback_data="noop")],
        
        [InlineKeyboardButton(text="الرجوع للقائمة", callback_data="corner_faq")],
        
        [InlineKeyboardButton(text="التالي ▶️", callback_data=f"faq_item_{idx+1}")]
        if idx < len(FAQ_ITEMS) - 1 else [InlineKeyboardButton(text="⬜", callback_data="noop")],
    ]
    
    await query.edit_message_text(
        f"<b>{item['title']}</b>\n━━━━━━━━━━━━━━━━━━━━━━\n\n{item['answer']}",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "noop")
async def noop(query: CallbackQuery):
    """No operation"""
    await query.answer()
