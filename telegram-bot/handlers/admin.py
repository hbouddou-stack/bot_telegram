import asyncio
from aiogram import Router, F, Bot
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    Message, CallbackQuery,
    InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile
)

import auth
import session_state
import student_buttons_state
from database import (
    get_global_admin_stats, get_stats_by_gender, get_top_error_questions,
    get_all_users, get_all_proposals_admin,
    update_proposal_full, get_proposal_by_id, get_proposals_count_by_status,
    get_user_count,
    get_user_count,
    get_all_feedback, get_feedback_count_by_type, get_feedback_by_type_and_status, update_feedback_status, get_feedback_by_id, get_all_user_ids,
    get_leaderboard, get_top_contributors, get_pending_reports, update_report_status,
    get_reports_count, log_moderation_action,
    get_all_admins, get_admin_by_id, add_admin, remove_admin, update_admin_role,
    set_course_visibility, set_student_button_visibility, get_moderation_logs, get_inbox_counts,
)
from keyboards import (
    admin_menu_kb, admin_manage_kb, admin_stats_menu_kb, back_main_kb, admin_back_kb,
    admin_proposal_action_kb, admin_proposal_view_kb,
    broadcast_options_kb, community_challenge_play_kb, admin_reports_list_kb,
    admin_inbox_kb, admin_sessions_subject_kb, admin_sessions_courses_kb,
    admin_student_buttons_kb, admin_edit_student_buttons_kb, admin_settings_menu_kb,
    admin_feedback_menu_kb, admin_feedback_action_kb, admin_feedback_status_menu_kb,
    admin_data_menu_kb,
)
from utils import subject_name, score_percentage
from data.data_manager import QUESTIONS_OFFICIELLES

TOTAL_QUESTIONS = len(QUESTIONS_OFFICIELLES)
router = Router()


def _get_gender_emoji(gender: str) -> str:
    if gender == "male":
        return "👦"
    elif gender == "female":
        return "👧"
    return "👤"


# ── FSM States ────────────────────────────────────────────────────────────────

class BroadcastState(StatesGroup):
    typing  = State()
    confirm = State()


class AdminProposalState(StatesGroup):
    reject_reason = State()
    star_feedback = State()
    mod_question  = State()
    mod_correct   = State()
    mod_feedback  = State()


class AdminFeedbackReplyState(StatesGroup):
    reply_text = State()

class AdminDataState(StatesGroup):
    waiting_for_csv = State()


class AdminMgmtState(StatesGroup):
    add_id      = State()
    add_role    = State()
    add_confirm = State()


# ── Role-choice keyboard (reused in add + change-role flows) ──────────────────

_ROLE_CHOICES_KB = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="🛡️ مدير احتياطي", callback_data="amgmt_role_backup_admin"),
        InlineKeyboardButton(text="✍️ مشرف تربوي",   callback_data="amgmt_role_moderator"),
    ],
    [InlineKeyboardButton(text="إلغاء ▶️", callback_data="admin_panel")],
])


# ── Admin Panel Entry ─────────────────────────────────────────────────────────

@router.message(Command("admin"))
async def cmd_admin(message: Message, state: FSMContext):
    bootstrapped = await auth.bootstrap_super_admin(
        message.from_user.id,
        message.from_user.username or "",
        message.from_user.first_name or "",
    )
    role = await auth.get_role(message.from_user.id)
    if not role:
        await message.answer("⛔ ليس لديك صلاحية الوصول لهذا الأمر.")
        return
    await state.clear()
    extra = "\n✅ تم تسجيلك تلقائياً كمدير عام!" if bootstrapped else ""
    label = auth.ROLE_LABEL.get(role, role)
    counts      = await get_inbox_counts()
    inbox_count = counts["proposals"] + counts["reports"]
    await message.answer(
        f"👑 لوحة الإدارة\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"مرحباً! دورك: <b>{label}</b>{extra}\n\n"
        "اختر إجراءً:",
        reply_markup=admin_menu_kb(role, inbox_count=inbox_count)
    )


@router.callback_query(F.data == "admin_panel")
async def admin_panel(callback: CallbackQuery, state: FSMContext):
    role = await auth.get_role(callback.from_user.id)
    if not role:
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    await state.clear()
    await callback.answer("تم التبديل إلى وضع الإدارة 👑", show_alert=True)
    label       = auth.ROLE_LABEL.get(role, role)
    counts      = await get_inbox_counts()
    inbox_count = counts["proposals"] + counts["reports"] + counts.get("feedback", 0)
    await callback.message.edit_text(
        f"👑 لوحة الإدارة\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"دورك: <b>{label}</b>\n\n"
        "اختر إجراءً:",
        reply_markup=admin_menu_kb(role, inbox_count=inbox_count)
    )


@router.callback_query(F.data == "admin_settings_menu")
async def admin_settings_menu(callback: CallbackQuery):
    if not await auth.is_super(callback.from_user.id):
        await callback.answer("⛔ هذا الخيار للمدير العام فقط.")
        return
    await callback.message.edit_text(
        "⚙️ الإعدادات والمشرفين\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "اختر القسم الذي تريد إدارته:",
        reply_markup=admin_settings_menu_kb()
    )


@router.callback_query(F.data == "admin_backup_db")
async def admin_backup_db(callback: CallbackQuery):
    if not await auth.is_super(callback.from_user.id):
        await callback.answer("⛔ هذا الخيار للمدير العام فقط.")
        return
    import os
    from database import DB_PATH
    if os.path.exists(DB_PATH):
        doc = FSInputFile(DB_PATH)
        await callback.message.answer_document(doc, caption="📦 نسخة احتياطية لقاعدة البيانات")
        await callback.answer("✅ تم إرسال النسخة بنجاح")
    else:
        await callback.answer("❌ لم يتم العثور على قاعدة البيانات!")


@router.callback_query(F.data == "admin_stats_menu")
async def admin_stats_menu(callback: CallbackQuery):
    if not await auth.is_super(callback.from_user.id):
        await callback.answer("⛔ هذا الخيار للمدير العام فقط.")
        return
    await callback.message.edit_text(
        "📈 مركز الإحصائيات\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "اختر نوع البيانات التي تريد عرضها:",
        reply_markup=admin_stats_menu_kb()
    )


# ── Stats (super/backup only) ─────────────────────────────────────────────────

@router.callback_query(F.data == "admin_stats")
async def admin_stats(callback: CallbackQuery):
    if not await auth.is_super(callback.from_user.id):
        await callback.answer("⛔ هذا الخيار للمدير العام فقط.")
        return
    stats = await get_global_admin_stats()
    if not stats:
        await callback.message.edit_text("لا توجد إحصائيات بعد.", reply_markup=back_main_kb())
        return
    s = stats[0]
    text = (
        "📈 الإحصائيات العامة\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"👥 إجمالي الطلاب: {s['total_users']}\n"
        f"📝 إجمالي الاختبارات: {s['total_exams']}\n"
        f"✅ إجمالي الإجابات الصحيحة: {s['total_correct']}\n"
        f"❌ إجمالي الإجابات الخاطئة: {s['total_wrong']}\n"
        f"📊 معدل النجاح الإجمالي: {s['avg_score']:.1f}%\n"
    )
    await callback.message.edit_text(text, reply_markup=admin_back_kb())


