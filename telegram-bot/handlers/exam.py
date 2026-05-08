import random
import time
from aiogram import Router, F
from aiogram.types import CallbackQuery
from aiogram.fsm.context import FSMContext
from database import get_user, save_exam_result, save_user_error, clear_user_error, get_user_errors
from keyboards import (
    subjects_kb, exam_mode_kb, topics_kb, lessons_kb,
    question_count_kb, exam_type_kb, answer_kb, next_question_kb,
    end_exam_kb, main_menu_kb
)
from utils import (
    get_questions_for_lesson, get_questions_for_topic,
    get_questions_for_subject, score_percentage, subject_name,
    parse_count, praise_message, wrong_message, get_questions_by_ids
)
from data.mock_data import SUBJECTS, TOPICS, LESSONS

router = Router()

# In-memory exam sessions: {user_id: {questions, index, correct, wrong, mode, start_time}}
exam_sessions = {}


@router.callback_query(F.data == "menu_exams")
async def menu_exams(callback: CallbackQuery):
    await callback.message.edit_text(
        "📚 اختر المادة التي تريد الاختبار فيها:",
        reply_markup=subjects_kb("exam_subj")
    )


@router.callback_query(F.data.startswith("exam_subj_"))
async def choose_subject(callback: CallbackQuery):
    subject = callback.data.replace("exam_subj_", "")
    if subject not in SUBJECTS:
        await callback.answer("مادة غير صحيحة.")
        return
    await callback.message.edit_text(
        f"📚 مادة: {subject_name(subject)}\n\nاختر طريقة الاختبار:",
        reply_markup=exam_mode_kb(subject)
    )


@router.callback_query(F.data.startswith("emode_lessons_"))
async def mode_by_lessons(callback: CallbackQuery):
    subject = callback.data.replace("emode_lessons_", "")
    await callback.message.edit_text(
        f"📖 {subject_name(subject)} — اختر الموضوع:",
        reply_markup=topics_kb(subject, prefix="etopic_lesson")
    )


@router.callback_query(F.data.startswith("emode_topic_"))
async def mode_by_topic(callback: CallbackQuery):
    subject = callback.data.replace("emode_topic_", "")
    await callback.message.edit_text(
        f"🧩 {subject_name(subject)} — اختر الموضوع:",
        reply_markup=topics_kb(subject, prefix="etopic_full")
    )


@router.callback_query(F.data.startswith("etopic_lesson_"))
async def topic_for_lesson(callback: CallbackQuery):
    topic_id = callback.data.replace("etopic_lesson_", "")
    subject = topic_id.split("_")[0]
    await callback.message.edit_text(
        "📖 اختر الدرس:",
        reply_markup=lessons_kb(topic_id, subject)
    )


@router.callback_query(F.data.startswith("etopic_full_"))
async def topic_full_selected(callback: CallbackQuery):
    topic_id = callback.data.replace("etopic_full_", "")
    questions = get_questions_for_topic(topic_id)
    if not questions:
        await callback.answer("لا توجد أسئلة لهذا الموضوع حالياً.")
        return
    context = f"topic_{topic_id}"
    await callback.message.edit_text(
        f"❓ عدد الأسئلة المتاحة: {len(questions)}\n\nاختر عدد الأسئلة:",
        reply_markup=question_count_kb(context)
    )


@router.callback_query(F.data.startswith("elesson_all_"))
async def lesson_all_selected(callback: CallbackQuery):
    topic_id = callback.data.replace("elesson_all_", "")
    questions = get_questions_for_topic(topic_id)
    if not questions:
        await callback.answer("لا توجد أسئلة لهذا الموضوع حالياً.")
        return
    context = f"topic_{topic_id}"
    await callback.message.edit_text(
        f"❓ عدد الأسئلة المتاحة: {len(questions)}\n\nاختر عدد الأسئلة:",
        reply_markup=question_count_kb(context)
    )


