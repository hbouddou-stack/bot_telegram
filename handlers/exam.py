import asyncio
import random
import time
from aiogram import Router, F
from aiogram.types import CallbackQuery
from database import get_user, save_exam_result, save_user_error, clear_user_error, get_user_errors, record_correct_answer, add_bonus_points
from keyboards import (
    subjects_kb, exam_nav_mode_kb, exam_number_mode_kb, exam_topic_mode_kb,
    topic_multi_select_kb, exam_scope_kb, course_number_grid_kb,
    courses_kb, courses_range_from_kb, courses_range_to_kb,
    question_count_kb, quick_exam_count_kb, exam_type_kb, chrono_time_kb,
    answer_kb, exam_question_nav_kb, next_question_kb, end_exam_kb,
    end_exam_with_review_kb, exam_review_nav_kb, main_menu_kb, exam_confirm_kb,
    make_question_display_kb, _answer_buttons_only, _exam_answer_buttons_only,
)
from utils import (
    score_percentage, subject_name, course_label,
    parse_count, praise_message, wrong_message, get_course,
    get_courses_for_subject,
)
from question_pool import (
    merged_for_course, merged_for_courses, merged_for_course_range,
    merged_for_subject, merged_for_ids,
    SOURCE_BADGE, SOURCE_LABEL,
)
from data.data_manager import SUBJECTS, COURSES_BY_SUBJECT
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

router = Router()

# Sessions d'examen en mémoire : {user_id: session_dict}
exam_sessions = {}

# Sessions de révision post-امتحان : {user_id: review_dict}
review_sessions = {}

# Sélections multi-thèmes en cours : {user_id: {"subject": str, "selected": set()}}
topic_selections = {}

# Tâches chrono en cours : {user_id: asyncio.Task}
chrono_tasks: dict = {}


# ── Gestion du timer chrono ───────────────────────────────────────────────────

def _cancel_chrono_task(user_id: int):
    task = chrono_tasks.pop(user_id, None)
    if task and not task.done():
        task.cancel()


# ── Helper: Créer les boutons de réponse en 2 colonnes ─────────────────────────

def _build_answer_buttons(q_id: int, choices: dict, is_exam_mode: bool = False, 
                          is_answered: bool = False, chosen: str = None) -> list:
    """
    Crée les boutons de réponse (2 par ligne) + boutons action.
    Retourne une liste de listes d'InlineKeyboardButton.
    """
    rows = []
    items = list(choices.items())
    
    # Réponses 2 par ligne
    for i in range(0, len(items), 2):
        row = []
        for letter, text in items[i:i + 2]:
            if is_exam_mode and is_answered and letter == chosen:
                btn_text = f"✓ {letter}. {text}"
            else:
                btn_text = f"{letter}. {text}"
            row.append(InlineKeyboardButton(
                text=btn_text,
                callback_data=f"answer_{q_id}_{letter}"
            ))
        rows.append(row)
    
    # Boutons action (Signaler + Favoris)
    rows.append([
        InlineKeyboardButton(text="📮 إبلاغ",             callback_data=f"report_q_{q_id}"),
        InlineKeyboardButton(text="⭐ أسئلتي المفضلة",    callback_data=f"fav_add_{q_id}"),
    ])
    
    return rows


async def _chrono_auto_skip(user_id: int, bot, chat_id: int, message_id: int, seconds: int):
    """Tâche de fond: passe automatiquement à la question suivante si pas de réponse."""
    try:
        await asyncio.sleep(seconds)
    except asyncio.CancelledError:
        return

    session = exam_sessions.get(user_id)
    if not session or session["mode"] != "chrono":
        return

    idx = session["index"]
    questions = session["questions"]
    if idx >= len(questions):
        return

    q = questions[idx]
    if q["id"] in session["answered"]:
        return

    session["answered"].add(q["id"])
    session["answers"][q["id"]] = None
    session["wrong"] += 1
    session["index"] += 1
    current = session["index"]
    total   = len(questions)

    try:
        if current >= total:
            result_text = _build_result_text(session)
            await _finalize_exam(user_id)
            await bot.edit_message_text(
                f"⏰ انتهى وقت آخر سؤال!\n\n🏁 انتهى الاختبار!\n{result_text}",
                chat_id=chat_id,
                message_id=message_id,
                reply_markup=end_exam_kb()
            )
        else:
            await bot.edit_message_text(
                f"⏰ انتهى الوقت! تم الانتقال تلقائياً\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"📌 تبقى {total - current} سؤال\n\n"
                "اضغط للمتابعة ◀️",
                chat_id=chat_id,
                message_id=message_id,
                reply_markup=next_question_kb()
            )
    except Exception:
        pass


# ── Navigation principale ────────────────────────────────────────────────────

@router.callback_query(F.data == "menu_exams")
async def menu_exams(callback: CallbackQuery):
    await callback.message.edit_text(
        "📚 اختر المادة التي تريد الاختبار فيها:",
        reply_markup=subjects_kb("exam_subj")
    )


