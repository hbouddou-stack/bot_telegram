"""
وضع التحدي (Duel 1v1) — Challenge a friend mode
"""
import asyncio
import json
import random
import time
from aiogram import Router, F, Bot
from aiogram.types import CallbackQuery, Message
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from database import (
    create_duel, get_duel_by_code, get_duel_by_id,
    join_duel, update_duel_player_done, finish_duel,
    get_user_duel_stats, get_user, add_bonus_points,
    expire_old_duels,
)
from question_pool import merged_for_subject, get_merged_pool
from keyboards import back_main_kb, make_question_display_kb, _answer_buttons_only
from utils import score_percentage, subject_name
from data.data_manager import SUBJECTS

router = Router()

# ── In-memory duel sessions ──────────────────────────────────────────────────

duel_sessions: dict = {}   # {user_id: duel_session_dict}
duel_chrono_tasks: dict = {}  # {user_id: asyncio.Task}


class DuelJoinState(StatesGroup):
    waiting_code = State()


def _generate_code() -> str:
    return str(random.randint(100000, 999999))


def _cancel_duel_chrono(user_id: int):
    task = duel_chrono_tasks.pop(user_id, None)
    if task and not task.done():
        task.cancel()


# ── Source line for question display ─────────────────────────────────────────

def _source_line(q: dict) -> str:
    from question_pool import SOURCE_BADGE
    src = q.get("source", "official")
    badge = SOURCE_BADGE.get(src, "")
    return badge


# ── Entry point ──────────────────────────────────────────────────────────────

@router.callback_query(F.data == "menu_duel")
async def menu_duel(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    user_id = callback.from_user.id
    stats = await get_user_duel_stats(user_id)

    stats_text = ""
    if stats["total"] > 0:
        stats_text = (
            f"\n📊 سجلك: {stats['wins']}W / {stats['losses']}L / {stats['draws']}D"
            f" ({stats['total']} مبارزة)\n"
        )

    await callback.message.edit_text(
        "⚔️ <b>تحدي صديق (1 ضد 1)</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "تحدَّ صديقك بنفس الأسئلة في نفس الوقت!\n"
        "10 أسئلة بنظام الكرونو ⏱️\n"
        f"{stats_text}\n"
        "اختر إجراءً:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🎮 إنشاء تحدٍّ جديد", callback_data="duel_create")],
            [InlineKeyboardButton(text="🔑 الانضمام بالرمز", callback_data="duel_join")],
            [InlineKeyboardButton(text="🏠 القائمة الرئيسية", callback_data="back_main")],
        ]),
        parse_mode="HTML"
    )


# ── Create duel — choose subject ─────────────────────────────────────────────

@router.callback_query(F.data == "duel_create")
async def duel_create_subject(callback: CallbackQuery):
    keys = list(SUBJECTS.keys())
    rows = []
    for i in range(0, len(keys), 2):
        row = []
        for key in keys[i:i + 2]:
            row.append(InlineKeyboardButton(
                text=SUBJECTS[key],
                callback_data=f"duel_subj_{key}"
            ))
        rows.append(row)
    rows.append([InlineKeyboardButton(text="🌐 جميع المواد", callback_data="duel_subj_all")])
    rows.append([InlineKeyboardButton(text="↩️ رجوع", callback_data="menu_duel")])

    await callback.message.edit_text(
        "⚔️ إنشاء تحدٍّ — اختر المادة:\n\n"
        "سيتم اختيار 10 أسئلة عشوائية من المادة المختارة.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
        parse_mode="HTML"
    )


@router.callback_query(F.data.startswith("duel_subj_"))
async def duel_create_confirm(callback: CallbackQuery):
    subject = callback.data.replace("duel_subj_", "")
    user_id = callback.from_user.id

    # Get questions
    if subject == "all":
        pool = await get_merged_pool()
        subj_label = "جميع المواد"
    else:
        pool = await merged_for_subject(subject)
        subj_label = subject_name(subject)

    if len(pool) < 5:
        await callback.answer("لا توجد أسئلة كافية لهذه المادة.", show_alert=True)
        return

    # Pick 10 random questions
    random.shuffle(pool)
    questions = pool[:10]

    # Generate code
    code = _generate_code()

    # Serialize questions (store just the IDs + minimal data)
    q_data = []
    for q in questions:
        q_data.append({
            "id": q["id"],
            "course_number": q.get("course_number", 0),
            "subject": q.get("subject", ""),
            "question": q["question"],
            "choices": q["choices"],
            "correct": q["correct"],
            "source": q.get("source", "official"),
        })

    questions_json = json.dumps(q_data, ensure_ascii=False)
    duel_id = await create_duel(user_id, code, subject, questions_json)

    await callback.message.edit_text(
        "⚔️ <b>تم إنشاء التحدي!</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"📚 المادة: {subj_label}\n"
        f"❓ عدد الأسئلة: {len(questions)}\n"
        f"⏱️ الوقت: 20 ثانية لكل سؤال\n\n"
        f"🔑 <b>رمز التحدي:</b>\n\n"
        f"<code>{code}</code>\n\n"
        "📤 أرسل هذا الرمز لصديقك ليدخل التحدي!\n"
        "⏰ ينتهي الرمز خلال 10 دقائق.\n\n"
        "سيبدأ التحدي تلقائياً عندما ينضم صديقك.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="❌ إلغاء التحدي", callback_data="menu_duel")],
        ]),
        parse_mode="HTML"
    )

    # Schedule expiry check
    asyncio.create_task(_auto_expire_duel(callback.bot, user_id, duel_id, code))


