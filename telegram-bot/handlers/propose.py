from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from database import save_proposed_question
from keyboards import propose_subject_kb, propose_correct_kb, back_main_kb
from utils import subject_name
from data.mock_data import SUBJECTS

router = Router()


class ProposeQuestion(StatesGroup):
    subject        = State()
    topic          = State()
    lesson         = State()
    question       = State()
    choice_a       = State()
    choice_b       = State()
    choice_c       = State()
    choice_d       = State()
    correct_answer = State()


@router.callback_query(F.data == "menu_propose")
async def menu_propose(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text(
        "➕ اقتراح سؤال جديد\n\n"
        "📌 ملاحظة: الأسئلة المقترحة تُراجَع من الإدارة قبل إضافتها.\n\n"
        "اختر المادة:",
        reply_markup=propose_subject_kb()
    )
    await state.set_state(ProposeQuestion.subject)


@router.callback_query(F.data.startswith("propose_subj_"), ProposeQuestion.subject)
async def propose_subject(callback: CallbackQuery, state: FSMContext):
    subject = callback.data.replace("propose_subj_", "")
    if subject not in SUBJECTS:
        await callback.answer("مادة غير صحيحة.")
        return
    await state.update_data(subject=subject)
    await callback.message.edit_text(
        f"📚 المادة: {subject_name(subject)}\n\n"
        "اكتب اسم الموضوع:"
    )
    await state.set_state(ProposeQuestion.topic)


@router.message(ProposeQuestion.topic)
async def propose_topic(message: Message, state: FSMContext):
    await state.update_data(topic=message.text.strip())
    await message.answer("اكتب اسم الدرس:")
    await state.set_state(ProposeQuestion.lesson)


@router.message(ProposeQuestion.lesson)
async def propose_lesson(message: Message, state: FSMContext):
    await state.update_data(lesson=message.text.strip())
    await message.answer("اكتب نص السؤال:")
    await state.set_state(ProposeQuestion.question)


@router.message(ProposeQuestion.question)
async def propose_question_text(message: Message, state: FSMContext):
    await state.update_data(question=message.text.strip())
    await message.answer("اكتب الخيار A:")
    await state.set_state(ProposeQuestion.choice_a)


@router.message(ProposeQuestion.choice_a)
async def propose_choice_a(message: Message, state: FSMContext):
    await state.update_data(choice_a=message.text.strip())
    await message.answer("اكتب الخيار B:")
    await state.set_state(ProposeQuestion.choice_b)


@router.message(ProposeQuestion.choice_b)
async def propose_choice_b(message: Message, state: FSMContext):
    await state.update_data(choice_b=message.text.strip())
    await message.answer("اكتب الخيار C:")
    await state.set_state(ProposeQuestion.choice_c)


@router.message(ProposeQuestion.choice_c)
async def propose_choice_c(message: Message, state: FSMContext):
    await state.update_data(choice_c=message.text.strip())
    await message.answer("اكتب الخيار D:")
    await state.set_state(ProposeQuestion.choice_d)


@router.message(ProposeQuestion.choice_d)
async def propose_choice_d(message: Message, state: FSMContext):
    await state.update_data(choice_d=message.text.strip())
    await message.answer(
        "اختر الإجابة الصحيحة:",
        reply_markup=propose_correct_kb()
    )
    await state.set_state(ProposeQuestion.correct_answer)


@router.callback_query(F.data.startswith("propose_correct_"), ProposeQuestion.correct_answer)
async def propose_correct(callback: CallbackQuery, state: FSMContext):
    correct = callback.data.replace("propose_correct_", "")
    data = await state.get_data()
    data["correct_answer"] = correct

    await save_proposed_question(
        user_id=callback.from_user.id,
        data=data,
        username=callback.from_user.username or "",
        first_name=callback.from_user.first_name or "",
    )
    await state.clear()

    subj_name = subject_name(data.get("subject", ""))
    await callback.message.edit_text(
        f"✅ شكراً جزيلاً على مساهمتك! 🙏\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📚 المادة: {subj_name}\n"
        f"❓ السؤال: {data.get('question', '')}\n\n"
        "📨 تم إرسال اقتراحك إلى الإدارة بنجاح.\n\n"
        "ستُعلَم بالقرار مباشرةً عبر الرسائل الخاصة إن شاء الله. 🌟\n\n"
        "نشجّعك على الاستمرار في المساهمة لمساعدة زملائك الطلاب! 💪",
        reply_markup=back_main_kb()
    )