@router.callback_query(F.data.startswith("exam_subj_"))
async def subject_selected(callback: CallbackQuery):
    subject = callback.data.replace("exam_subj_", "")
    if subject not in SUBJECTS:
        await callback.answer("مادة غير صحيحة.")
        return
    await callback.message.edit_text(
        f"📚 {subject_name(subject)}\n\nكيف تريد اختيار الدروس؟",
        reply_markup=exam_nav_mode_kb(subject)
    )


# ── طريقة التنقل: رقم الدرس ──────────────────────────────────────────────────

@router.callback_query(F.data.startswith("enav_number_"))
async def nav_by_number(callback: CallbackQuery):
    subject = callback.data.replace("enav_number_", "")
    await callback.message.edit_text(
        f"🔢 {subject_name(subject)} — كيف تريد الاختيار؟",
        reply_markup=exam_number_mode_kb(subject)
    )


@router.callback_query(F.data.startswith("enum_specific_"))
async def number_specific(callback: CallbackQuery):
    subject = callback.data.replace("enum_specific_", "")
    await callback.message.edit_text(
        f"📖 {subject_name(subject)} — اختر رقم الدرس:",
        reply_markup=course_number_grid_kb(subject)
    )


@router.callback_query(F.data.startswith("enum_range_"))
async def number_range(callback: CallbackQuery):
    subject = callback.data.replace("enum_range_", "")
    await callback.message.edit_text(
        f"📚 {subject_name(subject)} — اختر الدرس الأول (البداية):",
        reply_markup=courses_range_from_kb(subject, back_cb=f"enav_number_{subject}")
    )


@router.callback_query(F.data.startswith("egridcn_"))
async def grid_course_selected(callback: CallbackQuery):
    course_number = int(callback.data.replace("egridcn_", ""))
    questions = await merged_for_course(course_number)
    if not questions:
        await callback.answer("لا توجد أسئلة لهذا الدرس حالياً.")
        return
    c = get_course(course_number)
    context = f"cn_{course_number}"
    await callback.message.edit_text(
        f"✅ تم اختيار الدرس {course_number}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📖 {c['name']}\n"
        f"❓ عدد الأسئلة المتاحة: {len(questions)}\n\n"
        "اختر عدد الأسئلة:",
        reply_markup=question_count_kb(context)
    )


# ── طريقة التنقل: حسب الموضوع ────────────────────────────────────────────────

@router.callback_query(F.data.startswith("enav_topic_"))
async def nav_by_topic(callback: CallbackQuery):
    subject = callback.data.replace("enav_topic_", "")
    await callback.message.edit_text(
        f"📚 {subject_name(subject)} — كيف تريد اختيار المواضيع؟",
        reply_markup=exam_topic_mode_kb(subject)
    )


@router.callback_query(F.data.startswith("etopic_single_"))
async def topic_single(callback: CallbackQuery):
    subject = callback.data.replace("etopic_single_", "")
    await callback.message.edit_text(
        f"📖 {subject_name(subject)} — اختر الموضوع:",
        reply_markup=courses_kb(subject, back_cb=f"enav_topic_{subject}")
    )


@router.callback_query(F.data.startswith("etopic_multi_"))
async def topic_multi(callback: CallbackQuery):
    subject = callback.data.replace("etopic_multi_", "")
    user_id = callback.from_user.id
    topic_selections[user_id] = {"subject": subject, "selected": set()}
    courses = COURSES_BY_SUBJECT.get(subject, [])
    await callback.message.edit_text(
        f"📚 {subject_name(subject)} — اختر المواضيع (يمكنك اختيار أكثر من موضوع):",
        reply_markup=topic_multi_select_kb(subject, set(), courses)
    )


@router.callback_query(F.data.startswith("etoggle_"))
async def topic_toggle(callback: CallbackQuery):
    rest    = callback.data.replace("etoggle_", "")
    parts   = rest.rsplit("_", 1)
    subject = parts[0]
    cn      = int(parts[1])
    user_id = callback.from_user.id

    sel = topic_selections.setdefault(user_id, {"subject": subject, "selected": set()})
    sel["subject"] = subject
    if cn in sel["selected"]:
        sel["selected"].discard(cn)
    else:
        sel["selected"].add(cn)

    courses = COURSES_BY_SUBJECT.get(subject, [])
    await callback.message.edit_reply_markup(
        reply_markup=topic_multi_select_kb(subject, sel["selected"], courses)
    )


@router.callback_query(F.data.startswith("econfirm_multi_"))
async def confirm_multi(callback: CallbackQuery):
    subject  = callback.data.replace("econfirm_multi_", "")
    user_id  = callback.from_user.id
    sel      = topic_selections.get(user_id, {})
    selected = sel.get("selected", set())
    if not selected:
        await callback.answer("اختر موضوعاً واحداً على الأقل!")
        return
    cns       = sorted(selected)
    context   = "msel_" + "+".join(str(cn) for cn in cns)
    questions = await merged_for_courses(cns)
    topics_labels = [
        c["name"] for c in COURSES_BY_SUBJECT.get(subject, [])
        if c["course_number"] in selected
    ]
    await callback.message.edit_text(
        f"✅ تم اختيار المواضيع\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📚 {subject_name(subject)}\n"
        f"📌 المواضيع: {' | '.join(topics_labels)}\n"
        f"❓ عدد الأسئلة المتاحة: {len(questions)}\n\n"
        "اختر عدد الأسئلة:",
        reply_markup=question_count_kb(context)
    )


