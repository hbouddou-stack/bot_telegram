import random
import time
from aiogram import Router, F
from aiogram.types import CallbackQuery
from database import get_user, save_exam_result, save_user_error, clear_user_error, get_user_errors, record_correct_answer
from keyboards import (
    subjects_kb, exam_nav_mode_kb, exam_number_mode_kb, exam_topic_mode_kb,
    topic_multi_select_kb, exam_scope_kb, course_number_grid_kb,
    courses_kb, courses_range_from_kb, courses_range_to_kb,
    question_count_kb, quick_exam_count_kb, exam_type_kb,
    answer_kb, next_question_kb, end_exam_kb, end_exam_with_review_kb,
    exam_review_nav_kb, main_menu_kb
)
from utils import (
    get_questions_for_course, get_questions_for_course_range,
    get_questions_for_subject, get_questions_by_ids, get_questions_for_courses,
    score_percentage, subject_name, course_label,
    parse_count, praise_message, wrong_message, get_course,
    get_courses_for_subject,
)
from data.mock_data import SUBJECTS, COURSES_BY_SUBJECT

router = Router()

# Sessions d'examen en mémoire : {user_id: session_dict}
exam_sessions = {}

# Sessions de révision post-امتحان : {user_id: review_dict}
review_sessions = {}

# Sélections multi-thèmes en cours : {user_id: {"subject": str, "selected": set()}}
topic_selections = {}


# ── Navigation principale ────────────────────────────────────────────────────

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
    questions = get_questions_for_course(course_number)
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
    # etoggle_{subject}_{course_number}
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
    subject = callback.data.replace("econfirm_multi_", "")
    user_id = callback.from_user.id
    sel     = topic_selections.get(user_id, {})
    selected = sel.get("selected", set())
    if not selected:
        await callback.answer("اختر موضوعاً واحداً على الأقل!")
        return
    cns = sorted(selected)
    context = "msel_" + "+".join(str(cn) for cn in cns)
    questions = get_questions_for_courses(cns)
    topics_labels = [
        c["name"] for c in COURSES_BY_SUBJECT.get(subject, [])
        if c["course_number"] in selected
    ]
    await callback.message.edit_text(
        f"📚 {subject_name(subject)}\n"
        f"📌 المواضيع: {' | '.join(topics_labels)}\n"
        f"❓ عدد الأسئلة المتاحة: {len(questions)}\n\n"
        "اختر عدد الأسئلة:",
        reply_markup=question_count_kb(context)
    )


# ── المادة كاملاً (الفصل الثاني) ─────────────────────────────────────────────

@router.callback_query(F.data.startswith("enav_s2_"))
async def nav_full_subject(callback: CallbackQuery):
    subject   = callback.data.replace("enav_s2_", "")
    questions = get_questions_for_subject(subject)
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


# ── الامتحان الرسمي المباشر من القائمة الرئيسية ──────────────────────────────

@router.callback_query(F.data == "menu_exam_direct")
async def menu_exam_direct(callback: CallbackQuery):
    await callback.message.edit_text(
        "📝 الامتحان الرسمي\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "في وضع الامتحان الرسمي لا تظهر الإجابات أثناء الاختبار.\n"
        "ستحصل على نتيجتك الكاملة في النهاية مع إمكانية مراجعة كل سؤال.\n\n"
        "اختر المادة:",
        reply_markup=subjects_kb("edirect_subj")
    )


@router.callback_query(F.data.startswith("edirect_subj_"))
async def direct_subject_selected(callback: CallbackQuery):
    subject   = callback.data.replace("edirect_subj_", "")
    if subject not in SUBJECTS:
        await callback.answer("مادة غير صحيحة.")
        return
    questions = get_questions_for_subject(subject)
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
    # qdirect_{n}_{context}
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
        "questions": questions,
        "index": 0,
        "correct": 0,
        "wrong": 0,
        "mode": "exam",
        "start_time": time.time(),
        "answered": set(),
        "subject": questions[0]["subject"],
        "answers": {},
    }
    await _send_question(callback, user_id)


# ── نطاق: درس واحد ──────────────────────────────────────────────────────────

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
    questions = get_questions_for_course(course_number)
    if not questions:
        await callback.answer("لا توجد أسئلة لهذا الدرس حالياً.")
        return
    c = get_course(course_number)
    context = f"cn_{course_number}"
    await callback.message.edit_text(
        f"📖 {c['name']}\n"
        f"❓ عدد الأسئلة المتاحة: {len(questions)}\n\n"
        "اختر عدد الأسئلة:",
        reply_markup=question_count_kb(context)
    )


# ── نطاق: نطاق دروس ─────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("escope_range_"))
async def scope_range(callback: CallbackQuery):
    subject = callback.data.replace("escope_range_", "")
    await callback.message.edit_text(
        f"📚 {subject_name(subject)} — اختر الدرس الأول (البداية):",
        reply_markup=courses_range_from_kb(subject)
    )


