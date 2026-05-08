from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery
from database import get_user, create_user, update_user_gender
from keyboards import gender_kb, main_menu_kb

router = Router()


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