# ── المادة كاملاً ─────────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("enav_s2_"))
async def nav_full_subject(callback: CallbackQuery):
    subject   = callback.data.replace("enav_s2_", "")
    questions = await merged_for_subject(subject)
    if not questions:
        await callback.answer("لا توجد أسئلة لهذه المادة حالياً.")
        return
    context = f"subj_{subject}"
    await callback.message.edit_text(
        f"📘 {subject_name(subject)} — المادة كاملاً\n"
        f"❓ إجمالي الأسئلة المتاحة: {len(questions)}\n\n"
        "اختر عدد الأسئلة:",
        reply_markup=question_count_kb(context)
    )


# ── الامتحان الرسمي المباشر ──────────────────────────────────────────────────

@router.callback_query(F.data == "menu_exam_direct")
async def menu_exam_direct(callback: CallbackQuery):
    await callback.message.edit_text(
        "📝 الامتحان الرسمي\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "• لا تظهر الإجابات أثناء الامتحان\n"
        "• يمكنك التنقل بين الأسئلة والعودة للتعديل\n"
        "• نتيجتك الكاملة تظهر في النهاية\n\n"
        "اختر المادة:",
        reply_markup=subjects_kb("edirect_subj")
    )


@router.callback_query(F.data.startswith("edirect_subj_"))
async def direct_subject_selected(callback: CallbackQuery):
    subject   = callback.data.replace("edirect_subj_", "")
    if subject not in SUBJECTS:
        await callback.answer("مادة غير صحيحة.")
        return
    questions = await merged_for_subject(subject)
    if not questions:
        await callback.answer("لا توجد أسئلة لهذه المادة حالياً.")
        return
    context = f"subj_{subject}"
    await callback.message.edit_text(
        f"📝 امتحان رسمي — {subject_name(subject)}\n"
        f"❓ عدد الأسئلة المتاحة: {len(questions)}\n\n"
        "اختر عدد الأسئلة:",
        reply_markup=quick_exam_count_kb(context)
    )


@router.callback_query(F.data.startswith("qdirect_"))
async def quick_direct_count(callback: CallbackQuery):
    parts     = callback.data.split("_", 2)
    count_str = parts[1]
    context   = parts[2] if len(parts) > 2 else ""
    questions = await _resolve_questions(callback, "exam", context)
    if questions is None:
        return
    count     = parse_count(count_str, len(questions))
    questions = questions[:count]
    if not questions:
        await callback.answer("لا توجد أسئلة متاحة!")
        return
    user_id = callback.from_user.id
    exam_sessions[user_id] = {
        "questions":        questions,
        "index":            0,
        "current_idx":      0,
        "correct":          0,
        "wrong":            0,
        "mode":             "exam",
        "start_time":       time.time(),
        "answered":         set(),
        "subject":          questions[0]["subject"],
        "answers":          {},
    }
    await _send_question(callback, user_id)


# ── تحدي أسئلة المجتمع ────────────────────────────────────────────────────────

@router.callback_query(F.data == "exam_community_start")
async def exam_community_start(callback: CallbackQuery):
    from question_pool import get_merged_pool
    pool = await get_merged_pool()
    questions = [q for q in pool if q.get("source") in ("contribution", "remarkable")]
    
    if not questions:
        await callback.answer("لا توجد أسئلة جديدة متاحة حالياً.", show_alert=True)
        return
        
    random.shuffle(questions)
    questions = questions[:20]
    
    user_id = callback.from_user.id
    exam_sessions[user_id] = {
        "questions":        questions,
        "index":            0,
        "current_idx":      0,
        "correct":          0,
        "wrong":            0,
        "mode":             "chrono",
        "start_time":       time.time(),
        "answered":         set(),
        "subject":          "تحدي المجتمع",
        "answers":          {},
        "time_per_question": 20,
    }
    await _send_question(callback, user_id)

# ── درس واحد ─────────────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("escope_single_"))
async def scope_single(callback: CallbackQuery):
    subject = callback.data.replace("escope_single_", "")
    await callback.message.edit_text(
        f"📖 {subject_name(subject)} — اختر الدرس:",
        reply_markup=courses_kb(subject)
    )


@router.callback_query(F.data.startswith("ecourse_"))
async def course_selected(callback: CallbackQuery):
    course_number = int(callback.data.replace("ecourse_", ""))
    questions = await merged_for_course(course_number)
    if not questions:
        await callback.answer("لا توجد أسئلة لهذا الدرس حالياً.")
        return
    c = get_course(course_number)
    context = f"cn_{course_number}"
    await callback.message.edit_text(
        f"✅ تم اختيار الدرس {course_number}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📖 {c['name']}\n"
        f"❓ عدد الأسئلة المتاحة: {len(questions)}\n\n"
        "اختر عدد الأسئلة:",
        reply_markup=question_count_kb(context)
    )