async def _auto_expire_duel(bot: Bot, user_id: int, duel_id: int, code: str):
    """After 10 minutes, expire the duel if still waiting."""
    await asyncio.sleep(600)  # 10 minutes
    duel = await get_duel_by_id(duel_id)
    if duel and duel["status"] == "waiting":
        await expire_old_duels(minutes=0)
        try:
            await bot.send_message(
                user_id,
                f"⏰ انتهت صلاحية التحدي (الرمز: {code})\n"
                "لم ينضم أحد في الوقت المحدد.",
                parse_mode="HTML"
            )
        except Exception:
            pass


# ── Join duel ────────────────────────────────────────────────────────────────

@router.callback_query(F.data == "duel_join")
async def duel_join_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(DuelJoinState.waiting_code)
    await callback.message.edit_text(
        "🔑 <b>الانضمام إلى تحدٍّ</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "اكتب رمز التحدي المكوّن من 6 أرقام:\n\n"
        "أرسل /cancel للإلغاء.",
        parse_mode="HTML"
    )


@router.message(DuelJoinState.waiting_code)
async def duel_join_code(message: Message, state: FSMContext):
    if message.text and message.text.strip() == "/cancel":
        await state.clear()
        await message.answer(
            "❌ تم الإلغاء.",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="⚔️ تحدي صديق", callback_data="menu_duel")],
                [InlineKeyboardButton(text="🏠 القائمة الرئيسية", callback_data="back_main")],
            ])
        )
        return

    code = (message.text or "").strip()
    if not code.isdigit() or len(code) != 6:
        await message.answer("❌ الرمز يجب أن يكون 6 أرقام. حاول مرة أخرى:")
        return

    user_id = message.from_user.id

    # Check if duel exists
    duel = await get_duel_by_code(code)
    if not duel:
        await message.answer("❌ الرمز غير صحيح أو انتهت صلاحيته. حاول مرة أخرى:")
        return

    if duel["status"] != "waiting":
        await message.answer("❌ هذا التحدي لم يعد متاحاً. حاول مرة أخرى:")
        return

    if duel["challenger_id"] == user_id:
        await message.answer("❌ لا يمكنك تحدي نفسك! أرسل الرمز لصديقك.")
        return

    await state.clear()

    # Join the duel
    updated_duel = await join_duel(code, user_id)
    if not updated_duel:
        await message.answer("❌ حدث خطأ. حاول مرة أخرى.")
        return

    # Load questions
    questions = json.loads(updated_duel["questions_json"])
    duel_id = updated_duel["id"]
    subject = updated_duel["subject"]
    subj_label = "جميع المواد" if subject == "all" else subject_name(subject)

    # Notify challenger
    try:
        await message.bot.send_message(
            updated_duel["challenger_id"],
            f"⚔️ <b>انضم منافسك!</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"👤 {message.from_user.first_name} انضم للتحدي!\n"
            f"📚 المادة: {subj_label}\n\n"
            f"🚀 <b>التحدي يبدأ الآن!</b>",
            parse_mode="HTML"
        )
    except Exception:
        pass

    # Start duel for both players
    await _start_duel_for_player(
        message.bot, updated_duel["challenger_id"], duel_id, questions, subject
    )
    await _start_duel_for_player(
        message.bot, user_id, duel_id, questions, subject
    )

    await message.answer(
        f"⚔️ <b>التحدي يبدأ الآن!</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📚 المادة: {subj_label}\n"
        f"❓ {len(questions)} أسئلة | ⏱️ 20 ثانية لكل سؤال\n\n"
        f"حظاً موفقاً! 🍀",
        parse_mode="HTML"
    )


