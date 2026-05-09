import aiosqlite
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "data", "academy.db")


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                telegram_id INTEGER PRIMARY KEY,
                first_name TEXT,
                username TEXT,
                gender TEXT,
                exams_count INTEGER DEFAULT 0,
                total_score INTEGER DEFAULT 0,
                correct_answers INTEGER DEFAULT 0,
                wrong_answers INTEGER DEFAULT 0,
                last_active TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS exam_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                subject TEXT,
                mode TEXT,
                questions_count INTEGER,
                correct INTEGER,
                wrong INTEGER,
                score INTEGER,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(telegram_id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS user_errors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                question_id INTEGER,
                subject TEXT,
                wrong_answer TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(telegram_id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS user_favorites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                question_id INTEGER,
                subject TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, question_id),
                FOREIGN KEY(user_id) REFERENCES users(telegram_id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS questions_proposees (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                username TEXT DEFAULT '',
                first_name TEXT DEFAULT '',
                subject TEXT,
                topic TEXT,
                lesson TEXT,
                course_number INTEGER DEFAULT 0,
                question TEXT,
                choice_a TEXT,
                choice_b TEXT,
                choice_c TEXT,
                choice_d TEXT,
                correct_answer TEXT,
                difficulty TEXT DEFAULT 'medium',
                tags TEXT DEFAULT '',
                status TEXT DEFAULT 'pending',
                admin_feedback TEXT DEFAULT '',
                is_starred INTEGER DEFAULT 0,
                rejection_reason TEXT DEFAULT '',
                modified_question TEXT DEFAULT '',
                modified_choice_a TEXT DEFAULT '',
                modified_choice_b TEXT DEFAULT '',
                modified_choice_c TEXT DEFAULT '',
                modified_choice_d TEXT DEFAULT '',
                modified_correct_answer TEXT DEFAULT '',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                reviewed_at TEXT DEFAULT '',
                FOREIGN KEY(user_id) REFERENCES users(telegram_id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS student_feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                first_name TEXT,
                username TEXT,
                feedback_type TEXT,
                content TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(telegram_id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS user_correct_answers (
                user_id INTEGER,
                question_id INTEGER,
                answered_at TEXT DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (user_id, question_id),
                FOREIGN KEY(user_id) REFERENCES users(telegram_id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS question_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                username TEXT DEFAULT '',
                first_name TEXT DEFAULT '',
                report_type TEXT,
                question_id INTEGER DEFAULT 0,
                target TEXT DEFAULT 'official',
                notes TEXT DEFAULT '',
                status TEXT DEFAULT 'pending',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(telegram_id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS moderation_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                admin_id INTEGER,
                admin_username TEXT,
                action TEXT,
                target_type TEXT,
                target_id INTEGER,
                details TEXT DEFAULT '',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS admins (
                telegram_id  INTEGER PRIMARY KEY,
                role         TEXT NOT NULL
                             CHECK(role IN ('super_admin','backup_admin','moderator')),
                username     TEXT DEFAULT '',
                first_name   TEXT DEFAULT '',
                added_by     INTEGER,
                added_at     TEXT DEFAULT (datetime('now'))
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS hidden_sessions (
                course_number INTEGER PRIMARY KEY,
                hidden_at     TEXT DEFAULT (datetime('now'))
            )
        """)
        # Migration: add any missing columns to questions_proposees
        _new_columns = [
            ("username", "TEXT DEFAULT ''"),
            ("first_name", "TEXT DEFAULT ''"),
            ("course_number", "INTEGER DEFAULT 0"),
            ("difficulty", "TEXT DEFAULT 'medium'"),
            ("tags", "TEXT DEFAULT ''"),
            ("admin_feedback", "TEXT DEFAULT ''"),
            ("is_starred", "INTEGER DEFAULT 0"),
            ("rejection_reason", "TEXT DEFAULT ''"),
            ("modified_question", "TEXT DEFAULT ''"),
            ("modified_choice_a", "TEXT DEFAULT ''"),
            ("modified_choice_b", "TEXT DEFAULT ''"),
            ("modified_choice_c", "TEXT DEFAULT ''"),
            ("modified_choice_d", "TEXT DEFAULT ''"),
            ("modified_correct_answer", "TEXT DEFAULT ''"),
            ("reviewed_at", "TEXT DEFAULT ''"),
        ]
        for col_name, col_def in _new_columns:
            try:
                await db.execute(
                    f"ALTER TABLE questions_proposees ADD COLUMN {col_name} {col_def}"
                )
            except Exception:
                pass  # column already exists
        await db.commit()


# ── USERS ──────────────────────────────────────────────────────────────────────

async def get_user(telegram_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,)) as cursor:
            return await cursor.fetchone()


async def create_user(telegram_id: int, first_name: str, username: str = None):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO users (telegram_id, first_name, username, last_active) VALUES (?, ?, ?, ?)",
            (telegram_id, first_name, username, datetime.now().isoformat())
        )
        await db.commit()


async def update_user_gender(telegram_id: int, gender: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET gender = ? WHERE telegram_id = ?", (gender, telegram_id))
        await db.commit()


async def update_last_active(telegram_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET last_active = ? WHERE telegram_id = ?",
                         (datetime.now().isoformat(), telegram_id))
        await db.commit()


async def save_exam_result(user_id: int, subject: str, mode: str, questions_count: int,
                           correct: int, wrong: int, score: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO exam_history (user_id, subject, mode, questions_count, correct, wrong, score)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (user_id, subject, mode, questions_count, correct, wrong, score))
        await db.execute("""
            UPDATE users SET
                exams_count = exams_count + 1,
                total_score = total_score + ?,
                correct_answers = correct_answers + ?,
                wrong_answers = wrong_answers + ?,
                last_active = ?
            WHERE telegram_id = ?
        """, (score, correct, wrong, datetime.now().isoformat(), user_id))
        await db.commit()


# ── ERRORS ─────────────────────────────────────────────────────────────────────

async def save_user_error(user_id: int, question_id: int, subject: str, wrong_answer: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT OR REPLACE INTO user_errors (user_id, question_id, subject, wrong_answer, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (user_id, question_id, subject, wrong_answer, datetime.now().isoformat()))
        await db.commit()


async def get_user_errors(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT DISTINCT question_id FROM user_errors WHERE user_id = ?", (user_id,)
        ) as cursor:
            rows = await cursor.fetchall()
            return [r["question_id"] for r in rows]


async def clear_user_error(user_id: int, question_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM user_errors WHERE user_id = ? AND question_id = ?",
                         (user_id, question_id))
        await db.commit()


# ── FAVORITES ──────────────────────────────────────────────────────────────────

async def add_favorite(user_id: int, question_id: int, subject: str):
    async with aiosqlite.connect(DB_PATH) as db:
        try:
            await db.execute(
                "INSERT INTO user_favorites (user_id, question_id, subject) VALUES (?, ?, ?)",
                (user_id, question_id, subject)
            )
            await db.commit()
            return True
        except aiosqlite.IntegrityError:
            return False


async def remove_favorite(user_id: int, question_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM user_favorites WHERE user_id = ? AND question_id = ?",
                         (user_id, question_id))
        await db.commit()


async def get_user_favorites(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT question_id FROM user_favorites WHERE user_id = ?", (user_id,)
        ) as cursor:
            rows = await cursor.fetchall()
            return [r["question_id"] for r in rows]


# ── HISTORY ────────────────────────────────────────────────────────────────────

async def get_exam_history(user_id: int, limit: int = 10):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT * FROM exam_history WHERE user_id = ?
            ORDER BY created_at DESC LIMIT ?
        """, (user_id, limit)) as cursor:
            return await cursor.fetchall()


# ── STATS ──────────────────────────────────────────────────────────────────────

async def get_all_users():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM users ORDER BY exams_count DESC") as cursor:
            return await cursor.fetchall()


async def get_stats_by_subject(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT subject, SUM(correct) as total_correct, SUM(wrong) as total_wrong,
                   COUNT(*) as exams, AVG(score) as avg_score
            FROM exam_history WHERE user_id = ?
            GROUP BY subject
        """, (user_id,)) as cursor:
            return await cursor.fetchall()


async def get_global_admin_stats():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT
                COUNT(*) as total_users,
                SUM(exams_count) as total_exams,
                SUM(correct_answers) as total_correct,
                SUM(wrong_answers) as total_wrong,
                COUNT(CASE WHEN gender = 'male' THEN 1 END) as male_count,
                COUNT(CASE WHEN gender = 'female' THEN 1 END) as female_count
            FROM users
        """) as cursor:
            return await cursor.fetchone()


async def get_stats_by_gender():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT gender,
                   COUNT(*) as count,
                   SUM(correct_answers) as total_correct,
                   SUM(correct_answers + wrong_answers) as total_answers,
                   AVG(CASE WHEN (correct_answers + wrong_answers) > 0
                       THEN (correct_answers * 100.0 / (correct_answers + wrong_answers))
                       ELSE 0 END) as avg_success
            FROM users
            WHERE gender IS NOT NULL
            GROUP BY gender
        """) as cursor:
            return await cursor.fetchall()


async def get_top_error_questions():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT question_id, subject, COUNT(*) as error_count
            FROM user_errors
            GROUP BY question_id
            ORDER BY error_count DESC
            LIMIT 10
        """) as cursor:
            return await cursor.fetchall()


async def get_user_count():
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM users") as cursor:
            row = await cursor.fetchone()
            return row[0]


async def get_all_user_ids() -> list:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT telegram_id FROM users") as cursor:
            rows = await cursor.fetchall()
            return [r[0] for r in rows]


async def record_correct_answer(user_id: int, question_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO user_correct_answers (user_id, question_id) VALUES (?, ?)",
            (user_id, question_id)
        )
        await db.commit()


async def get_unique_correct_count(user_id: int) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT COUNT(*) FROM user_correct_answers WHERE user_id = ?", (user_id,)
        ) as cursor:
            row = await cursor.fetchone()
            return row[0] if row else 0


async def get_leaderboard(limit: int = 10) -> list:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT u.telegram_id, u.first_name, u.username, u.gender,
                   COUNT(uca.question_id) as unique_correct
            FROM users u
            LEFT JOIN user_correct_answers uca ON u.telegram_id = uca.user_id
            GROUP BY u.telegram_id
            ORDER BY unique_correct DESC
            LIMIT ?
        """, (limit,)) as cursor:
            return await cursor.fetchall()


# ── FEEDBACK ───────────────────────────────────────────────────────────────────

async def save_feedback(user_id: int, first_name: str, username: str,
                        feedback_type: str, content: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO student_feedback (user_id, first_name, username, feedback_type, content)
            VALUES (?, ?, ?, ?, ?)
        """, (user_id, first_name, username or "", feedback_type, content))
        await db.commit()


async def get_all_feedback(limit: int = 20):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT * FROM student_feedback ORDER BY created_at DESC LIMIT ?
        """, (limit,)) as cursor:
            return await cursor.fetchall()


async def get_feedback_count_by_type():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT feedback_type, COUNT(*) as cnt
            FROM student_feedback GROUP BY feedback_type
        """) as cursor:
            return await cursor.fetchall()


# ── PROPOSALS ──────────────────────────────────────────────────────────────────

async def save_proposed_question(user_id: int, data: dict,
                                  username: str = "", first_name: str = ""):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO questions_proposees
            (user_id, username, first_name, subject, topic, lesson, course_number,
             question, choice_a, choice_b, choice_c, choice_d, correct_answer)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            user_id,
            username or "", first_name or "",
            data.get("subject", ""), data.get("topic", ""), data.get("lesson", ""),
            data.get("course_number", 0),
            data.get("question", ""),
            data.get("choice_a", ""), data.get("choice_b", ""),
            data.get("choice_c", ""), data.get("choice_d", ""),
            data.get("correct_answer", "")
        ))
        await db.commit()


async def get_proposal_by_id(proposal_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM questions_proposees WHERE id = ?", (proposal_id,)
        ) as cursor:
            return await cursor.fetchone()


async def get_pending_proposals():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM questions_proposees WHERE status = 'pending' ORDER BY created_at"
        ) as cursor:
            return await cursor.fetchall()


async def get_all_proposals_admin(limit: int = 60) -> list:
    """All proposals: pending first, then others sorted by date desc."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT * FROM questions_proposees
            ORDER BY
                CASE status WHEN 'pending' THEN 0 ELSE 1 END,
                created_at DESC
            LIMIT ?
        """, (limit,)) as cursor:
            return await cursor.fetchall()