# ── نطاق دروس ────────────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("escope_range_"))
async def scope_range(callback: CallbackQuery):
    subject = callback.data.replace("escope_range_", "")
    await callback.message.edit_text(
        f"📚 {subject_name(subject)} — اختر الدرس الأول (البداية):",
        reply_markup=courses_range_from_kb(subject)
    )


@router.callback_query(F.data.startswith("erange_from_"))
async def range_from_selected(callback: CallbackQuery):
    parts   = callback.data.replace("erange_from_", "").rsplit("_", 1)
    subject = parts[0]
    from_cn = int(parts[1])
    await callback.message.edit_text(
        f"✅ تم اختيار الدرس {from_cn} كبداية\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📚 {subject_name(subject)}\n\n"
        f"اختر الدرس الأخير (النهاية):\n"
        f"الدرس ✅ {from_cn} محدد تلقائياً كبداية",
        reply_markup=courses_range_to_kb(subject, from_cn)
    )


@router.callback_query(F.data.startswith("erange_to_"))
async def range_to_selected(callback: CallbackQuery):
    parts   = callback.data.replace("erange_to_", "").rsplit("_", 2)
    subject = parts[0]
    from_cn = int(parts[1])
    to_cn   = int(parts[2])
    questions = await merged_for_course_range(from_cn, to_cn)
    if not questions:
        await callback.answer("لا توجد أسئلة في هذا النطاق حالياً.")
        return
    context = f"range_{from_cn}_{to_cn}"
    label   = f"الدرس {from_cn}" if from_cn == to_cn else f"الدروس من {from_cn} إلى {to_cn}"
    await callback.message.edit_text(
        f"✅ تم اختيار {label}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"❓ عدد الأسئلة المتاحة: {len(questions)}\n\n"
        "اختر عدد الأسئلة:",
        reply_markup=question_count_kb(context)
    )


# ── جميع دروس المادة ─────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("escope_all_"))
async def scope_all(callback: CallbackQuery):
    subject   = callback.data.replace("escope_all_", "")
    questions = await merged_for_subject(subject)
    if not questions:
        await callback.answer("لا توجد أسئلة لهذه المادة حالياً.")
        return
    context = f"subj_{subject}"
    await callback.message.edit_text(
        f"🎓 {subject_name(subject)} — جميع الدروس\n"
        f"❓ إجمالي الأسئلة المتاحة: {len(questions)}\n\n"
        "اختر عدد الأسئلة:",
        reply_markup=question_count_kb(context)
    )


# ── اختيار العدد ثم النوع ────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("ecount_"))
async def count_selected(callback: CallbackQuery):
    parts     = callback.data.split("_", 2)
    count_str = parts[1]
    context   = parts[2] if len(parts) > 2 else ""
    await callback.message.edit_text(
        "🎯 اختر نوع الاختبار:",
        reply_markup=exam_type_kb(f"{count_str}_{context}")
    )


_MODE_DESC = {
    "normal": (
        "📘 تمارين تدريبية\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "• تظهر الإجابة الصحيحة فوراً بعد كل سؤال\n"
        "• يمكنك التعلم من أخطائك مباشرة\n"
        "• مناسب للمراجعة اليومية والتدريب\n\n"
        "هل تريد البدء؟"
    ),
    "exam": (
        "📝 امتحان تجريبي\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "• لا تظهر الإجابات أثناء الامتحان\n"
        "• يمكنك التنقل بين الأسئلة والتعديل بحرية\n"
        "• نتيجتك الكاملة تظهر عند الإنهاء\n"
        "• يمكنك مراجعة كل سؤال بعد الانتهاء\n\n"
        "هل تريد البدء؟"
    ),
}


@router.callback_query(F.data.startswith("etype_"))
async def exam_type_selected(callback: CallbackQuery):
    data       = callback.data.replace("etype_", "")
    parts      = data.split("_", 1)
    mode       = parts[0]
    rest       = parts[1] if len(parts) > 1 else ""
    rest_parts = rest.split("_", 1)
    count_str  = rest_parts[0]
    scope      = rest_parts[1] if len(rest_parts) > 1 else ""

    if mode == "chrono":
        await callback.message.edit_text(
            "⏱️ التحدي بالتوقيت\n"
            "━━━━━━━━━━━━━━━━━━━━━━\n"
            "اختر الوقت المسموح به لكل سؤال:\n\n"
            "إذا انتهى الوقت ينتقل البوت تلقائياً للسؤال التالي.",
            reply_markup=chrono_time_kb(f"{count_str}_{scope}")
        )
        return

    if mode in ("normal", "exam"):
        await callback.message.edit_text(
            _MODE_DESC[mode],
            reply_markup=exam_confirm_kb(mode, rest)
        )
        return

    questions = await _resolve_questions(callback, mode, scope)
    if questions is None:
        return

    count = parse_count(count_str, len(questions))
    if mode == "errors":
        random.shuffle(questions)
    questions = questions[:count]

    if not questions:
        await callback.answer("لا توجد أسئلة متاحة!")
        return

    user_id = callback.from_user.id
    exam_sessions[user_id] = {
        "questions":   questions,
        "index":       0,
        "current_idx": 0,
        "correct":     0,
        "wrong":       0,
        "mode":        mode,
        "start_time":  time.time(),
        "answered":    set(),
        "subject":     questions[0]["subject"],
        "answers":     {},
    }
    await _send_question(callback, user_id)