# ── Start duel for a player ──────────────────────────────────────────────────

async def _start_duel_for_player(bot: Bot, user_id: int, duel_id: int,
                                  questions: list, subject: str):
    """Initialize a duel session for one player and send the first question."""
    duel_sessions[user_id] = {
        "duel_id": duel_id,
        "questions": questions,
        "index": 0,
        "correct": 0,
        "wrong": 0,
        "start_time": time.time(),
        "subject": subject,
        "time_per_question": 20,
        "message_id": None,
    }

    # Send first question
    await _send_duel_question(bot, user_id)


async def _send_duel_question(bot: Bot, user_id: int):
    session = duel_sessions.get(user_id)
    if not session:
        return

    questions = session["questions"]
    idx = session["index"]
    total = len(questions)

    if idx >= total:
        await _finish_duel_for_player(bot, user_id)
        return

    q = questions[idx]
    text = (
        f"⚔️ التحدي — السؤال {idx + 1} من {total}\n"
        f"⏱️ مهلتك: 20 ثانية\n"
    )

    answer_buttons = _answer_buttons_only(q["id"], q["choices"])
    # Replace answer callback prefix with duel prefix
    duel_buttons = []
    for row in answer_buttons:
        duel_row = []
        for btn in row:
            cb = btn.callback_data
            if cb and cb.startswith("answer_"):
                # answer_QID_LETTER → duel_ans_QID_LETTER
                cb = cb.replace("answer_", "duel_ans_", 1)
            duel_row.append(InlineKeyboardButton(text=btn.text, callback_data=cb))
        duel_buttons.append(duel_row)

    # Remove report/fav buttons (last row)
    if duel_buttons and any("report" in (b.callback_data or "") or "fav" in (b.callback_data or "") for b in duel_buttons[-1]):
        duel_buttons.pop()

    keyboard = make_question_display_kb(q["question"], duel_buttons)

    try:
        msg = await bot.send_message(user_id, text, reply_markup=keyboard, parse_mode="HTML")
        session["message_id"] = msg.message_id
    except Exception:
        return

    # Start chrono timer
    _cancel_duel_chrono(user_id)
    task = asyncio.create_task(_duel_auto_skip(bot, user_id, 20))
    duel_chrono_tasks[user_id] = task


async def _duel_auto_skip(bot: Bot, user_id: int, seconds: int):
    """Auto-skip after timeout."""
    await asyncio.sleep(seconds)
    session = duel_sessions.get(user_id)
    if not session:
        return
    # Count as wrong
    session["wrong"] += 1
    session["index"] += 1

    # Try to edit old message
    try:
        await bot.edit_message_text(
            "⏰ انتهى الوقت! تم تخطي هذا السؤال.",
            chat_id=user_id,
            message_id=session.get("message_id")
        )
    except Exception:
        pass

    await _send_duel_question(bot, user_id)


# ── Handle duel answer ───────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("duel_ans_"))
async def duel_answer(callback: CallbackQuery):
    user_id = callback.from_user.id
    session = duel_sessions.get(user_id)
    if not session:
        await callback.answer("لا يوجد تحدٍّ نشط.", show_alert=True)
        return

    _cancel_duel_chrono(user_id)

    # Parse: duel_ans_QID_LETTER
    parts = callback.data.replace("duel_ans_", "").rsplit("_", 1)
    if len(parts) != 2:
        await callback.answer("خطأ في البيانات.")
        return

    q_id = int(parts[0])
    chosen = parts[1]

    questions = session["questions"]
    idx = session["index"]
    if idx >= len(questions):
        await callback.answer()
        return

    q = questions[idx]
    correct = q["correct"]

    if chosen == correct:
        session["correct"] += 1
        feedback = "✅ صحيح!"
    else:
        session["wrong"] += 1
        feedback = f"❌ خطأ! الإجابة: {correct}"

    session["index"] += 1

    await callback.answer(feedback)

    # Edit to show feedback briefly, then send next question
    try:
        await callback.message.edit_text(
            f"⚔️ السؤال {idx + 1} — {feedback}",
        )
    except Exception:
        pass

    # Small delay then next question
    await asyncio.sleep(0.5)
    await _send_duel_question(callback.bot, user_id)


# ── Finish duel for a player ─────────────────────────────────────────────────