async def get_user_proposals(user_id: int) -> list:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM questions_proposees WHERE user_id = ? ORDER BY created_at DESC",
            (user_id,)
        ) as cursor:
            return await cursor.fetchall()


async def get_proposals_in_course(subject: str, course_number: int,
                                   accepted_only: bool = True) -> list:
    if accepted_only:
        statuses = ('accepted', 'accepted_modified')
        placeholders = ",".join("?" * len(statuses))
        query = f"""
            SELECT * FROM questions_proposees
            WHERE subject = ? AND course_number = ? AND status IN ({placeholders})
            ORDER BY is_starred DESC, created_at DESC
        """
        params = [subject, course_number] + list(statuses)
    else:
        query = "SELECT * FROM questions_proposees WHERE subject = ? AND course_number = ? ORDER BY created_at DESC"
        params = [subject, course_number]
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(query, params) as cursor:
            return await cursor.fetchall()


async def get_proposals_subjects_summary() -> dict:
    """Returns {subject: {course_number: count}} for accepted proposals."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT subject, course_number, COUNT(*) as cnt
            FROM questions_proposees
            WHERE status IN ('accepted', 'accepted_modified')
            GROUP BY subject, course_number
        """) as cursor:
            rows = await cursor.fetchall()
    result: dict = {}
    for row in rows:
        subj = row["subject"]
        cn = row["course_number"]
        if subj not in result:
            result[subj] = {}
        result[subj][cn] = row["cnt"]
    return result