@router.callback_query(F.data.startswith("estart_"))
async def exam_start_confirmed(callback: CallbackQuery):
    """Called after user confirms mode description — actually starts the exam."""
    data       = callback.data.replace("estart_", "")
    parts      = data.split("_", 1)
    mode       = parts[0]
    rest       = parts[1] if len(parts) > 1 else ""
    rest_parts = rest.split("_", 1)
    count_str  = rest_parts[0]
    scope      = rest_parts[1] if len(rest_parts) > 1 else ""

    questions = await _resolve_questions(callback, mode, scope)
    if questions is None:
        return

    count = parse_count(count_str, len(questions))
    questions = questions[:count]

    if not questions:
        await callback.answer("لا توجد أسئلة متاحة!")
        return

    user_id = callback.from_user.id
    exam_sessions[user_id] = {
        "questions":   questions,
        "index":       0,
        "current_idx": 0,
        "correct":     0,
        "wrong":       0,
        "mode":        mode,
        "start_time":  time.time(),
        "answered":    set(),
        "subject":     questions[0]["subject"],
        "answers":     {},
    }
    await _send_question(callback, user_id)


# ── وضع الكرونو: اختيار الوقت ────────────────────────────────────────────────

@router.callback_query(F.data.startswith("echrono_t_"))
async def chrono_time_selected(callback: CallbackQuery):
    data  = callback.data.replace("echrono_t_", "")
    parts = data.split("_", 2)
    if len(parts) < 3:
        await callback.answer("خطأ في البيانات.")
        return
    seconds   = int(parts[0])
    count_str = parts[1]
    scope     = parts[2]

    questions = await _resolve_questions(callback, "chrono", scope)
    if questions is None:
        return
    random.shuffle(questions)
    count     = parse_count(count_str, len(questions))
    questions = questions[:count]

    if not questions:
        await callback.answer("لا توجد أسئلة متاحة!")
        return

    user_id = callback.from_user.id
    exam_sessions[user_id] = {
        "questions":        questions,
        "index":            0,
        "current_idx":      0,
        "correct":          0,
        "wrong":            0,
        "mode":             "chrono",
        "start_time":       time.time(),
        "answered":         set(),
        "subject":          questions[0]["subject"],
        "answers":          {},
        "time_per_question": seconds,
    }
    await _send_question(callback, user_id)


# ── حل الأسئلة (مصدر الأسئلة المدمجة) ───────────────────────────────────────

async def _resolve_questions(callback: CallbackQuery, mode: str, scope: str):
    if mode == "errors":
        error_ids = await get_user_errors(callback.from_user.id)
        if not error_ids:
            await callback.answer("لا توجد أخطاء مسجلة لمراجعتها!")
            return None
        return await merged_for_ids(error_ids)

    if scope.startswith("cn_"):
        cn = int(scope.replace("cn_", ""))
        return await merged_for_course(cn)

    if scope.startswith("range_"):
        parts = scope.replace("range_", "").split("_")
        return await merged_for_course_range(int(parts[0]), int(parts[1]))

    if scope.startswith("subj_"):
        subject = scope.replace("subj_", "")
        return await merged_for_subject(subject)

    if scope.startswith("msel_"):
        cns_str = scope.replace("msel_", "")
        cns = [int(x) for x in cns_str.split("+") if x]
        return await merged_for_courses(cns)

    await callback.answer("نطاق غير صحيح.")
    return None


# ── دورة الأسئلة ─────────────────────────────────────────────────────────────

def _source_line(q: dict) -> str:
    """Return a compact badge line for the question's source."""
    source = q.get("source", "official")
    badge  = SOURCE_BADGE.get(source, "🏛️")
    label  = SOURCE_LABEL.get(source, "")
    if source == "official":
        return f"{badge}  "
    return f"{badge} {label}  "