@router.callback_query(F.data == "admin_gender_stats")
async def admin_gender_stats(callback: CallbackQuery):
    if not await auth.is_super(callback.from_user.id):
        await callback.answer("⛔ هذا الخيار للمدير العام فقط.")
        return
    rows = await get_stats_by_gender()
    text = "👥 إحصائيات حسب الجنس\n━━━━━━━━━━━━━━━━━━━━━━\n"
    for r in rows:
        gender = "👦 ذكور" if r["gender"] == "male" else "👧 إناث" if r["gender"] == "female" else "❓ غير محدد"
        text += (
            f"\n{gender}:\n"
            f"  عدد الطلاب: {r['count']}\n"
            f"  اختبارات: {r['total_exams']}\n"
            f"  معدل النجاح: {r['avg_score']:.1f}%\n"
        )
    await callback.message.edit_text(text, reply_markup=admin_back_kb())


@router.callback_query(F.data == "admin_hard_subjects")
async def admin_hard_subjects(callback: CallbackQuery):
    if not await auth.is_super(callback.from_user.id):
        await callback.answer("⛔ هذا الخيار للمدير العام فقط.")
        return
    rows = await get_top_error_questions(limit=10)
    text = "📚 الأسئلة الأكثر خطأً (أصعب الأسئلة)\n━━━━━━━━━━━━━━━━━━━━━━\n"
    if not rows:
        text += "لا توجد بيانات بعد."
    else:
        for i, r in enumerate(rows, 1):
            text += f"\n{i}. سؤال #{r['question_id']} — {r['error_count']} خطأ\n"
    await callback.message.edit_text(text, reply_markup=admin_back_kb())


@router.callback_query(F.data == "admin_top_errors")
async def admin_top_errors(callback: CallbackQuery):
    if not await auth.is_super(callback.from_user.id):
        await callback.answer("⛔ هذا الخيار للمدير العام فقط.")
        return
    rows = await get_top_error_questions(limit=15)
    text = "❌ أكثر الأسئلة التي يُخطئ فيها الطلاب\n━━━━━━━━━━━━━━━━━━━━━━\n"
    if not rows:
        text += "لا توجد بيانات بعد."
    else:
        for i, r in enumerate(rows, 1):
            text += f"\n{i}. #{r['question_id']} — {r['error_count']} مرة خطأ\n"
    await callback.message.edit_text(text, reply_markup=admin_back_kb())


@router.callback_query(F.data == "admin_students")
async def admin_students(callback: CallbackQuery):
    if not await auth.is_super(callback.from_user.id):
        await callback.answer("⛔ هذا الخيار للمدير العام فقط.")
        return
    users = await get_all_users()
    if not users:
        await callback.message.edit_text("👤 لا يوجد طلاب مسجلون.", reply_markup=back_main_kb())
        return
    text = f"👤 قائمة الطلاب ({len(users)} طالب)\n━━━━━━━━━━━━━━━━━━━━━━\n"
    for i, u in enumerate(users[:15], 1):
        total = (u["correct_answers"] or 0) + (u["wrong_answers"] or 0)
        pct   = score_percentage(u["correct_answers"] or 0, total)
        gicon = "👦" if u["gender"] == "male" else "👧" if u["gender"] == "female" else "👤"
        text += (
            f"\n{i}. {gicon} {u['first_name']}\n"
            f"   📝 اختبارات: {u['exams_count'] or 0} | 📊 نجاح: {pct}%\n"
        )
    if len(users) > 15:
        text += f"\n... و{len(users) - 15} طالب آخر"
    await callback.message.edit_text(text, reply_markup=admin_back_kb())


@router.callback_query(F.data == "admin_leaderboard")
async def admin_leaderboard(callback: CallbackQuery):
    if not await auth.is_super(callback.from_user.id):
        await callback.answer("⛔ هذا الخيار للمدير العام فقط.")
        return
    await callback.message.edit_text(
        "🏆 <b>الترتيب الإداري</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "اختر نوع الترتيب:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🥇 ترتيب الإجابات الصحيحة", callback_data="admin_leaderboard_correct")],
            [InlineKeyboardButton(text="🌟 ترتيب المساهمات", callback_data="admin_leaderboard_contributions")],
            [InlineKeyboardButton(text="↩️ لوحة الإدارة", callback_data="admin_panel")],
        ]),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "admin_leaderboard_correct")
async def admin_leaderboard_correct(callback: CallbackQuery):
    if not await auth.is_super(callback.from_user.id):
        await callback.answer("⛔ هذا الخيار للمدير العام فقط.")
        return
    rows = await get_leaderboard(limit=15)
    medals = {1: "🥇", 2: "🥈", 3: "🥉"}
    text = "🥇 <b>ترتيب الإجابات الصحيحة</b>\n━━━━━━━━━━━━━━━━━━━━━━\n\n"
    if not rows or all(r["unique_correct"] == 0 for r in rows):
        text += "لا توجد بيانات بعد."
    else:
        for i, r in enumerate(rows, 1):
            medal  = medals.get(i, f"{i}.")
            gender = _get_gender_emoji(r.get("gender", ""))
            name   = r["first_name"] or "مجهول"
            uname  = f" (@{r['username']})" if r["username"] else ""
            score  = r["unique_correct"]
            text  += f"{medal} {gender} {name}{uname} — {score} / {TOTAL_QUESTIONS}\n"
    await callback.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🏆 ترتيب آخر", callback_data="admin_leaderboard")],
            [InlineKeyboardButton(text="↩️ لوحة الإدارة", callback_data="admin_panel")],
        ]),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "admin_leaderboard_contributions")
async def admin_leaderboard_contributions(callback: CallbackQuery):
    if not await auth.is_super(callback.from_user.id):
        await callback.answer("⛔ هذا الخيار للمدير العام فقط.")
        return
    contributors = await get_top_contributors(limit=15)
    medals = {1: "🥇", 2: "🥈", 3: "🥉"}
    text = "🌟 <b>ترتيب المساهمات</b>\n━━━━━━━━━━━━━━━━━━━━━━\n\n"
    if not contributors:
        text += "لا توجد مساهمات مقبولة بعد."
    else:
        for i, contrib in enumerate(contributors, 1):
            medal = medals.get(i, f"{i}.")
            gender = _get_gender_emoji(contrib.get("gender", ""))
            name = contrib.get("first_name") or f"المستخدم {contrib.get('user_id')}"
            normal = contrib.get("normal_count", 0)
            golden = contrib.get("golden_count", 0)
            text += f"{medal} {gender} {name}\n"
            text += f"   ✅ {normal} عادي"
            if golden > 0:
                text += f"  |  ⭐ {golden} ذهبي"
            text += "\n\n"
    await callback.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🏆 ترتيب آخر", callback_data="admin_leaderboard")],
            [InlineKeyboardButton(text="↩️ لوحة الإدارة", callback_data="admin_panel")],
        ]),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "admin_feedback")
async def admin_feedback(callback: CallbackQuery, state: FSMContext):
    if not await auth.is_super(callback.from_user.id):
        await callback.answer("⛔ هذا الخيار للمدير العام فقط.")
        return
    await state.clear()
    
    counts_db = await get_feedback_count_by_type()
    counts_dict = {row["feedback_type"]: row["unread_cnt"] for row in counts_db}
    
    await callback.message.edit_text(
        "📬 ملاحظات الطلاب\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "اختر القسم الذي تريد مراجعته:\n",
        reply_markup=admin_feedback_menu_kb(counts_dict)
    )