async def _finish_duel_for_player(bot: Bot, user_id: int):
    session = duel_sessions.pop(user_id, None)
    _cancel_duel_chrono(user_id)
    if not session:
        return

    duel_id = session["duel_id"]
    correct = session["correct"]
    wrong = session["wrong"]
    total = correct + wrong
    score = int(score_percentage(correct, total))

    # Determine if challenger or opponent
    duel = await get_duel_by_id(duel_id)
    if not duel:
        return

    if user_id == duel["challenger_id"]:
        player = "challenger"
    else:
        player = "opponent"

    await update_duel_player_done(duel_id, player, score, correct)

    # Notify player their part is done
    try:
        await bot.send_message(
            user_id,
            f"⚔️ <b>أنهيت نصيبك!</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"✅ إجابات صحيحة: {correct}/{total}\n"
            f"📊 نتيجتك: {score}%\n\n"
            f"⏳ في انتظار خصمك...",
            parse_mode="HTML"
        )
    except Exception:
        pass

    # Check if both are done
    duel = await get_duel_by_id(duel_id)
    if duel["challenger_done"] and duel["opponent_done"]:
        await _announce_duel_results(bot, duel)
    else:
        # Start a 5-minute timeout for the other player
        asyncio.create_task(_duel_forfeit_timer(bot, duel_id, user_id))


async def _duel_forfeit_timer(bot: Bot, duel_id: int, finished_user_id: int):
    """If opponent doesn't finish in 5 minutes, they forfeit."""
    await asyncio.sleep(300)  # 5 minutes
    duel = await get_duel_by_id(duel_id)
    if not duel or duel["status"] == "finished":
        return
    # Check if still not done
    if not duel["challenger_done"] or not duel["opponent_done"]:
        # The player who didn't finish loses by forfeit
        if not duel["challenger_done"]:
            forfeit_id = duel["challenger_id"]
            await update_duel_player_done(duel_id, "challenger", 0, 0)
        else:
            forfeit_id = duel["opponent_id"]
            await update_duel_player_done(duel_id, "opponent", 0, 0)

        # Clean up their session
        duel_sessions.pop(forfeit_id, None)
        _cancel_duel_chrono(forfeit_id)

        try:
            await bot.send_message(
                forfeit_id,
                "⏰ انتهى الوقت! خسرت التحدي بالانسحاب.",
            )
        except Exception:
            pass

        duel = await get_duel_by_id(duel_id)
        await _announce_duel_results(bot, duel)


async def _announce_duel_results(bot: Bot, duel):
    """Announce duel results to both players."""
    duel_id = duel["id"]
    await finish_duel(duel_id)

    c_id = duel["challenger_id"]
    o_id = duel["opponent_id"]
    c_score = duel["challenger_score"]
    o_score = duel["opponent_score"]
    c_correct = duel["challenger_correct"]
    o_correct = duel["opponent_correct"]

    c_user = await get_user(c_id)
    o_user = await get_user(o_id)
    c_name = c_user["first_name"] if c_user else "اللاعب 1"
    o_name = o_user["first_name"] if o_user else "اللاعب 2"

    subject = duel["subject"]
    subj_label = "جميع المواد" if subject == "all" else subject_name(subject)

    # Determine winner
    if c_score > o_score:
        winner_name = c_name
        winner_id = c_id
        loser_id = o_id
        result_line = f"🏆 الفائز: {c_name}!"
    elif o_score > c_score:
        winner_name = o_name
        winner_id = o_id
        loser_id = c_id
        result_line = f"🏆 الفائز: {o_name}!"
    else:
        winner_id = None
        loser_id = None
        result_line = "🤝 تعادل!"

    # Bonus points for winner
    bonus_text = ""
    if winner_id:
        await add_bonus_points(winner_id, 30)
        bonus_text = f"\n🎁 حصل الفائز على 30 نقطة إضافية!"

    text = (
        f"⚔️ <b>نتيجة التحدي</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📚 المادة: {subj_label}\n\n"
        f"👤 {c_name}: {c_correct}/10 — {c_score}%\n"
        f"👤 {o_name}: {o_correct}/10 — {o_score}%\n\n"
        f"{result_line}"
        f"{bonus_text}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━"
    )

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔄 تحدٍّ جديد", callback_data="menu_duel")],
        [InlineKeyboardButton(text="🏠 القائمة الرئيسية", callback_data="back_main")],
    ])

    for uid in (c_id, o_id):
        try:
            await bot.send_message(uid, text, reply_markup=kb, parse_mode="HTML")
        except Exception:
            pass

    # Check badges for both players
    from handlers.badges import check_and_award_badges
    for uid in (c_id, o_id):
        try:
            await check_and_award_badges(uid, bot)
        except Exception:
            pass