async def _send_question(callback: CallbackQuery, user_id: int):
    session = exam_sessions.get(user_id)
    if not session:
        await callback.message.edit_text("انتهى الاختبار.", reply_markup=main_menu_kb())
        return

    mode      = session["mode"]
    questions = session["questions"]
    total     = len(questions)

    # ── وضع الامتحان الرسمي — تنقل حر ────────────────────────────────────────
    if mode == "exam":
        idx = session.get("current_idx", 0)
        idx = max(0, min(idx, total - 1))
        session["current_idx"] = idx
        q             = questions[idx]
        is_answered   = q["id"] in session["answered"]
        chosen        = session["answers"].get(q["id"])
        answered_count = len(session["answered"])
        src_line      = _source_line(q)
        note = f"✏️ إجابتك: {chosen} — يمكنك تغييرها\n" if is_answered else "👆 اختر إجابتك:\n"
        text = (
            f"📝 الامتحان التجريبي  |  {src_line}\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"السؤال {idx + 1} من {total}  |  أجبت على: {answered_count}/{total}\n"
            f"{note}"
        )
        # استخدام الدالة الجديدة لعرض السؤال في زر كبير + الإجابات
        answer_buttons = _exam_answer_buttons_only(
            q["id"], q["choices"], idx, total, answered_count, is_answered, chosen
        )
        keyboard = make_question_display_kb(q['question'], answer_buttons)
        # إضافة المعلومات قبل la keyboard
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
        return

    # ── الأوضاع الأخرى (عادي / كرونو / عشوائي / مراجعة) ─────────────────────
    idx = session["index"]
    if idx >= total:
        await _show_results(callback, user_id)
        return

    q         = questions[idx]
    src_line  = _source_line(q)
    time_info = ""
    if mode == "chrono":
        seconds   = session.get("time_per_question", 30)
        time_info = f"⏱️ مهلتك: {seconds} ثانية لهذا السؤال\n"

    course_info = f"📖 الدرس {q['course_number']}  |  " if "course_number" in q else ""
    text = (
        f"📝 السؤال {idx + 1} من {total}  |  {course_info}{src_line}\n"
        f"{time_info}"
    )
    
    # استخدام la nouvelle fonction pour afficher la question dans un gros bouton
    answer_buttons = _answer_buttons_only(q["id"], q["choices"])
    keyboard = make_question_display_kb(q['question'], answer_buttons)
    await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")

    # ── وضع الكرونو: إطلاق مؤقت الوقت ───────────────────────────────────────
    if mode == "chrono":
        seconds = session.get("time_per_question", 30)
        _cancel_chrono_task(user_id)
        task = asyncio.create_task(
            _chrono_auto_skip(
                user_id, callback.bot,
                callback.message.chat.id,
                callback.message.message_id,
                seconds
            )
        )
        chrono_tasks[user_id] = task


# ── معالج الإجابات ────────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("answer_"))
async def handle_answer(callback: CallbackQuery):
    parts  = callback.data.split("_")
    q_id   = int(parts[1])
    chosen = parts[2]

    user_id = callback.from_user.id
    session = exam_sessions.get(user_id)
    if not session:
        await callback.answer("لا يوجد اختبار نشط.")
        return

    mode = session["mode"]

    q = next((qq for qq in session["questions"] if qq["id"] == q_id), None)
    if not q:
        await callback.answer("خطأ في السؤال.")
        return

    if q_id in session["answered"]:
        if mode == "exam":
            old_chosen = session["answers"].get(q_id)
            if old_chosen == q["correct"]:
                session["correct"] -= 1
            else:
                session["wrong"] -= 1
            session["answered"].discard(q_id)
        else:
            await callback.answer("لقد أجبت على هذا السؤال بالفعل!")
            return

    if mode == "chrono":
        _cancel_chrono_task(user_id)

    session["answered"].add(q_id)
    session["answers"][q_id] = chosen

    correct      = q["correct"]
    correct_text = q["choices"][correct]
    explanation  = q.get("explanation", "")

    if chosen == correct:
        session["correct"] += 1
        await clear_user_error(user_id, q_id)
        await record_correct_answer(user_id, q_id)
    else:
        session["wrong"] += 1
        await save_user_error(user_id, q_id, q["subject"], chosen)

    # ── وضع الامتحان الرسمي — يبقى على نفس السؤال ────────────────────────────
    if mode == "exam":
        current_idx    = session.get("current_idx", 0)
        answered_count = len(session["answered"])
        total          = len(session["questions"])
        src_line       = _source_line(q)
        note = f"✏️ إجابتك: {chosen} — يمكنك تغييرها\n"
        text = (
            f"📝 الامتحان التجريبي  |  {src_line}\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"السؤال {current_idx + 1} من {total}  |  أجبت على: {answered_count}/{total}\n"
            f"{note}"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"<b>{q['question']}</b>"
        )
        await callback.message.edit_text(
            text,
            reply_markup=exam_question_nav_kb(
                q_id, q["choices"], current_idx, total, answered_count, True, chosen
            )
        )
        return

    # ── الأوضاع العادية — التصحيح الفوري ────────────────────────────────────
    session["index"] += 1
    current = session["index"]
    total   = len(session["questions"])

    user   = await get_user(user_id)
    gender = user["gender"] if user else None

    if chosen == correct:
        fb          = praise_message(gender)
        result_text = f"✅ {fb}\n\n💡 {explanation}" if explanation else f"✅ {fb}"
    else:
        fb          = wrong_message(gender, correct, correct_text)
        result_text = f"{fb}\n\n💡 {explanation}" if explanation else fb

    if current >= total:
        await _finalize_exam(user_id)
        await callback.message.edit_text(
            f"{result_text}\n\n━━━━━━━━━━━━━━━━━━━━━━\n🏁 انتهى الاختبار!",
            reply_markup=end_exam_kb()
        )
    else:
        await callback.message.edit_text(
            f"{result_text}\n\n━━━━━━━━━━━━━━━━━━━━━━\n📌 تبقى {total - current} سؤال",
            reply_markup=next_question_kb()
        )