async def _show_feedback_item(callback: CallbackQuery, state: FSMContext, category: str, list_status: str, offset: int = 0):
    if not await auth.is_super(callback.from_user.id):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    await state.clear()
    
    feedbacks = await get_feedback_by_type_and_status(category, status=list_status)
    
    type_labels = {
        "problem":     "🚨 مشاكل",
        "improvement": "💡 تحسينات",
        "review":      "⭐ تقييمات",
    }
    label = type_labels.get(category, category)
    
    if not feedbacks:
        await callback.message.edit_text(
            f"{label}\n"
            "━━━━━━━━━━━━━━━━━━━━━━\n"
            "لا توجد ملاحظات في هذا القسم.",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="↩️ رجوع للقائمة", callback_data=f"admin_fb_cat_{category}")]
            ])
        )
        return

    total = len(feedbacks)
    offset = max(0, min(offset, total - 1))
    f = feedbacks[offset]
    
    name  = f["first_name"] or "مجهول"
    uname = f"@{f['username']}" if f["username"] else ""
    date  = (f["created_at"] or "")[:10]
    
    text = (
        f"{label} [{offset + 1}/{total}]\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"👤 الطالب: {name} {uname}\n"
        f"📅 التاريخ: {date}\n\n"
        f"💬 <b>الرسالة:</b>\n{f['content']}\n"
    )
    if f['status'] == 'replied' and f.get('admin_reply'):
        text += f"\n<b>رد الإدارة:</b>\n{f['admin_reply']}"
    
    await callback.message.edit_text(
        text, 
        reply_markup=admin_feedback_action_kb(f['id'], idx=offset, total=total, category=category, msg_status=f['status'], list_status=list_status),
        parse_mode="HTML"
    )

@router.callback_query(F.data.startswith("admin_fb_cat_"))
async def admin_feedback_cat(callback: CallbackQuery, state: FSMContext):
    category = callback.data.replace("admin_fb_cat_", "")
    type_labels = {
        "problem":     "🚨 مشاكل",
        "improvement": "💡 تحسينات",
        "review":      "⭐ تقييمات",
    }
    label = type_labels.get(category, category)
    
    await callback.message.edit_text(
        f"{label}\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "اختر تصنيف الرسائل:\n",
        reply_markup=admin_feedback_status_menu_kb(category)
    )

@router.callback_query(F.data.startswith("admin_fb_nav_"))
async def admin_feedback_nav(callback: CallbackQuery, state: FSMContext):
    parts = callback.data.split("_")
    category = parts[3]
    list_status = parts[4]
    offset = int(parts[5])
    await _show_feedback_item(callback, state, category, list_status, offset=offset)

@router.callback_query(F.data.startswith("admin_fb_read_"))
async def admin_feedback_read(callback: CallbackQuery, state: FSMContext):
    if not await auth.is_super(callback.from_user.id):
        return
    parts = callback.data.replace("admin_fb_read_", "").split("_")
    fb_id = int(parts[0])
    list_status = parts[1] if len(parts) > 1 else "pending"
    
    f = await get_feedback_by_id(fb_id)
    if not f:
        await callback.answer("الملاحظة غير موجودة.")
        return
    
    await update_feedback_status(fb_id, "reviewed", "")
    await log_moderation_action(callback.from_user.id, callback.from_user.username or "", "review", "feedback", fb_id, "")
    await callback.answer("✅ تم تحديدها كمقروءة")
    await _show_feedback_item(callback, state, f['feedback_type'], list_status, offset=0)

@router.callback_query(F.data.startswith("admin_fb_reply_"))
async def admin_feedback_reply_start(callback: CallbackQuery, state: FSMContext):
    if not await auth.is_super(callback.from_user.id):
        return
    parts = callback.data.replace("admin_fb_reply_", "").split("_")
    fb_id = int(parts[0])
    list_status = parts[1] if len(parts) > 1 else "pending"
    
    f = await get_feedback_by_id(fb_id)
    if not f:
        return
    
    await state.set_state(AdminFeedbackReplyState.reply_text)
    await state.update_data(feedback_id=fb_id, user_id=f['user_id'], category=f['feedback_type'], list_status=list_status)
    
    await callback.message.edit_text(
        "💬 <b>الرد على الطالب:</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "اكتب رسالتك وسيتلقاها الطالب مباشرة.\n\n"
        "أرسل /cancel للإلغاء.",
        parse_mode="HTML"
    )

@router.message(AdminFeedbackReplyState.reply_text)
async def admin_feedback_reply_text(message: Message, state: FSMContext):
    if not await auth.is_super(message.from_user.id):
        return
    
    if message.text.strip() == "/cancel":
        await state.clear()
        await message.answer("❌ تم الإلغاء.", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="↩️ رجوع للتصنيفات", callback_data="admin_feedback")]]))
        return
        
    data = await state.get_data()
    fb_id = data["feedback_id"]
    user_id = data["user_id"]
    category = data["category"]
    list_status = data.get("list_status", "pending")
    reply_msg = message.text.strip()
    
    await update_feedback_status(fb_id, "replied", reply_msg)
    await log_moderation_action(message.from_user.id, message.from_user.username or "", "reply", "feedback", fb_id, reply_msg)
    
    try:
        await message.bot.send_message(
            user_id,
            f"🔔 <b>رد من الإدارة بخصوص ملاحظتك:</b>\n\n"
            f"{reply_msg}",
            parse_mode="HTML"
        )
    except Exception:
        pass
        
    await state.clear()
    
    # Send a new message instead of editing, because we are in a message handler
    await message.answer(
        "✅ تم إرسال الرد وتحديد الملاحظة كمقروءة.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="↩️ رجوع للملاحظات", callback_data=f"admin_fb_nav_{category}_{list_status}_0")]
        ])
    )


# ── إدارة البيانات (CSV) ──────────────────────────────────────────────────────

from aiogram.types import FSInputFile
import os
import data.data_manager as dm

@router.callback_query(F.data == "admin_data_menu")
async def admin_data_menu(callback: CallbackQuery):
    if not await auth.is_super(callback.from_user.id):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    await callback.message.edit_text(
        "📦 <b>إدارة البيانات (CSV)</b>\n\n"
        "يمكنك تحميل ملف الأسئلة الحالي أو رفع ملف جديد لتحديث البيانات.",
        reply_markup=admin_data_menu_kb(),
        parse_mode="HTML"
    )

@router.callback_query(F.data == "admin_data_export")
async def admin_data_export(callback: CallbackQuery):
    if not await auth.is_super(callback.from_user.id):
        return
    csv_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'questions.csv')
    if os.path.exists(csv_path):
        doc = FSInputFile(csv_path)
        await callback.message.answer_document(doc, caption="ملف الأسئلة الحالي (questions.csv)")
    else:
        await callback.answer("الملف غير موجود!", show_alert=True)
    await callback.answer()

@router.callback_query(F.data == "admin_data_import")
async def admin_data_import_start(callback: CallbackQuery, state: FSMContext):
    if not await auth.is_super(callback.from_user.id):
        return
    await state.set_state(AdminDataState.waiting_for_csv)
    await callback.message.edit_text(
        "📤 <b>رفع ملف جديد (Importer)</b>\n\n"
        "يرجى إرسال ملف بصيغة <code>.csv</code> يحتوي على البيانات الجديدة.\n"
        "أرسل /cancel للإلغاء.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="↩️ رجوع", callback_data="admin_data_menu")]
        ]),
        parse_mode="HTML"
    )

@router.callback_query(F.data == "admin_data_gsync")
async def admin_data_gsync(callback: CallbackQuery):
    if not await auth.is_super(callback.from_user.id):
        return
    await callback.message.edit_text(
        "🔄 <b>مزامنة Google Sheets</b>\n\n"
        "هذه الميزة ستسمح لك بربط البوت بملف Google Sheets مباشرة.\n"
        "لإعدادها، ستحتاج إلى:\n"
        "1. إنشاء حساب Google Service Account.\n"
        "2. مشاركة ملف Sheets مع الإيميل الخاص بالحساب.\n"
        "3. وضع مفاتيح API في إعدادات البوت.\n\n"
        "<i>(سيتم تفعيل هذه الميزة لاحقاً بناءً على طلبك)</i>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="↩️ رجوع", callback_data="admin_data_menu")]
        ]),
        parse_mode="HTML"
    )