@router.callback_query(F.data.startswith("elesson_"))
async def lesson_selected(callback: CallbackQuery):
    lesson_id = callback.data.replace("elesson_", "")
    if lesson_id.startswith("all_"):
        return
    questions = get_questions_for_lesson(lesson_id)
    if not questions:
        await callback.answer("لا توجد أسئلة لهذا الدرس حالياً.")
        return
    context = f"lesson_{lesson_id}"
    await callback.message.edit_text(
        f"❓ عدد الأسئلة المتاحة: {len(questions)}\n\nاختر عدد الأسئلة:",
        reply_markup=question_count_kb(context)
    )


@router.callback_query(F.data.startswith("ecount_"))
async def count_selected(callback: CallbackQuery):
    parts = callback.data.split("_", 2)
    count_str = parts[1]
    context = parts[2] if len(parts) > 2 else ""
    await callback.message.edit_text(
        "🎯 اختر نوع الاختبار:",
        reply_markup=exam_type_kb(f"{count_str}_{context}")
    )


@router.callback_query(F.data.startswith("etype_"))
async def exam_type_selected(callback: CallbackQuery):
    # etype_{mode}_{count}_{context}
    data = callback.data.replace("etype_", "")
    parts = data.split("_", 1)
    mode = parts[0]
    rest = parts[1] if len(parts) > 1 else ""

    # rest = {count}_{scope_type}_{scope_id}
    rest_parts = rest.split("_", 1)
    count_str = rest_parts[0]
    scope = rest_parts[1] if len(rest_parts) > 1 else ""

    questions = []

    if mode == "errors":
        error_ids = await get_user_errors(callback.from_user.id)
        if not error_ids:
            await callback.answer("لا توجد أخطاء مسجلة لمراجعتها!")
            return
        questions = get_questions_by_ids(error_ids)
    elif scope.startswith("lesson_"):
        lesson_id = scope.replace("lesson_", "")
        questions = get_questions_for_lesson(lesson_id)
    elif scope.startswith("topic_"):
        topic_id = scope.replace("topic_", "")
        questions = get_questions_for_topic(topic_id)
    else:
        questions = list(callback.bot._exam_questions_cache.get(scope, []))

    if not questions:
        await callback.answer("لا توجد أسئلة متاحة!")
        return

    count = parse_count(count_str, len(questions))

    if mode == "random" or mode == "errors":
        random.shuffle(questions)
    questions = questions[:count]

    user_id = callback.from_user.id
    exam_sessions[user_id] = {
        "questions": questions,
        "index": 0,
        "correct": 0,
        "wrong": 0,
        "mode": mode,
        "start_time": time.time(),
        "answered": set(),
        "subject": questions[0]["subject"] if questions else "unknown",
    }

    await send_question(callback, user_id)


async def send_question(callback: CallbackQuery, user_id: int):
    session = exam_sessions.get(user_id)
    if not session:
        await callback.message.edit_text("انتهى الاختبار.", reply_markup=main_menu_kb())
        return

    idx = session["index"]
    questions = session["questions"]
    total = len(questions)

    if idx >= total:
        await finish_exam(callback, user_id)
        return

    q = questions[idx]
    mode = session["mode"]
    time_info = ""
    if mode == "chrono":
        elapsed = int(time.time() - session["start_time"])
        time_info = f"⏱️ الوقت: {elapsed} ثانية\n"

    text = (
        f"📝 السؤال {idx + 1} من {total}\n"
        f"{time_info}"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"{q['question']}"
    )

    await callback.message.edit_text(
        text,
        reply_markup=answer_kb(q["id"], q["choices"])
    )