async def update_proposal_status(proposal_id: int, status: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE questions_proposees SET status = ?, reviewed_at = ? WHERE id = ?",
            (status, datetime.now().isoformat(), proposal_id)
        )
        await db.commit()


async def update_proposal_full(proposal_id: int, **kwargs):
    """Update any subset of proposal fields dynamically."""
    if not kwargs:
        return
    kwargs["reviewed_at"] = datetime.now().isoformat()
    set_clause = ", ".join(f"{k} = ?" for k in kwargs)
    values = list(kwargs.values()) + [proposal_id]
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            f"UPDATE questions_proposees SET {set_clause} WHERE id = ?", values
        )
        await db.commit()


async def get_proposals_count_by_status() -> dict:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT status, COUNT(*) as cnt FROM questions_proposees GROUP BY status
        """) as cursor:
            rows = await cursor.fetchall()
    return {r["status"]: r["cnt"] for r in rows}


# ── REPORTS ────────────────────────────────────────────────────────────────────

async def save_report(user_id: int, username: str, first_name: str,
                      report_type: str, question_id: int, target: str,
                      notes: str = "") -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("""
            INSERT INTO question_reports
            (user_id, username, first_name, report_type, question_id, target, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (user_id, username or "", first_name or "",
              report_type, question_id, target, notes))
        await db.commit()
        return cursor.lastrowid