@router.message(AdminDataState.waiting_for_csv, F.document)
async def admin_data_csv_upload(message: Message, state: FSMContext):
    doc = message.document
    if not doc.file_name.endswith('.csv'):
        await message.answer("يرجى إرسال ملف بصيغة .csv حصراً.")
        return
        
    csv_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'questions.csv')
    
    file_info = await message.bot.get_file(doc.file_id)
    await message.bot.download_file(file_info.file_path, destination=csv_path)
    
    dm.load_data()
    
    await state.clear()
    await message.answer("✅ تم تحديث البيانات بنجاح! تم تحميل الأسئلة الجديدة.", 
                         reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                             [InlineKeyboardButton(text="↩️ رجوع للإعدادات", callback_data="admin_settings_menu")]
                         ]))

# ── البريد (Inbox) ─────────────────────────────────────────────────────────────

@router.callback_query(F.data == "admin_inbox")
async def admin_inbox(callback: CallbackQuery):
    if not await auth.is_any_admin(callback.from_user.id):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    counts = await get_inbox_counts()
    total  = counts["proposals"] + counts["reports"] + counts.get("feedback", 0)
    text = (
        "📮 البريد الوارد\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📬 غير معالج: {total} رسالة\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "اختر القسم:"
    )
    await callback.message.edit_text(text, reply_markup=admin_inbox_kb(counts))


# ── Proposals Management (moderator+) ─────────────────────────────────────────

_STATUS_ICONS = {
    "pending":           "⏳",
    "accepted":          "✅",
    "rejected":          "❌",
    "accepted_modified": "✅🔧",
}
_STATUS_LABELS = {
    "pending":           "بانتظار المراجعة",
    "accepted":          "مقبولة",
    "rejected":          "مرفوضة",
    "accepted_modified": "مقبولة مع تعديل",
}


def _proposal_text(p, idx: int = 0, total: int = 1) -> str:
    status    = p["status"]
    icon      = _STATUS_ICONS.get(status, "❓")
    label     = _STATUS_LABELS.get(status, status)
    author    = p["first_name"] or "مجهول"
    if p["username"]:
        author += f" (@{p['username']})"
    star_line = "⭐ <b>مساهمة مميزة</b>\n" if p["is_starred"] else ""
    text = (
        f"📝 اقتراح [{idx + 1}/{total}] — {icon} {label}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"{star_line}"
        f"👤 المقترِح: {author}\n"
        f"📚 المادة: {subject_name(p['subject'])}\n"
        f"📌 الموضوع: {p['topic'] or '—'}\n"
        f"📖 الدرس: {p['lesson'] or '—'}\n"
        f"📅 التاريخ: {(p['created_at'] or '')[:10]}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"❓ <b>السؤال:</b>\n{p['question']}\n\n"
        f"A. {p['choice_a']}\n"
        f"B. {p['choice_b']}\n"
        f"C. {p['choice_c']}\n"
        f"D. {p['choice_d']}\n\n"
        f"✅ الإجابة الصحيحة: <b>{p['correct_answer']}</b>\n"
    )
    if p["admin_feedback"]:
        text += f"\n💬 ملاحظة الإدارة: {p['admin_feedback']}\n"
    if p["rejection_reason"]:
        text += f"\n📝 سبب الرفض: {p['rejection_reason']}\n"
    if status == "accepted_modified" and p["modified_question"]:
        text += (
            f"\n✏️ <b>النسخة المعدّلة:</b>\n{p['modified_question']}\n"
            f"✅ الإجابة الصحيحة المعدّلة: <b>{p['modified_correct_answer']}</b>\n"
        )
    return text


async def _notify_student(bot: Bot, user_id: int, text: str):
    try:
        await bot.send_message(user_id, text)
    except Exception:
        pass


async def _show_proposals(callback: CallbackQuery, state: FSMContext, offset: int = 0):
    if not await auth.is_any_admin(callback.from_user.id):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    await state.clear()
    proposals = await get_all_proposals_admin()
    counts    = await get_proposals_count_by_status()
    pending   = counts.get("pending", 0)
    accepted  = counts.get("accepted", 0) + counts.get("accepted_modified", 0)
    rejected  = counts.get("rejected", 0)

    if not proposals:
        await callback.message.edit_text(
            "📝 مراجعة الاقتراحات\n"
            "━━━━━━━━━━━━━━━━━━━━━━\n"
            "لم يصل أي اقتراح بعد.",
            reply_markup=back_main_kb()
        )
        return

    total  = len(proposals)
    offset = max(0, min(offset, total - 1))
    p      = proposals[offset]
    status = p["status"]

    text  = _proposal_text(p, idx=offset, total=total)
    text += (
        f"\n━━━━━━━━━━━━━━━━━━━━━━\n"
        f"⏳ معلقة: {pending} | ✅ مقبولة: {accepted} | ❌ مرفوضة: {rejected}"
    )

    if status == "pending":
        kb = admin_proposal_action_kb(p["id"], idx=offset, total=total)
    else:
        kb = admin_proposal_view_kb(p["id"], idx=offset, total=total)

    await callback.message.edit_text(text, reply_markup=kb)


@router.callback_query(F.data == "admin_proposals")
async def admin_proposals(callback: CallbackQuery, state: FSMContext):
    await _show_proposals(callback, state, offset=0)


@router.callback_query(F.data.startswith("admin_prop_nav_"))
async def admin_proposals_nav(callback: CallbackQuery, state: FSMContext):
    if not await auth.is_any_admin(callback.from_user.id):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    try:
        offset = int(callback.data.replace("admin_prop_nav_", ""))
    except ValueError:
        offset = 0
    await _show_proposals(callback, state, offset=offset)


# ── Accept Normal (direct) ────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("prop_accept_normal_"))
async def accept_proposal_normal(callback: CallbackQuery, state: FSMContext):
    if not await auth.is_any_admin(callback.from_user.id):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    prop_id = int(callback.data.replace("prop_accept_normal_", ""))
    p = await get_proposal_by_id(prop_id)
    if not p:
        await callback.answer("لم يعد هذا الاقتراح موجوداً.")
        return
    await update_proposal_full(prop_id, status="accepted")
    await log_moderation_action(
        callback.from_user.id, callback.from_user.username or "",
        "accept_normal", "proposal", prop_id, ""
    )
    await _notify_student(
        callback.bot, p["user_id"],
        "🎉 تهانينا!\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"تم قبول سؤالك المقترح 👨‍🎓 في مادة <b>{subject_name(p['subject'])}</b>:\n\n"
        f"❓ {p['question']}\n\n"
        "سؤالك الآن جزء من بنك الأسئلة الرسمي! شكراً على مساهمتك 🌟"
    )
    await callback.answer("✅ تم قبول الاقتراح كمساهمة عادية!")
    await _show_proposals(callback, state, 0)


# ── Accept Star (FSM for feedback message) ────────────────────────────────────

