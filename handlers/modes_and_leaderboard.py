"""
Gestionnaire des modes d'examen et classements avancés
"""
from aiogram import Router, F
from aiogram.types import CallbackQuery
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from database import get_user, get_leaderboard, get_top_contributors, get_community_leaderboard
from keyboards import exam_modes_grid_kb, exam_mode_confirm_kb, main_menu_kb, back_main_kb, subjects_kb
from utils import score_percentage, subject_name

router = Router()


def _get_gender_emoji(gender: str) -> str:
    """Retourne l'emoji selon le genre."""
    if gender == "male":
        return "👦"
    elif gender == "female":
        return "👧"
    return "👤"

# ── Explications des modes ──────────────────────────────────────────────────

MODE_EXPLANATIONS = {
    "normal": {
        "title": "📘 تمارين تدريبية",
        "description": (
            "🎯 <b>الإجابة الصحيحة تظهر فوراً بعد كل سؤال</b>\n\n"
            "✅ التعلم المباشر من أخطائك\n"
            "✅ مناسب للدراسة والتحضير اليومي\n"
            "✅ يمكنك الرجوع والتعديل\n"
            "❌ النتيجة لا تُحفظ في الإحصائيات الرسمية\n\n"
            "💡 الأفضل للتعلم!"
        )
    },
    "exam": {
        "title": "📝 امتحان تجريبي",
        "description": (
            "🎓 <b>لا تظهر الإجابات أثناء الامتحان</b>\n\n"
            "✅ اختبر معارفك الحقيقية\n"
            "✅ يمكنك التنقل بين الأسئلة بحرية\n"
            "✅ النتيجة الكاملة في النهاية\n"
            "✅ مراجعة تفصيلية بعد الانتهاء\n"
            "✅ النتائج تُحفظ في سجلك\n\n"
            "💡 الأفضل للاختبار الحقيقي!"
        )
    },
    "chrono": {
        "title": "⏱️ التحدي بالتوقيت",
        "description": (
            "⚡ <b>السرعة والدقة معاً</b>\n\n"
            "✅ وقت محدد لكل سؤال (10-60 ثانية)\n"
            "✅ الانتقال التلقائي عند انتهاء الوقت\n"
            "✅ اختبر سرعة بديهتك\n"
            "✅ النتيجة تُحفظ في السجل\n"
            "❌ يجب أن تجيب سريعاً!\n\n"
            "💡 للطلاب الواثقين من أنفسهم! 🚀"
        )
    },
    "errors": {
        "title": "❌ مراجعة الأخطاء",
        "description": (
            "📚 <b>تعلم من أخطائك السابقة</b>\n\n"
            "✅ تمارين من الأسئلة التي أخطأت فيها\n"
            "✅ الإجابات الصحيحة تظهر فوراً\n"
            "✅ ركز على نقاط ضعفك\n"
            "✅ تحسن سريع وفعال\n"
            "✅ النتائج تُحفظ\n\n"
            "💡 الأفضل لتحسين النقاط الضعيفة!"
        )
    }
}


@router.callback_query(F.data == "menu_exams")
async def menu_exams_modes(callback: CallbackQuery):
    """عرض الأوضاع في شبكة 2x2"""
    await callback.message.edit_text(
        "🎯 <b>اختر نوع الاختبار:</b>\n\n"
        "اكتشف أنماط الاختبار المختلفة:",
        reply_markup=exam_modes_grid_kb(""),
        parse_mode="HTML"
    )


@router.callback_query(F.data.startswith("mode_"))
async def handle_mode_click(callback: CallbackQuery):
    """معالجة اختيار الوضع وإظهار الشرح"""
    data_parts = callback.data.split("_", 2)
    action = data_parts[1]
    context = data_parts[2] if len(data_parts) > 2 else ""
    
    if action == "confirm":
        # بدء الامتحان مباشرة — انتقل لاختيار المادة
        mode = context.split("_")[0]
        await callback.message.edit_text(
            "📚 اختر المادة:",
            reply_markup=subjects_kb(f"mode_{mode}_subj")
        )
        return
    
    # إظهار الشرح
    mode_name = action
    if mode_name in MODE_EXPLANATIONS:
        exp = MODE_EXPLANATIONS[mode_name]
        await callback.message.edit_text(
            f"<b>{exp['title']}</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"{exp['description']}",
            reply_markup=exam_mode_confirm_kb(mode_name, context),
            parse_mode="HTML"
        )
    else:
        await callback.answer("وضع غير معروف")


@router.callback_query(F.data.startswith("back_modes_"))
async def back_to_modes(callback: CallbackQuery):
    """العودة لاختيار الأوضاع"""
    data_parts = callback.data.split("_", 2)
    context = data_parts[2] if len(data_parts) > 2 else ""
    
    await callback.message.edit_text(
        "🎯 <b>اختر نوع الاختبار:</b>\n\n"
        "اكتشف أنماط الاختبار المختلفة:",
        reply_markup=exam_modes_grid_kb(context),
        parse_mode="HTML"
    )