@router.callback_query(F.data.startswith("answer_"))
async def handle_answer(callback: CallbackQuery):
    parts = callback.data.split("_")
    q_id = int(parts[1])
    chosen = parts[2]

    user_id = callback.from_user.id
    session = exam_sessions.get(user_id)
    if not session:
        await callback.answer("لا يوجد اختبار نشط.")
        return

    if q_id in session["answered"]:
        await callback.answer("لقد أجبت على هذا السؤال بالفعل!")
        return

    session["answered"].add(q_id)

    questions = session["questions"]
    idx = session["index"]
    q = questions[idx]

    if q["id"] != q_id:
        await callback.answer("خطأ في السؤال.")
        return

    user = await get_user(user_id)
    gender = user["gender"] if user else None
    correct = q["correct"]
    correct_text = q["choices"][correct]
    explanation = q.get("explanation", "")

    if chosen == correct:
        session["correct"] += 1
        await clear_user_error(user_id, q_id)
        feedback = praise_message(gender)
        result_text = f"✅ {feedback}\n\n💡 {explanation}" if explanation else f"✅ {feedback}"
    else:
        session["wrong"] += 1
        await save_user_error(user_id, q_id, q["subject"], chosen)
        feedback = wrong_message(gender, correct, correct_text)
        result_text = f"{feedback}\n\n💡 {explanation}" if explanation else feedback

    session["index"] += 1
    total = len(questions)
    current = session["index"]

    if current >= total:
        text = f"{result_text}\n\n━━━━━━━━━━━━━━━━━━━━━━\n🏁 انتهى الاختبار! اضغط للنتيجة."
        await callback.message.edit_text(text, reply_markup=end_exam_kb())
        await _finalize_exam(user_id)
    else:
        remaining = total - current
        text = f"{result_text}\n\n━━━━━━━━━━━━━━━━━━━━━━\n📌 تبقى {remaining} سؤال"
        await callback.message.edit_text(
            text,
            reply_markup=next_question_kb("next")
        )


@router.callback_query(F.data.startswith("next_q_"))
async def next_question(callback: CallbackQuery):
    user_id = callback.from_user.id
    await send_question(callback, user_id)


@router.callback_query(F.data == "end_exam")
async def end_exam_early(callback: CallbackQuery):
    user_id = callback.from_user.id
    session = exam_sessions.get(user_id)
    if session:
        await _finalize_exam(user_id)
    await callback.message.edit_text(
        "🚪 تم إنهاء الاختبار مبكراً.",
        reply_markup=end_exam_kb()
    )


async def _finalize_exam(user_id: int):
    session = exam_sessions.get(user_id)
    if not session:
        return
    correct = session["correct"]
    wrong = session["wrong"]
    total = correct + wrong
    score = int(score_percentage(correct, total))
    subject = session.get("subject", "unknown")
    mode = session.get("mode", "normal")
    await save_exam_result(user_id, subject, mode, total, correct, wrong, score)
    exam_sessions.pop(user_id, None)


async def finish_exam(callback: CallbackQuery, user_id: int):
    session = exam_sessions.get(user_id)
    if not session:
        return

    correct = session["correct"]
    wrong = session["wrong"]
    total = correct + wrong
    score = int(score_percentage(correct, total))

    if score >= 90:
        grade = "ممتاز 🌟"
    elif score >= 75:
        grade = "جيد جداً ✅"
    elif score >= 60:
        grade = "جيد 📈"
    elif score >= 50:
        grade = "مقبول ⚠️"
    else:
        grade = "يحتاج مراجعة ❌"

    mode_names = {
        "normal": "📘 عادي",
        "chrono": "⏱️ كرونو",
        "random": "🎲 عشوائي",
        "errors": "❌ مراجعة أخطاء",
    }
    mode_label = mode_names.get(session["mode"], session["mode"])

    elapsed = int(time.time() - session["start_time"])
    mins = elapsed // 60
    secs = elapsed % 60

    text = (
        "🏁 نتيجة الاختبار\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📝 نوع الاختبار: {mode_label}\n"
        f"❓ عدد الأسئلة: {total}\n"
        f"✅ إجابات صحيحة: {correct}\n"
        f"❌ إجابات خاطئة: {wrong}\n"
        f"📊 النتيجة: {score}%\n"
        f"🏆 التقدير: {grade}\n"
        f"⏱️ الوقت: {mins}د {secs}ث\n"
        "━━━━━━━━━━━━━━━━━━━━━━"
    )

    await _finalize_exam(user_id)
    await callback.message.edit_text(text, reply_markup=end_exam_kb())