@router.callback_query(F.data.startswith("prop_accept_star_"))
async def accept_proposal_star_start(callback: CallbackQuery, state: FSMContext):
    if not await auth.is_any_admin(callback.from_user.id):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    prop_id = int(callback.data.replace("prop_accept_star_", ""))
    p = await get_proposal_by_id(prop_id)
    if not p:
        await callback.answer("الاقتراح غير موجود.")
        return
    await state.set_state(AdminProposalState.star_feedback)
    await state.update_data(proposal_id=prop_id, user_id=p["user_id"],
                            question=p["question"], subject=p["subject"])
    await callback.message.edit_text(
        f"⭐ قبول مميز — الاقتراح #{prop_id}\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "✏️ اكتب ملاحظتك التشجيعية للطالب:\n\n"
        "مثال: «سؤال ممتاز يقيس الفهم العميق للمادة!»\n\n"
        "أو أرسل /skip لقبول بدون ملاحظة."
    )


@router.message(AdminProposalState.star_feedback)
async def accept_proposal_star_feedback(message: Message, state: FSMContext):
    if not await auth.is_any_admin(message.from_user.id):
        return
    data     = await state.get_data()
    prop_id  = data["proposal_id"]
    feedback = "" if message.text.strip() == "/skip" else message.text.strip()
    await update_proposal_full(prop_id, status="accepted", is_starred=1, admin_feedback=feedback)
    await log_moderation_action(
        message.from_user.id, message.from_user.username or "",
        "accept_star", "proposal", prop_id, feedback
    )
    notify_text = (
        "⭐ تهانينا! سؤالك نال تمييزاً خاصاً كمساهمة مميزة!\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"❓ {data['question']}\n\n"
    )
    if feedback:
        notify_text += f"💬 <b>ملاحظة الإدارة:</b>\n{feedback}\n\n"
    notify_text += "أنت نموذج يُحتذى به في المساهمة التعليمية! 🌟🌟"
    await _notify_student(message.bot, data["user_id"], notify_text)
    await state.clear()
    role = await auth.get_role(message.from_user.id)
    await message.answer(
        f"⭐ تم قبول الاقتراح #{prop_id} كمساهمة مميزة وإخطار الطالب.",
        reply_markup=admin_menu_kb(role)
    )


# ── Reject with Reason (FSM) ──────────────────────────────────────────────────

@router.callback_query(F.data.startswith("prop_reject_"))
async def reject_proposal_start(callback: CallbackQuery, state: FSMContext):
    if not await auth.is_any_admin(callback.from_user.id):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    prop_id = int(callback.data.replace("prop_reject_", ""))
    p = await get_proposal_by_id(prop_id)
    if not p:
        await callback.answer("الاقتراح غير موجود.")
        return
    await state.set_state(AdminProposalState.reject_reason)
    await state.update_data(proposal_id=prop_id, user_id=p["user_id"],
                            question=p["question"], subject=p["subject"])
    HINT = (
        "أمثلة على أسباب الرفض:\n"
        "• خطأ في الإجابة الصحيحة\n"
        "• السؤال غير واضح أو مبهم\n"
        "• سؤال مكرر موجود بالفعل\n"
        "• هذا السؤال خارج نطاق المنهج\n"
        "• صياغة غير دقيقة\n"
    )
    await callback.message.edit_text(
        f"❌ رفض الاقتراح #{prop_id}\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "✏️ اكتب سبب الرفض (سيُرسَل للطالب):\n\n"
        f"{HINT}"
        "أو أرسل /skip لرفض بدون سبب."
    )


@router.message(AdminProposalState.reject_reason)
async def reject_proposal_reason(message: Message, state: FSMContext):
    if not await auth.is_any_admin(message.from_user.id):
        return
    data    = await state.get_data()
    prop_id = data["proposal_id"]
    reason  = "" if message.text.strip() == "/skip" else message.text.strip()
    await update_proposal_full(prop_id, status="rejected", rejection_reason=reason)
    await log_moderation_action(
        message.from_user.id, message.from_user.username or "",
        "reject", "proposal", prop_id, reason
    )
    notify_text = (
        "😔 نأسف لإخبارك أنه تم رفض سؤالك المقترح:\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"❓ {data['question']}\n\n"
    )
    if reason:
        notify_text += (
            f"📝 <b>سبب الرفض:</b>\n{reason}\n\n"
            "هذه الملاحظة لمساعدتك على تحسين اقتراحاتك القادمة. "
            "نشجعك على الاستمرار في المساهمة! 💪"
        )
    else:
        notify_text += "نشجعك على مواصلة الاقتراحات — كل محاولة تُحسّن الأخرى! 💪"
    await _notify_student(message.bot, data["user_id"], notify_text)
    await state.clear()
    role = await auth.get_role(message.from_user.id)
    await message.answer(
        f"✅ تم رفض الاقتراح #{prop_id}"
        + (" مع إرسال السبب للطالب." if reason else "."),
        reply_markup=admin_menu_kb(role)
    )


# ── Edit & Accept (FSM) ───────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("prop_edit_"))
async def edit_proposal_start(callback: CallbackQuery, state: FSMContext):
    if not await auth.is_any_admin(callback.from_user.id):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    prop_id = int(callback.data.replace("prop_edit_", ""))
    p = await get_proposal_by_id(prop_id)
    if not p:
        await callback.answer("الاقتراح غير موجود.")
        return
    await state.set_state(AdminProposalState.mod_question)
    await state.update_data(
        proposal_id=prop_id, user_id=p["user_id"],
        orig_question=p["question"], subject=p["subject"],
        choice_a=p["choice_a"], choice_b=p["choice_b"],
        choice_c=p["choice_c"], choice_d=p["choice_d"],
        correct_answer=p["correct_answer"],
    )
    await callback.message.edit_text(
        f"✏️ تعديل وقبول السؤال #{prop_id}\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"<b>السؤال الأصلي:</b>\n{p['question']}\n\n"
        "✏️ أرسل نص السؤال المعدّل:\n"
        "(أو أرسل /keep للاحتفاظ بالنص الأصلي)"
    )


@router.message(AdminProposalState.mod_question)
async def edit_proposal_question(message: Message, state: FSMContext):
    if not await auth.is_any_admin(message.from_user.id):
        return
    data  = await state.get_data()
    text  = message.text.strip()
    mod_q = data["orig_question"] if text == "/keep" else text
    await state.update_data(mod_question=mod_q)
    await state.set_state(AdminProposalState.mod_correct)
    kb = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="A", callback_data="prop_mod_c_A"),
        InlineKeyboardButton(text="B", callback_data="prop_mod_c_B"),
        InlineKeyboardButton(text="C", callback_data="prop_mod_c_C"),
        InlineKeyboardButton(text="D", callback_data="prop_mod_c_D"),
    ]])
    choices_text = (
        f"A. {data['choice_a']}\n"
        f"B. {data['choice_b']}\n"
        f"C. {data['choice_c']}\n"
        f"D. {data['choice_d']}\n"
    )
    await message.answer(
        f"<b>السؤال المعدّل:</b>\n{mod_q}\n\n{choices_text}\n"
        "اختر الإجابة الصحيحة:",
        reply_markup=kb
    )


@router.callback_query(F.data.startswith("prop_mod_c_"), AdminProposalState.mod_correct)
async def edit_proposal_correct(callback: CallbackQuery, state: FSMContext):
    if not await auth.is_any_admin(callback.from_user.id):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    letter = callback.data.replace("prop_mod_c_", "")
    await state.update_data(mod_correct=letter)
    await state.set_state(AdminProposalState.mod_feedback)
    await callback.message.edit_text(
        f"✅ الإجابة الصحيحة المختارة: <b>{letter}</b>\n\n"
        "💬 هل تريد إضافة ملاحظة تشجيعية للطالب؟\n"
        "(أرسل النص أو /skip للتخطي)"
    )