# ── تنقل الامتحان الرسمي ─────────────────────────────────────────────────────

@router.callback_query(F.data == "exam_prev")
async def exam_nav_prev(callback: CallbackQuery):
    user_id = callback.from_user.id
    session = exam_sessions.get(user_id)
    if not session or session["mode"] != "exam":
        await callback.answer()
        return
    idx = session.get("current_idx", 0)
    if idx > 0:
        session["current_idx"] = idx - 1
    await _send_question(callback, user_id)


@router.callback_query(F.data == "exam_next")
async def exam_nav_next(callback: CallbackQuery):
    user_id = callback.from_user.id
    session = exam_sessions.get(user_id)
    if not session or session["mode"] != "exam":
        await callback.answer()
        return
    total = len(session["questions"])
    idx   = session.get("current_idx", 0)
    if idx < total - 1:
        session["current_idx"] = idx + 1
    await _send_question(callback, user_id)


@router.callback_query(F.data == "exam_submit")
async def exam_submit(callback: CallbackQuery):
    user_id = callback.from_user.id
    session = exam_sessions.get(user_id)
    if not session or session["mode"] != "exam":
        await callback.answer()
        return

    answered_count = len(session["answered"])
    if answered_count == 0:
        await callback.answer("لم تُجب على أي سؤال بعد!", show_alert=True)
        return

    for q in session["questions"]:
        if q["id"] not in session["answered"]:
            session["wrong"] += 1

    review_sessions[user_id] = {
        "questions": list(session["questions"]),
        "answers":   dict(session["answers"]),
        "index":     0,
    }
    result_text = _build_result_text(session)
    await _finalize_exam(user_id)
    await callback.message.edit_text(
        f"🏁 انتهى الامتحان!\n\n{result_text}",
        reply_markup=end_exam_with_review_kb()
    )


@router.callback_query(F.data == "next_q")
async def next_question(callback: CallbackQuery):
    await _send_question(callback, callback.from_user.id)


@router.callback_query(F.data == "end_exam")
async def end_exam_early(callback: CallbackQuery):
    user_id = callback.from_user.id
    _cancel_chrono_task(user_id)
    if exam_sessions.get(user_id):
        await _finalize_exam(user_id)
    await callback.message.edit_text("🚪 تم إنهاء الاختبار مبكراً.", reply_markup=end_exam_kb())


# ── بناء نص النتيجة ──────────────────────────────────────────────────────────

def _build_result_text(session: dict) -> str:
    correct = session["correct"]
    wrong   = session["wrong"]
    total   = correct + wrong
    score   = int(score_percentage(correct, total))
    if score >= 90:   grade = "ممتاز 🌟"
    elif score >= 75: grade = "جيد جداً ✅"
    elif score >= 60: grade = "جيد 📈"
    elif score >= 50: grade = "مقبول ⚠️"
    else:             grade = "يحتاج مراجعة ❌"
    elapsed    = int(time.time() - session["start_time"])
    mins, secs = elapsed // 60, elapsed % 60
    return (
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"❓ عدد الأسئلة: {total}\n"
        f"✅ إجابات صحيحة: {correct}\n"
        f"❌ إجابات خاطئة: {wrong}\n"
        f"📊 النتيجة: {score}%\n"
        f"🏆 التقدير: {grade}\n"
        f"⏱️ الوقت: {mins}د {secs}ث\n"
        "━━━━━━━━━━━━━━━━━━━━━━"
    )


# ── إنهاء وحفظ الاختبار ──────────────────────────────────────────────────────

async def _finalize_exam(user_id: int):
    _cancel_chrono_task(user_id)
    session = exam_sessions.pop(user_id, None)
    if not session:
        return
    correct = session["correct"]
    wrong   = session["wrong"]
    total   = correct + wrong
    score   = int(score_percentage(correct, total))
    await save_exam_result(
        user_id,
        session.get("subject", "unknown"),
        session.get("mode", "normal"),
        total, correct, wrong, score
    )

    if session.get("subject") == "تحدي المجتمع" and score >= 50:
        await add_bonus_points(user_id, 50)