@router.callback_query(F.data.startswith("erange_from_"))
async def range_from_selected(callback: CallbackQuery):
    # erange_from_{subject}_{from_cn}
    parts = callback.data.replace("erange_from_", "").rsplit("_", 1)
    subject = parts[0]
    from_cn = int(parts[1])
    await callback.message.edit_text(
        f"📚 {subject_name(subject)} — اختر الدرس الأخير (النهاية):",
        reply_markup=courses_range_to_kb(subject, from_cn)
    )


@router.callback_query(F.data.startswith("erange_to_"))
async def range_to_selected(callback: CallbackQuery):
    # erange_to_{subject}_{from_cn}_{to_cn}
    parts = callback.data.replace("erange_to_", "").rsplit("_", 2)
    subject = parts[0]
    from_cn = int(parts[1])
    to_cn = int(parts[2])
    questions = get_questions_for_course_range(from_cn, to_cn)
    if not questions:
        await callback.answer("لا توجد أسئلة في هذا النطاق حالياً.")
        return
    context = f"range_{from_cn}_{to_cn}"
    label = f"الدرس {from_cn}" if from_cn == to_cn else f"الدروس من {from_cn} إلى {to_cn}"
    await callback.message.edit_text(
        f"✅ تم اختيار {label}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"❓ عدد الأسئلة المتاحة: {len(questions)}\n\n"
        "اختر عدد الأسئلة:",
        reply_markup=question_count_kb(context)
    )


# ── نطاق: جميع دروس المادة ──────────────────────────────────────────────────

@router.callback_query(F.data.startswith("escope_all_"))
async def scope_all(callback: CallbackQuery):
    subject = callback.data.replace("escope_all_", "")
    questions = get_questions_for_subject(subject)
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
    # ecount_{n}_{context}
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

    # rest = {count}_{context}
    rest_parts = rest.split("_", 1)
    count_str = rest_parts[0]
    scope = rest_parts[1] if len(rest_parts) > 1 else ""

    questions = await _resolve_questions(callback, mode, scope)
    if questions is None:
        return

    count = parse_count(count_str, len(questions))
    if mode in ("random", "errors"):
        random.shuffle(questions)
    questions = questions[:count]

    if not questions:
        await callback.answer("لا توجد أسئلة متاحة!")
        return

    user_id = callback.from_user.id
    exam_sessions[user_id] = {
        "questions": questions,
        "index": 0,
        "correct": 0,
        "wrong": 0,
        "mode": mode,
        "start_time": time.time(),
        "answered": set(),
        "subject": questions[0]["subject"],
        "answers": {},          # {q_id: chosen_letter} — used for exam mode review
    }

    await _send_question(callback, user_id)


async def _resolve_questions(callback: CallbackQuery, mode: str, scope: str):
    """Résoudre la liste de questions selon la portée choisie."""
    if mode == "errors":
        error_ids = await get_user_errors(callback.from_user.id)
        if not error_ids:
            await callback.answer("لا توجد أخطاء مسجلة لمراجعتها!")
            return None
        return get_questions_by_ids(error_ids)

    # cn_{course_number}
    if scope.startswith("cn_"):
        cn = int(scope.replace("cn_", ""))
        return get_questions_for_course(cn)

    # range_{from}_{to}
    if scope.startswith("range_"):
        parts = scope.replace("range_", "").split("_")
        return get_questions_for_course_range(int(parts[0]), int(parts[1]))

    # subj_{subject}
    if scope.startswith("subj_"):
        subject = scope.replace("subj_", "")
        return get_questions_for_subject(subject)

    # msel_{cn1}+{cn2}+... (multi-topic selection)
    if scope.startswith("msel_"):
        cns_str = scope.replace("msel_", "")
        cns = [int(x) for x in cns_str.split("+") if x]
        return get_questions_for_courses(cns)

    await callback.answer("نطاق غير صحيح.")
    return None


# ── دورة الأسئلة ─────────────────────────────────────────────────────────────