@router.message(AdminProposalState.mod_feedback)
async def edit_proposal_feedback(message: Message, state: FSMContext):
    if not await auth.is_any_admin(message.from_user.id):
        return
    data     = await state.get_data()
    prop_id  = data["proposal_id"]
    feedback = "" if message.text.strip() == "/skip" else message.text.strip()
    mod_q    = data["mod_question"]
    mod_c    = data["mod_correct"]
    await update_proposal_full(
        prop_id,
        status="accepted_modified",
        modified_question=mod_q,
        modified_correct_answer=mod_c,
        admin_feedback=feedback,
    )
    await log_moderation_action(
        message.from_user.id, message.from_user.username or "",
        "accept_modified", "proposal", prop_id,
        f"Q: {mod_q[:80]} | Correct: {mod_c}"
    )
    notify_text = (
        "🎉 تهانينا! تم قبول سؤالك المقترح مع بعض التعديلات:\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"❓ <b>النسخة المعدّلة:</b>\n{mod_q}\n\n"
        f"✅ الإجابة الصحيحة: <b>{mod_c}</b>\n"
    )
    if feedback:
        notify_text += f"\n💬 <b>ملاحظة الإدارة:</b>\n{feedback}\n"
    notify_text += "\nشكراً على مساهمتك القيّمة! 🌟"
    await _notify_student(message.bot, data["user_id"], notify_text)
    await state.clear()
    role = await auth.get_role(message.from_user.id)
    await message.answer(
        f"✅ تم قبول الاقتراح #{prop_id} بتعديل وإخطار الطالب.",
        reply_markup=admin_menu_kb(role)
    )


# ── Reports (moderator+) ──────────────────────────────────────────────────────

@router.callback_query(F.data == "admin_reports")
async def admin_reports(callback: CallbackQuery):
    if not await auth.is_any_admin(callback.from_user.id):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    reports = await get_pending_reports(limit=20)
    counts  = await get_reports_count()
    pending = counts.get("pending", 0)
    done    = counts.get("reviewed", 0)
    REPORT_TYPES  = {
        "err":     "خطأ في المحتوى",
        "wrong":   "إجابة خاطئة",
        "dup":     "سؤال مكرر",
        "unclear": "سؤال غير واضح",
        "other":   "أخرى",
    }
    TARGET_LABELS = {"official": "سؤال رسمي", "proposal": "مساهمة طالب"}
    text = (
        "🚨 مركز الإبلاغات\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"⏳ معلق: {pending} | ✅ تمت مراجعته: {done}\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
    )
    if not reports:
        text += "لا توجد إبلاغات جديدة. 🎉"
    else:
        for r in reports:
            rtype  = REPORT_TYPES.get(r["report_type"], r["report_type"])
            target = TARGET_LABELS.get(r["target"], r["target"])
            name   = r["first_name"] or "مجهول"
            uname  = f"@{r['username']}" if r["username"] else ""
            date   = (r["created_at"] or "")[:10]
            text  += (
                f"\n🔴 #{r['id']} — {rtype}\n"
                f"   {target} #{r['question_id']} | {name} {uname} [{date}]\n"
            )
    await callback.message.edit_text(text, reply_markup=admin_reports_list_kb(reports))


@router.callback_query(F.data.startswith("admin_rpt_done_"))
async def admin_report_done(callback: CallbackQuery):
    if not await auth.is_any_admin(callback.from_user.id):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    report_id = int(callback.data.replace("admin_rpt_done_", ""))
    await update_report_status(report_id, "reviewed")
    await log_moderation_action(
        callback.from_user.id, callback.from_user.username or "",
        "review_report", "report", report_id, ""
    )
    await callback.answer("✅ تم وضع علامة «تمت المراجعة» على هذا الإبلاغ.")
    await admin_reports(callback)


# ── Session Management (super only) — by subject ─────────────────────────────

from data.data_manager import COURSES_BY_SUBJECT as _CBS
_SUBJ_SHORT_ADMIN = {"fiqh": "الفقه", "sira": "السيرة", "nahw": "النحو", "tajweed": "التجويد", "aqeeda": "العقيدة"}


@router.callback_query(F.data == "admin_sessions")
async def admin_sessions(callback: CallbackQuery):
    if not await auth.is_super(callback.from_user.id):
        await callback.answer("⛔ هذا الخيار للمدير العام فقط.")
        return
    hidden        = session_state.get_hidden()
    total_courses = sum(len(v) for v in _CBS.values())
    visible_count = total_courses - len(hidden)
    await callback.message.edit_text(
        "⚙️ إدارة الجلسات (الدروس)\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"👁️ مرئي: {visible_count}  |  🚫 مخفي: {len(hidden)}\n\n"
        "اختر المادة لإدارة دروسها:",
        reply_markup=admin_sessions_subject_kb()
    )


@router.callback_query(F.data.startswith("admin_sess_subj_"))
async def admin_sess_subject(callback: CallbackQuery):
    if not await auth.is_super(callback.from_user.id):
        await callback.answer("⛔ هذا الخيار للمدير العام فقط.")
        return
    subject  = callback.data.replace("admin_sess_subj_", "")
    hidden   = session_state.get_hidden()
    courses  = _CBS.get(subject, [])
    name_ar  = _SUBJ_SHORT_ADMIN.get(subject, subject)
    hidden_n = sum(1 for c in courses if c["course_number"] in hidden)
    await callback.message.edit_text(
        f"⚙️ إدارة جلسات {name_ar}\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"👁️ مرئي: {len(courses) - hidden_n}  |  🚫 مخفي: {hidden_n}\n\n"
        "اضغط على درس للتبديل بين الإظهار والإخفاء:",
        reply_markup=admin_sessions_courses_kb(subject, hidden)
    )


@router.callback_query(F.data.startswith("admin_sess_toggle_"))
async def admin_sess_toggle(callback: CallbackQuery):
    if not await auth.is_super(callback.from_user.id):
        await callback.answer("⛔ هذا الخيار للمدير العام فقط.")
        return
    rest    = callback.data.replace("admin_sess_toggle_", "")
    parts   = rest.rsplit("_", 1)
    subject = parts[0]
    cn      = int(parts[1])

    currently  = session_state.is_hidden(cn)
    new_hidden = not currently
    session_state.set_hidden(cn, new_hidden)
    await set_course_visibility(cn, new_hidden)
    action = "إخفاء" if new_hidden else "إظهار"
    await log_moderation_action(
        callback.from_user.id, callback.from_user.username or "",
        action, "course", cn, f"course_number={cn}"
    )
    await callback.answer(
        f"{'🚫 تم الإخفاء' if new_hidden else '👁️ تم الإظهار'} — الدرس {cn}"
    )
    hidden   = session_state.get_hidden()
    courses  = _CBS.get(subject, [])
    name_ar  = _SUBJ_SHORT_ADMIN.get(subject, subject)
    hidden_n = sum(1 for c in courses if c["course_number"] in hidden)
    await callback.message.edit_text(
        f"⚙️ إدارة جلسات {name_ar}\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"👁️ مرئي: {len(courses) - hidden_n}  |  🚫 مخفي: {hidden_n}\n\n"
        "اضغط على درس للتبديل بين الإظهار والإخفاء:",
        reply_markup=admin_sessions_courses_kb(subject, hidden)
    )


# ── Student Menu Button Management (super only) ────────────────────────────────

@router.callback_query(F.data == "admin_buttons_menu")
async def admin_buttons_menu(callback: CallbackQuery):
    if not await auth.is_super(callback.from_user.id):
        await callback.answer("⛔ هذا الخيار للمدير العام فقط.")
        return
    hidden_buttons = student_buttons_state.get_hidden()
    total = len(student_buttons_state.AVAILABLE_BUTTONS)
    visible_count = total - len(hidden_buttons)
    
    await callback.message.edit_text(
        "📋 إدارة أزرار القائمة الرئيسية للطلاب\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"👁️ مرئي: {visible_count}  |  🚫 مخفي: {len(hidden_buttons)}\n\n"
        "اضغط أدناه لتعديل الأزرار:",
        reply_markup=admin_student_buttons_kb()
    )