async def get_pending_reports(limit: int = 20) -> list:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT * FROM question_reports
            WHERE status = 'pending'
            ORDER BY created_at DESC LIMIT ?
        """, (limit,)) as cursor:
            return await cursor.fetchall()


async def update_report_status(report_id: int, status: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE question_reports SET status = ? WHERE id = ?", (status, report_id)
        )
        await db.commit()


async def get_reports_count() -> dict:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT status, COUNT(*) as cnt FROM question_reports GROUP BY status
        """) as cursor:
            rows = await cursor.fetchall()
    return {r["status"]: r["cnt"] for r in rows}


# ── MODERATION LOGS ────────────────────────────────────────────────────────────

async def log_moderation_action(admin_id: int, admin_username: str,
                                 action: str, target_type: str,
                                 target_id: int, details: str = ""):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO moderation_logs
            (admin_id, admin_username, action, target_type, target_id, details)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (admin_id, admin_username or "", action, target_type, target_id, details))
        await db.commit()


# ── ADMINS (role-based access) ─────────────────────────────────────────────────

async def get_admin_role(telegram_id: int) -> "str | None":
    """Return role string or None if the user is not an admin."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT role FROM admins WHERE telegram_id = ?", (telegram_id,)
        ) as cursor:
            row = await cursor.fetchone()
            return row["role"] if row else None


async def get_all_admins() -> list:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM admins ORDER BY added_at"
        ) as cursor:
            return await cursor.fetchall()


async def get_admin_by_id(telegram_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM admins WHERE telegram_id = ?", (telegram_id,)
        ) as cursor:
            return await cursor.fetchone()


async def add_admin(telegram_id: int, role: str, added_by: "int | None",
                    username: str = "", first_name: str = ""):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT OR REPLACE INTO admins
            (telegram_id, role, added_by, username, first_name)
            VALUES (?, ?, ?, ?, ?)
        """, (telegram_id, role, added_by, username or "", first_name or ""))
        await db.commit()