async def _send_question(callback: CallbackQuery, user_id: int):
    session = exam_sessions.get(user_id)
    if not session:
        await callback.message.edit_text("انتهى الاختبار.", reply_markup=main_menu_kb())
        return

    idx = session["index"]
    questions = session["questions"]
    total = len(questions)

    if idx >= total:
        await _show_results(callback, user_id)
        return

    q = questions[idx]
    mode = session["mode"]
    time_info = ""
    if mode == "chrono":
        elapsed = int(time.time() - session["start_time"])
        time_info = f"⏱️ الوقت: {elapsed} ثانية\n"

    course_info = f"📖 الدرس {q['course_number']}\n" if "course_number" in q else ""
    exam_banner = "📝 وضع الامتحان الرسمي\n" if mode == "exam" else ""

    text = (
        f"{exam_banner}"
        f"📝 السؤال {idx + 1} من {total}\n"
        f"{course_info}"
        f"{time_info}"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"{q['question']}"
    )

    await callback.message.edit_text(text, reply_markup=answer_kb(q["id"], q["choices"]))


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
    idx = session["index"]
    q = session["questions"][idx]

    if q["id"] != q_id:
        await callback.answer("خطأ في السؤال.")
        return

    correct = q["correct"]
    correct_text = q["choices"][correct]
    explanation = q.get("explanation", "")
    mode = session["mode"]

    # تسجيل الإجابة دائماً (يُستخدم في المراجعة)
    session["answers"][q_id] = chosen

    if chosen == correct:
        session["correct"] += 1
        await clear_user_error(user_id, q_id)
        await record_correct_answer(user_id, q_id)
    else:
        session["wrong"] += 1
        await save_user_error(user_id, q_id, q["subject"], chosen)

    session["index"] += 1
    current = session["index"]
    total = len(session["questions"])

    # ── وضع الامتحان الرسمي — لا يظهر الجواب الصحيح أثناء الامتحان ──────────
    if mode == "exam":
        if current >= total:
            review_sessions[user_id] = {
                "questions": list(session["questions"]),
                "answers": dict(session["answers"]),
                "index": 0,
            }
            result_text = _build_result_text(session)
            await _finalize_exam(user_id)
            await callback.message.edit_text(
                f"🏁 انتهى الامتحان!\n\n{result_text}",
                reply_markup=end_exam_with_review_kb()
            )
        else:
            await callback.message.edit_text(
                f"✔️ تم تسجيل إجابتك\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"📌 تبقى {total - current} سؤال",
                reply_markup=next_question_kb()
            )
        return

    # ── الأوضاع العادية — يظهر التصحيح فوراً ────────────────────────────────
    user = await get_user(user_id)
    gender = user["gender"] if user else None

    if chosen == correct:
        fb = praise_message(gender)
        result_text = f"✅ {fb}\n\n💡 {explanation}" if explanation else f"✅ {fb}"
    else:
        fb = wrong_message(gender, correct, correct_text)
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


@router.callback_query(F.data == "next_q")
async def next_question(callback: CallbackQuery):
    await _send_question(callback, callback.from_user.id)


@router.callback_query(F.data == "end_exam")
async def end_exam_early(callback: CallbackQuery):
    user_id = callback.from_user.id
    if exam_sessions.get(user_id):
        await _finalize_exam(user_id)
    await callback.message.edit_text("🚪 تم إنهاء الاختبار مبكراً.", reply_markup=end_exam_kb())


# ── Helper : construire le texte de résultat ─────────────────────────────────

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


# ── Finalisation ──────────────────────────────────────────────────────────────

async def _finalize_exam(user_id: int):
    session = exam_sessions.pop(user_id, None)
    if not session:
        return
    correct = session["correct"]
    wrong = session["wrong"]
    total = correct + wrong
    score = int(score_percentage(correct, total))
    await save_exam_result(
        user_id,
        session.get("subject", "unknown"),
        session.get("mode", "normal"),
        total, correct, wrong, score
    )


async def _show_results(callback: CallbackQuery, user_id: int):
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
        "exam":   "📝 امتحان رسمي",
    }
    mode_label = mode_names.get(session["mode"], session["mode"])
    elapsed = int(time.time() - session["start_time"])
    mins, secs = elapsed // 60, elapsed % 60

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


# ── مراجعة وضع الامتحان سؤالاً بسؤال ────────────────────────────────────────

@router.callback_query(F.data == "review_start")
async def review_start(callback: CallbackQuery):
    user_id = callback.from_user.id
    review = review_sessions.get(user_id)
    if not review:
        await callback.answer("لا توجد بيانات مراجعة. أعد الامتحان أولاً.", show_alert=True)
        return
    review["index"] = 0
    await _show_review_question(callback, user_id)


@router.callback_query(F.data == "rev_next")
async def review_next(callback: CallbackQuery):
    user_id = callback.from_user.id
    review = review_sessions.get(user_id)
    if not review:
        await callback.answer("انتهت جلسة المراجعة.")
        return
    review["index"] = min(review["index"] + 1, len(review["questions"]) - 1)
    await _show_review_question(callback, user_id)


@router.callback_query(F.data == "rev_prev")
async def review_prev(callback: CallbackQuery):
    user_id = callback.from_user.id
    review = review_sessions.get(user_id)
    if not review:
        await callback.answer("انتهت جلسة المراجعة.")
        return
    review["index"] = max(review["index"] - 1, 0)
    await _show_review_question(callback, user_id)


async def _show_review_question(callback: CallbackQuery, user_id: int):
    review = review_sessions.get(user_id)
    if not review:
        return
    idx       = review["index"]
    questions = review["questions"]
    total     = len(questions)
    q         = questions[idx]
    chosen    = review["answers"].get(q["id"])
    correct   = q["correct"]
    explanation = q.get("explanation", "")

    is_correct   = chosen == correct
    status_icon  = "✅" if is_correct else "❌"
    status_text  = "إجابة صحيحة" if is_correct else "إجابة خاطئة"
    course_info  = f"📖 الدرس {q['course_number']} | " if "course_number" in q else ""

    lines = [
        f"🔍 مراجعة الامتحان — السؤال {idx + 1} من {total}",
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
        text = "🏁 انتهت المراجعة."
    await callback.message.edit_text(text, reply_markup=end_exam_with_review_kb())