@router.callback_query(F.data == "admin_edit_buttons")
async def admin_edit_buttons(callback: CallbackQuery):
    if not await auth.is_super(callback.from_user.id):
        await callback.answer("⛔ هذا الخيار للمدير العام فقط.")
        return
    hidden_buttons = student_buttons_state.get_hidden()
    await callback.message.edit_text(
        "⚙️ إدارة أزرار القائمة الرئيسية\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "اضغط على أي زر للتبديل بين الإظهار والإخفاء:",
        reply_markup=admin_edit_student_buttons_kb(hidden_buttons)
    )


@router.callback_query(F.data.startswith("admin_toggle_button_"))
async def admin_toggle_button(callback: CallbackQuery):
    if not await auth.is_super(callback.from_user.id):
        await callback.answer("⛔ هذا الخيار للمدير العام فقط.")
        return
    
    button_id = callback.data.replace("admin_toggle_button_", "")
    
    if button_id not in student_buttons_state.AVAILABLE_BUTTONS:
        await callback.answer("❌ الزر غير موجود")
        return
    
    currently = student_buttons_state.is_hidden(button_id)
    new_hidden = not currently
    student_buttons_state.set_hidden(button_id, new_hidden)
    await set_student_button_visibility(button_id, new_hidden)
    
    action = "إخفاء" if new_hidden else "إظهار"
    button_text = student_buttons_state.AVAILABLE_BUTTONS[button_id]["text"]
    
    await log_moderation_action(
        callback.from_user.id, callback.from_user.username or "",
        action, "student_button", button_id, f"button={button_id}"
    )
    
    await callback.answer(
        f"{'🚫 تم الإخفاء' if new_hidden else '👁️ تم الإظهار'} — {button_text}"
    )
    
    hidden_buttons = student_buttons_state.get_hidden()
    await callback.message.edit_text(
        "⚙️ إدارة أزرار القائمة الرئيسية\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "اضغط على أي زر للتبديل بين الإظهار والإخفاء:",
        reply_markup=admin_edit_student_buttons_kb(hidden_buttons)
    )


# ── Moderation Logs (super only) ─────────────────────────────────────────────

@router.callback_query(F.data == "admin_logs")
async def admin_logs(callback: CallbackQuery):
    if not await auth.is_super(callback.from_user.id):
        await callback.answer("⛔ هذا الخيار للمدير العام فقط.")
        return
    logs = await get_moderation_logs(limit=25)
    ACTION_LABELS = {
        "accept_normal":   "قبول عادي",
        "accept_star":     "قبول مميز ⭐",
        "accept_modified": "قبول مع تعديل",
        "reject":          "رفض",
        "review_report":   "مراجعة إبلاغ",
        "add_admin":       "إضافة مشرف",
        "remove_admin":    "حذف مشرف",
        "إخفاء":           "إخفاء درس 🚫",
        "إظهار":           "إظهار درس 👁️",
        "star_accept":     "قبول مميز ⭐",
        "accept":          "قبول",
    }
    text = "📋 سجل الإجراءات الأخيرة\n━━━━━━━━━━━━━━━━━━━━━━\n"
    if not logs:
        text += "لا توجد سجلات بعد."
    else:
        for lg in logs:
            admin_name = f"@{lg['admin_username']}" if lg["admin_username"] else f"#{lg['admin_id']}"
            action     = ACTION_LABELS.get(lg["action"], lg["action"])
            date       = (lg["created_at"] or "")[:16].replace("T", " ")
            details    = f" — {lg['details'][:40]}" if lg["details"] else ""
            text      += f"\n🔹 {admin_name} → {action}{details}\n   📅 {date}\n"
    if len(text) > 4000:
        text = text[:3990] + "\n..."
    await callback.message.edit_text(text, reply_markup=admin_back_kb())


# ── Broadcast (super/backup only) ─────────────────────────────────────────────

@router.callback_query(F.data == "admin_broadcast")
async def admin_broadcast_start(callback: CallbackQuery, state: FSMContext):
    if not await auth.is_super(callback.from_user.id):
        await callback.answer("⛔ هذا الخيار للمدير العام فقط.")
        return
    await state.set_state(BroadcastState.typing)
    user_count = await get_user_count()
    await callback.message.edit_text(
        f"📢 بث رسالة لجميع الطلاب\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"👥 عدد المستلمين: {user_count} طالب\n\n"
        "✏️ اكتب الرسالة التي تريد إرسالها:",
        reply_markup=admin_back_kb()
    )


@router.message(BroadcastState.typing)
async def admin_broadcast_preview(message: Message, state: FSMContext):
    if not await auth.is_super(message.from_user.id):
        return
    text = message.text.strip() if message.text else ""
    if not text:
        await message.answer("⚠️ الرجاء كتابة رسالة نصية.")
        return
    if len(text) > 3000:
        await message.answer("⚠️ الرسالة طويلة جداً (الحد الأقصى 3000 حرف).")
        return
    await state.update_data(broadcast_text=text)
    await state.set_state(BroadcastState.confirm)
    await message.answer(
        f"📋 معاينة الرسالة:\n━━━━━━━━━━━━━━━━━━━━━━\n"
        f"{text}\n━━━━━━━━━━━━━━━━━━━━━━\n"
        "هل تريد إرفاق زر «تحدي الأسئلة الجديدة» أسفل الرسالة؟",
        reply_markup=broadcast_options_kb()
    )


@router.callback_query(F.data.startswith("broadcast_send_"))
async def admin_broadcast_send(callback: CallbackQuery, state: FSMContext):
    if not await auth.is_super(callback.from_user.id):
        await callback.answer("⛔ هذا الخيار للمدير العام فقط.")
        return
    data = await state.get_data()
    text = data.get("broadcast_text", "")
    if not text:
        await callback.answer("لا توجد رسالة.")
        return
        
    with_btn = (callback.data == "broadcast_send_with_btn")
    reply_markup = community_challenge_play_kb() if with_btn else None

    await state.clear()
    user_ids = await get_all_user_ids()
    bot: Bot = callback.bot
    sent = failed = 0
    await callback.message.edit_text(f"⏳ جاري الإرسال إلى {len(user_ids)} طالب...")
    for uid in user_ids:
        try:
            await bot.send_message(
                uid,
                f"📢 رسالة من أكاديمية الإمام الباجي\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n{text}",
                reply_markup=reply_markup
            )
            sent += 1
        except Exception:
            failed += 1
        await asyncio.sleep(0.05)
    role = await auth.get_role(callback.from_user.id)
    await callback.message.edit_text(
        f"✅ اكتمل البث\n━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📨 تم الإرسال: {sent}\n❌ فشل الإرسال: {failed}",
        reply_markup=admin_menu_kb(role)
    )


# ── Admin Management (super/backup only) ─────────────────────────────────────