async def remove_admin(telegram_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM admins WHERE telegram_id = ?", (telegram_id,))
        await db.commit()


async def update_admin_role(telegram_id: int, new_role: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE admins SET role = ? WHERE telegram_id = ?", (new_role, telegram_id)
        )
        await db.commit()


# ── ACCEPTED PROPOSALS (for merged question pool) ──────────────────────────────

async def get_accepted_proposals() -> list:
    """Return all validated proposals to include in the merged question pool."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT * FROM questions_proposees
            WHERE status IN ('accepted', 'accepted_modified')
              AND course_number > 0
            ORDER BY is_starred DESC, created_at DESC
        """) as cursor:
            return await cursor.fetchall()


# ── SESSION VISIBILITY (hidden courses) ────────────────────────────────────────

async def get_hidden_courses() -> list:
    """Return list of hidden course numbers."""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT course_number FROM hidden_sessions") as cursor:
            rows = await cursor.fetchall()
            return [r[0] for r in rows]


async def set_course_visibility(course_number: int, is_hidden: bool):
    """Toggle a course's visibility in the DB."""
    async with aiosqlite.connect(DB_PATH) as db:
        if is_hidden:
            await db.execute(
                "INSERT OR IGNORE INTO hidden_sessions (course_number) VALUES (?)",
                (course_number,)
            )
        else:
            await db.execute(
                "DELETE FROM hidden_sessions WHERE course_number = ?",
                (course_number,)
            )
        await db.commit()


# ── MODERATION LOGS (display) ──────────────────────────────────────────────────

async def get_moderation_logs(limit: int = 25) -> list:
    """Return recent moderation log entries."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT * FROM moderation_logs
            ORDER BY created_at DESC
            LIMIT ?
        """, (limit,)) as cursor:
            return await cursor.fetchall()


async def get_inbox_counts() -> dict:
    """Returns counts for admin البريد: pending proposals, pending reports, total feedback."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT COUNT(*) as cnt FROM questions_proposees WHERE status = 'pending'"
        ) as c:
            proposals = (await c.fetchone())["cnt"]
        async with db.execute(
            "SELECT COUNT(*) as cnt FROM question_reports WHERE status = 'pending'"
        ) as c:
            reports = (await c.fetchone())["cnt"]
        async with db.execute(
            "SELECT COUNT(*) as cnt FROM student_feedback"
        ) as c:
            feedback = (await c.fetchone())["cnt"]
    return {"proposals": proposals, "reports": reports, "feedback": feedback}