async def _show_results(callback: CallbackQuery, user_id: int):
    session = exam_sessions.get(user_id)
    if not session:
        return

    correct = session["correct"]
    wrong   = session["wrong"]
    total   = correct + wrong
    score   = int(score_percentage(correct, total))

    if score >= 90:   grade = "ممتاز 🌟"
    elif score >= 75: grade = "جيد جداً ✅"
    elif score >= 60: grade = "جيد 📈"
    elif score >= 50: grade = "مقبول ⚠️"
    else:             grade = "يحتاج مراجعة ❌"

    mode_names = {
        "normal": "📘 تمارين تدريبية",
        "chrono": "⏱️ التحدي بالتوقيت",
        "random": "🎲 عشوائي",
        "errors": "❌ مراجعة الأخطاء",
        "exam":   "📝 امتحان تجريبي",
    }
    mode_label = mode_names.get(session["mode"], session["mode"])
    elapsed    = int(time.time() - session["start_time"])
    mins, secs = elapsed // 60, elapsed % 60

    bonus_text = ""
    if session.get("subject") == "تحدي المجتمع" and score >= 50:
        bonus_text = "\n🎁 حصلت على 50 نقطة إضافية لنجاحك في التحدي!"

    text = (
        "🏁 نتيجة الاختبار\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📝 نوع الاختبار: {mode_label}\n"
        f"❓ عدد الأسئلة: {total}\n"
        f"✅ إجابات صحيحة: {correct}\n"
        f"❌ إجابات خاطئة: {wrong}\n"
        f"📊 النتيجة: {score}%\n"
        f"🏆 التقدير: {grade}\n"
        f"⏱️ الوقت: {mins}د {secs}ث"
        f"{bonus_text}\n"
        "━━━━━━━━━━━━━━━━━━━━━━"
    )

    await _finalize_exam(user_id)
    await callback.message.edit_text(text, reply_markup=end_exam_kb())


# ── مراجعة الامتحان الرسمي سؤالاً بسؤال ─────────────────────────────────────

@router.callback_query(F.data == "review_start")
async def review_start(callback: CallbackQuery):
    user_id = callback.from_user.id
    review  = review_sessions.get(user_id)
    if not review:
        await callback.answer("لا توجد بيانات مراجعة. أعد الامتحان أولاً.", show_alert=True)
        return
    review["index"] = 0
    await _show_review_question(callback, user_id)


@router.callback_query(F.data == "rev_next")
async def review_next(callback: CallbackQuery):
    user_id = callback.from_user.id
    review  = review_sessions.get(user_id)
    if not review:
        await callback.answer("انتهت جلسة المراجعة.")
        return
    review["index"] = min(review["index"] + 1, len(review["questions"]) - 1)
    await _show_review_question(callback, user_id)


@router.callback_query(F.data == "rev_prev")
async def review_prev(callback: CallbackQuery):
    user_id = callback.from_user.id
    review  = review_sessions.get(user_id)
    if not review:
        await callback.answer("انتهت جلسة المراجعة.")
        return
    review["index"] = max(review["index"] - 1, 0)
    await _show_review_question(callback, user_id)


async def _show_review_question(callback: CallbackQuery, user_id: int):
    review = review_sessions.get(user_id)
    if not review:
        return
    idx         = review["index"]
    questions   = review["questions"]
    total       = len(questions)
    q           = questions[idx]
    chosen      = review["answers"].get(q["id"])
    correct     = q["correct"]
    explanation = q.get("explanation", "")

    is_correct  = chosen == correct
    status_icon = "✅" if is_correct else "❌"
    status_text = "إجابة صحيحة" if is_correct else "إجابة خاطئة"
    src_badge   = SOURCE_BADGE.get(q.get("source", "official"), "🏛️")
    course_info = f"📖 الدرس {q['course_number']} | " if "course_number" in q else ""

    lines = [
        f"🔍 مراجعة الامتحان — السؤال {idx + 1} من {total}  {src_badge}",
        f"{course_info}{status_icon} {status_text}",
        "━━━━━━━━━━━━━━━━━━━━━━",
        q["question"],
        "",
    ]
    for letter, opt_text in q["choices"].items():
        if letter == chosen and letter == correct:
            lines.append(f"✅ {letter}. {opt_text}")
        elif letter == chosen:
            lines.append(f"❌ {letter}. {opt_text}  ← إجابتك")
        elif letter == correct:
            lines.append(f"✔️ {letter}. {opt_text}  ← الصواب")
        else:
            lines.append(f"    {letter}. {opt_text}")
    if explanation:
        lines.append(f"\n💡 {explanation}")

    await callback.message.edit_text(
        "\n".join(lines),
        reply_markup=exam_review_nav_kb(idx, total)
    )


@router.callback_query(F.data == "review_result")
async def review_back_to_result(callback: CallbackQuery):
    user_id = callback.from_user.id
    review  = review_sessions.get(user_id)
    if review:
        total   = len(review["questions"])
        correct = sum(
            1 for q in review["questions"]
            if review["answers"].get(q["id"]) == q["correct"]
        )
        score = int(score_percentage(correct, total))
        text  = (
            f"🏁 نتيجة الامتحان\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"✅ {correct}/{total} — {score}%\n"
            "━━━━━━━━━━━━━━━━━━━━━━"
        )
    else:
        text = "لا توجد بيانات مراجعة."
    await callback.message.edit_text(text, reply_markup=end_exam_with_review_kb())