@router.callback_query(F.data == "admin_manage")
async def admin_manage(callback: CallbackQuery, state: FSMContext):
    if not await auth.is_super(callback.from_user.id):
        await callback.answer("⛔ هذا الخيار للمدير العام فقط.")
        return
    await state.clear()
    admins = await get_all_admins()
    lines  = []
    for a in admins:
        icon  = {"super_admin": "👑", "backup_admin": "🛡️", "moderator": "✍️"}.get(a["role"], "👤")
        label = auth.ROLE_LABEL.get(a["role"], a["role"])
        name  = a["first_name"] or "—"
        uname = f" (@{a['username']})" if a["username"] else ""
        date  = (a["added_at"] or "")[:10]
        lines.append(f"{icon} {name}{uname}\n   {label} | منذ {date}\n   🆔 <code>{a['telegram_id']}</code>")
    text = (
        "👑 إدارة المشرفين\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        + ("\n\n".join(lines) if lines else "لا يوجد مشرفون مسجلون.")
        + "\n━━━━━━━━━━━━━━━━━━━━━━"
    )
    await callback.message.edit_text(text, reply_markup=admin_manage_kb(admins, callback.from_user.id))


@router.callback_query(F.data == "amgmt_add")
async def amgmt_add_start(callback: CallbackQuery, state: FSMContext):
    if not await auth.is_super(callback.from_user.id):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    await state.set_state(AdminMgmtState.add_id)
    await callback.message.edit_text(
        "➕ إضافة مشرف جديد\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "أرسل <b>Telegram ID</b> الخاص بالمشرف الجديد:\n\n"
        "💡 يمكن الحصول على الـ ID عبر بوت @userinfobot\n\n"
        "أو أرسل /cancel للإلغاء."
    )


@router.message(AdminMgmtState.add_id)
async def amgmt_add_id(message: Message, state: FSMContext):
    if not await auth.is_super(message.from_user.id):
        await state.clear()
        return
    if message.text and message.text.strip() == "/cancel":
        await state.clear()
        await message.answer("❌ تم الإلغاء.", reply_markup=back_main_kb())
        return
    try:
        new_id = int(message.text.strip())
    except (ValueError, AttributeError):
        await message.answer("⚠️ الـ ID يجب أن يكون رقماً صحيحاً. أعد المحاولة:")
        return
    existing = await get_admin_by_id(new_id)
    if existing:
        role_label = auth.ROLE_LABEL.get(existing["role"], existing["role"])
        await message.answer(
            f"⚠️ هذا المستخدم مسجل بالفعل كـ {role_label}.\n"
            "يمكنك تغيير دوره من قائمة إدارة المشرفين.",
            reply_markup=back_main_kb()
        )
        await state.clear()
        return
    await state.update_data(new_admin_id=new_id)
    await state.set_state(AdminMgmtState.add_role)
    await message.answer(
        f"✅ ID: <code>{new_id}</code>\n\n"
        "اختر الدور المناسب:",
        reply_markup=_ROLE_CHOICES_KB
    )


@router.callback_query(F.data.startswith("amgmt_role_"), AdminMgmtState.add_role)
async def amgmt_add_role(callback: CallbackQuery, state: FSMContext):
    if not await auth.is_super(callback.from_user.id):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    role = callback.data.replace("amgmt_role_", "")
    if role not in ("super_admin", "backup_admin", "moderator"):
        await callback.answer("دور غير صحيح.")
        return
    data   = await state.get_data()
    new_id = data["new_admin_id"]
    await state.update_data(new_role=role)
    await state.set_state(AdminMgmtState.add_confirm)
    role_label = auth.ROLE_LABEL.get(role, role)
    await callback.message.edit_text(
        f"⚠️ تأكيد إضافة مشرف جديد\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"🆔 ID: <code>{new_id}</code>\n"
        f"🎭 الدور: {role_label}\n\n"
        "هل أنت متأكد؟",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text="✅ تأكيد", callback_data="amgmt_confirm_add"),
            InlineKeyboardButton(text="❌ إلغاء", callback_data="admin_manage"),
        ]])
    )


@router.callback_query(F.data == "amgmt_confirm_add", AdminMgmtState.add_confirm)
async def amgmt_confirm_add(callback: CallbackQuery, state: FSMContext):
    if not await auth.is_super(callback.from_user.id):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    data   = await state.get_data()
    new_id = data["new_admin_id"]
    role   = data["new_role"]
    await add_admin(new_id, role, callback.from_user.id)
    await log_moderation_action(
        callback.from_user.id, callback.from_user.username or "",
        "add_admin", "admin", new_id, f"role={role}"
    )
    await state.clear()
    role_label = auth.ROLE_LABEL.get(role, role)
    await callback.message.edit_text(
        f"✅ تمت إضافة المشرف بنجاح!\n"
        f"🆔 <code>{new_id}</code> — {role_label}\n\n"
        "سيتمكن من الوصول للوحة الإدارة عند إرساله /admin",
        reply_markup=back_main_kb()
    )


@router.callback_query(F.data.startswith("amgmt_remove_"))
async def amgmt_remove(callback: CallbackQuery, state: FSMContext):
    if not await auth.is_super(callback.from_user.id):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    target_id = int(callback.data.replace("amgmt_remove_", ""))
    if target_id == callback.from_user.id:
        await callback.answer("⛔ لا يمكنك حذف نفسك.")
        return
    target = await get_admin_by_id(target_id)
    if not target:
        await callback.answer("المشرف غير موجود.")
        return
    if target["role"] == "super_admin":
        await callback.answer("⛔ لا يمكن حذف مدير عام آخر.")
        return
    role_label = auth.ROLE_LABEL.get(target["role"], target["role"])
    name       = target["first_name"] or f"ID {target_id}"
    await callback.message.edit_text(
        f"⚠️ تأكيد حذف المشرف\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"👤 {name} — {role_label}\n"
        f"🆔 <code>{target_id}</code>\n\n"
        "هذا الإجراء لا يمكن التراجع عنه. هل أنت متأكد؟",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text="✅ نعم، احذف", callback_data=f"amgmt_confirm_remove_{target_id}"),
            InlineKeyboardButton(text="❌ لا، ألغِ",  callback_data="admin_manage"),
        ]])
    )


@router.callback_query(F.data.startswith("amgmt_confirm_remove_"))
async def amgmt_confirm_remove(callback: CallbackQuery, state: FSMContext):
    if not await auth.is_super(callback.from_user.id):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    target_id = int(callback.data.replace("amgmt_confirm_remove_", ""))
    target    = await get_admin_by_id(target_id)
    if not target:
        await callback.answer("المشرف لم يعد موجوداً.")
        return
    await remove_admin(target_id)
    await log_moderation_action(
        callback.from_user.id, callback.from_user.username or "",
        "remove_admin", "admin", target_id, f"role={target['role']}"
    )
    name = target["first_name"] or f"ID {target_id}"
    await callback.message.edit_text(
        f"✅ تم حذف المشرف {name} ({target_id}) بنجاح.",
        reply_markup=back_main_kb()
    )


@router.callback_query(F.data.startswith("amgmt_changerole_"))
async def amgmt_change_role_start(callback: CallbackQuery, state: FSMContext):
    if not await auth.is_super(callback.from_user.id):
        await callback.answer("⛔ ليس لديك صلاحية.")
        return
    target_id = int(callback.data.replace("amgmt_changerole_", ""))
    if target_id == callback.from_user.id:
        await callback.answer("⛔ لا يمكنك تغيير دورك بنفسك.")
        return
    target = await get_admin_by_id(target_id)
    if not target:
        await callback.answer("المشرف غير موجود.")
        return
    if target["role"] == "super_admin":
        await callback.answer("⛔ لا يمكن تغيير دور المدير العام.")
        return
    await state.set_state(AdminMgmtState.add_role)
    await state.update_data(new_admin_id=target_id)
    name = target["first_name"] or f"ID {target_id}"
    await callback.message.edit_text(
        f"🔄 تغيير دور: {name} (<code>{target_id}</code>)\n\n"
        "اختر الدور الجديد:",
        reply_markup=_ROLE_CHOICES_KB
    )