# ────────────────────────────────────────────────────────────────────────────
# ────────────────────────── CLASSEMENTS AVANCÉS ────────────────────────────
# ────────────────────────────────────────────────────────────────────────────

@router.callback_query(F.data == "leaderboard_menu_unused")
async def show_leaderboard_menu_unused(callback: CallbackQuery):
    """Ancien gestionnaire de menu leaderboard désactivé."""
    await callback.answer("Cette action est maintenant gérée ailleurs.", show_alert=True)


@router.callback_query(F.data == "leaderboard_correct")
async def leaderboard_correct_answers(callback: CallbackQuery):
    """ترتيب أفضل الإجابات الصحيحة"""
    leaderboard = await get_leaderboard(limit=10)
    
    if not leaderboard:
        await callback.message.edit_text(
            "🥇 <b>ترتيب الإجابات الصحيحة</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "❌ لا يوجد مستخدمون بعد",
            reply_markup=back_main_kb(),
            parse_mode="HTML"
        )
        return
    
    text = "🥇 <b>ترتيب الإجابات الصحيحة</b>\n━━━━━━━━━━━━━━━━━━━━━━\n\n"
    medals = ["🥇", "🥈", "🥉"]
    
    for idx, user in enumerate(leaderboard[:10], 1):
        medal = medals[idx-1] if idx <= 3 else f"{idx}️⃣"
        gender_emoji = _get_gender_emoji(user["gender"])
        name = user["first_name"] or f"المستخدم {user['telegram_id']}"
        correct = user["unique_correct"]
        
        text += f"{medal} {gender_emoji} <b>{name}</b>\n"
        text += f"   ✅ {correct} إجابات صحيحة\n\n"
    
    await callback.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🏆 ترتيب آخر", callback_data="menu_leaderboard")],
            [InlineKeyboardButton(text="🏠 الرئيسية", callback_data="back_main")],
        ]),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "leaderboard_contributions")
async def leaderboard_contributions(callback: CallbackQuery):
    """ترتيب المساهمات"""
    user_id = callback.from_user.id
    
    # جلب أفضل المساهمين
    contributors = await get_top_contributors(limit=10)
    
    if not contributors:
        await callback.message.edit_text(
            "🌟 <b>ترتيب المساهمات</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "❌ لا توجد مساهمات مقبولة بعد",
            reply_markup=back_main_kb(),
            parse_mode="HTML"
        )
        return
    
    text = "🌟 <b>ترتيب المساهمات المقبولة</b>\n━━━━━━━━━━━━━━━━━━━━━━\n\n"
    medals = ["🥇", "🥈", "🥉"]
    
    for idx, contrib in enumerate(contributors[:10], 1):
        medal = medals[idx-1] if idx <= 3 else f"{idx}️⃣"
        gender_emoji = _get_gender_emoji(contrib["gender"])
        name = contrib["first_name"] or f"المستخدم {contrib['user_id']}"
        normal = contrib["normal_count"]
        golden = contrib["golden_count"]
        
        text += f"{medal} {gender_emoji} <b>{name}</b>\n"
        text += f"   ✅ {normal} عادي"
        if golden > 0:
            text += f"  |  ⭐ {golden} ذهبي"
        text += "\n\n"
    
    await callback.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🏆 ترتيب آخر", callback_data="menu_leaderboard")],
            [InlineKeyboardButton(text="🏠 الرئيسية", callback_data="back_main")],
        ]),
        parse_mode="HTML"
    )

@router.callback_query(F.data == "leaderboard_community")
async def leaderboard_community(callback: CallbackQuery):
    """ترتيب تحدي المجتمع (Community Challenge)"""
    leaderboard = await get_community_leaderboard(limit=10)
    
    if not leaderboard:
        await callback.message.edit_text(
            "🧠 <b>ترتيب تحدي المجتمع</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "❌ لا يوجد مستخدمون بعد",
            reply_markup=back_main_kb(),
            parse_mode="HTML"
        )
        return
    
    text = "🧠 <b>ترتيب تحدي المجتمع</b>\n━━━━━━━━━━━━━━━━━━━━━━\n\n"
    medals = ["🥇", "🥈", "🥉"]
    
    for idx, user in enumerate(leaderboard[:10], 1):
        medal = medals[idx-1] if idx <= 3 else f"{idx}️⃣"
        gender_emoji = _get_gender_emoji(user["gender"])
        name = user["first_name"] or f"المستخدم {user['telegram_id']}"
        score = user["cc_score"]
        
        text += f"{medal} {gender_emoji} <b>{name}</b>\n"
        text += f"   🌟 {score} نقطة\n\n"
    
    await callback.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🏆 ترتيب آخر", callback_data="menu_leaderboard")],
            [InlineKeyboardButton(text="🏠 الرئيسية", callback_data="back_main")],
        ]),
        parse_mode="HTML"
    )
