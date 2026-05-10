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
        await db.execute("""
            CREATE TABLE IF NOT EXISTS hidden_student_buttons (
                button_id TEXT PRIMARY KEY,
                hidden_at TEXT DEFAULT (datetime('now'))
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
                pass
        # Migration: add missing columns to student_feedback
        _new_columns_fb = [
            ("status", "TEXT DEFAULT 'pending'"),
            ("admin_reply", "TEXT DEFAULT ''"),
            ("reviewed_at", "TEXT DEFAULT ''"),
        ]
        for col_name, col_def in _new_columns_fb:
            try:
                await db.execute(f"ALTER TABLE student_feedback ADD COLUMN {col_name} {col_def}")
            except Exception:
                pass

        await db.execute("""
            CREATE TABLE IF NOT EXISTS user_badges (
                user_id    INTEGER,
                badge_key  TEXT,
                earned_at  TEXT DEFAULT (datetime('now')),
                PRIMARY KEY (user_id, badge_key),
                FOREIGN KEY(user_id) REFERENCES users(telegram_id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS duels (
                id                INTEGER PRIMARY KEY AUTOINCREMENT,
                code              TEXT UNIQUE,
                challenger_id     INTEGER,
                opponent_id       INTEGER,
                subject           TEXT,
                questions_json    TEXT,
                challenger_score  INTEGER DEFAULT 0,
                opponent_score    INTEGER DEFAULT 0,
                challenger_correct INTEGER DEFAULT 0,
                opponent_correct  INTEGER DEFAULT 0,
                challenger_done   INTEGER DEFAULT 0,
                opponent_done     INTEGER DEFAULT 0,
                status            TEXT DEFAULT 'waiting',
                created_at        TEXT DEFAULT (datetime('now')),
                finished_at       TEXT,
                FOREIGN KEY(challenger_id) REFERENCES users(telegram_id),
                FOREIGN KEY(opponent_id) REFERENCES users(telegram_id)
            )
        """)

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


async def get_community_leaderboard(limit: int = 10) -> list:
    """Retourne le classement spécifique au défi communautaire basé sur le score total dans ce mode."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT u.telegram_id, u.first_name, u.username, u.gender, SUM(eh.score) as cc_score
            FROM users u
            JOIN exam_history eh ON u.telegram_id = eh.user_id
            WHERE eh.subject = 'تحدي المجتمع'
            GROUP BY u.telegram_id
            HAVING cc_score > 0
            ORDER BY cc_score DESC
            LIMIT ?
        """, (limit,)) as cursor:
            return await cursor.fetchall()


async def add_bonus_points(user_id: int, points: int):
    """Ajoute des points bonus au score global d'un utilisateur."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            UPDATE users SET total_score = total_score + ?
            WHERE telegram_id = ?
        """, (points, user_id))
        await db.commit()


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


async def get_feedback_by_type_and_status(feedback_type: str, status: str = 'pending', limit: int = 20):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT * FROM student_feedback 
            WHERE feedback_type = ? AND status = ?
            ORDER BY created_at ASC LIMIT ?
        """, (feedback_type, status, limit)) as cursor:
            return await cursor.fetchall()


async def get_feedback_by_id(feedback_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM student_feedback WHERE id = ?", (feedback_id,)
        ) as cursor:
            return await cursor.fetchone()


async def update_feedback_status(feedback_id: int, status: str, admin_reply: str = ""):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            UPDATE student_feedback 
            SET status = ?, admin_reply = ?, reviewed_at = ?
            WHERE id = ?
        """, (status, admin_reply, datetime.now().isoformat(), feedback_id))
        await db.commit()


async def get_feedback_count_by_type():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT feedback_type, 
                   COUNT(*) as cnt,
                   SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) as unread_cnt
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


# ── CLASSEMENTS DES CONTRIBUTIONS ────────────────────────────────────────────

async def get_top_contributors(limit: int = 10) -> list:
    """Récupérer les meilleurs contributeurs (questions acceptées)."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT 
                qp.user_id,
                u.first_name,
                u.username,
                u.gender,
                COUNT(CASE WHEN qp.is_starred = 0 THEN 1 END) as normal_count,
                COUNT(CASE WHEN qp.is_starred = 1 THEN 1 END) as golden_count
            FROM questions_proposees qp
            LEFT JOIN users u ON qp.user_id = u.telegram_id
            WHERE qp.status = 'accepted'
            GROUP BY qp.user_id
            ORDER BY golden_count DESC, normal_count DESC
            LIMIT ?
        """, (limit,)) as cursor:
            return await cursor.fetchall()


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


async def get_hidden_student_buttons() -> list:
    """Return list of hidden student menu button IDs."""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT button_id FROM hidden_student_buttons") as cursor:
            rows = await cursor.fetchall()
            return [r[0] for r in rows]


async def set_student_button_visibility(button_id: str, is_hidden: bool):
    """Toggle a student menu button's visibility in the DB."""
    async with aiosqlite.connect(DB_PATH) as db:
        if is_hidden:
            await db.execute(
                "INSERT OR IGNORE INTO hidden_student_buttons (button_id) VALUES (?)",
                (button_id,)
            )
        else:
            await db.execute(
                "DELETE FROM hidden_student_buttons WHERE button_id = ?",
                (button_id,)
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
            "SELECT COUNT(*) as cnt FROM student_feedback WHERE status = 'pending'"
        ) as c:
            feedback = (await c.fetchone())["cnt"]
    return {"proposals": proposals, "reports": reports, "feedback": feedback}


# ── BADGES ─────────────────────────────────────────────────────────────────────

async def get_user_correct_questions_by_subject(user_id: int) -> dict:
    """Returns {subject: count_of_unique_correct_answers} for official questions only."""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("""
            SELECT q_subject, COUNT(*) as cnt FROM (
                SELECT uca.question_id,
                       CASE WHEN uca.question_id < 200000 THEN 'official' ELSE 'contrib' END as q_type,
                       uca.question_id as qid
                FROM user_correct_answers uca
                WHERE uca.user_id = ? AND uca.question_id < 200000
            ) GROUP BY q_subject
        """, (user_id,)) as c:
            rows = await c.fetchall()
    # This query won't work well since we don't store subject in user_correct_answers.
    # Alternative: match against QUESTIONS_OFFICIELLES in Python
    from data.data_manager import QUESTIONS_OFFICIELLES
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT question_id FROM user_correct_answers WHERE user_id = ?",
            (user_id,)
        ) as c:
            correct_ids = {row[0] for row in await c.fetchall()}
    result = {}
    for q in QUESTIONS_OFFICIELLES:
        subj = q.get("subject", "")
        if q["id"] in correct_ids:
            result[subj] = result.get(subj, 0) + 1
    return result


async def award_badge(user_id: int, badge_key: str) -> bool:
    """Award a badge. Returns True if newly awarded, False if already had it."""
    async with aiosqlite.connect(DB_PATH) as db:
        try:
            await db.execute(
                "INSERT INTO user_badges (user_id, badge_key) VALUES (?, ?)",
                (user_id, badge_key)
            )
            await db.commit()
            return True
        except Exception:
            return False


async def has_badge(user_id: int, badge_key: str) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT 1 FROM user_badges WHERE user_id = ? AND badge_key = ?",
            (user_id, badge_key)
        ) as c:
            return await c.fetchone() is not None


async def get_user_badges(user_id: int) -> list:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT badge_key, earned_at FROM user_badges WHERE user_id = ? ORDER BY earned_at",
            (user_id,)
        ) as c:
            return await c.fetchall()


async def get_user_total_answers(user_id: int) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT COALESCE(correct_answers, 0) + COALESCE(wrong_answers, 0) FROM users WHERE telegram_id = ?",
            (user_id,)
        ) as c:
            row = await c.fetchone()
            return row[0] if row else 0


async def get_consecutive_high_scores(user_id: int, threshold: int = 90, count: int = 3) -> bool:
    """Check if user has 'count' most recent exams all with score >= threshold."""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT score FROM exam_history WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
            (user_id, count)
        ) as c:
            rows = await c.fetchall()
            if len(rows) < count:
                return False
            return all(row[0] >= threshold for row in rows)


async def get_accepted_proposals_count(user_id: int) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT COUNT(*) FROM questions_proposees WHERE user_id = ? AND status IN ('accepted', 'accepted_modified')",
            (user_id,)
        ) as c:
            row = await c.fetchone()
            return row[0] if row else 0


async def get_community_leaderboard_rank(user_id: int) -> int:
    """Returns the user's rank in community challenge leaderboard. 0 if not ranked."""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("""
            SELECT COUNT(*) + 1 FROM (
                SELECT user_id, SUM(score) as total
                FROM exam_history WHERE subject = 'تحدي المجتمع'
                GROUP BY user_id HAVING total > 0
            ) sub WHERE sub.total > (
                SELECT COALESCE(SUM(score), 0) FROM exam_history
                WHERE user_id = ? AND subject = 'تحدي المجتمع'
            )
        """, (user_id,)) as c:
            row = await c.fetchone()
            return row[0] if row else 0


# ── DUELS ──────────────────────────────────────────────────────────────────────

async def create_duel(challenger_id: int, code: str, subject: str, questions_json: str) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("""
            INSERT INTO duels (code, challenger_id, subject, questions_json, status)
            VALUES (?, ?, ?, ?, 'waiting')
        """, (code, challenger_id, subject, questions_json))
        await db.commit()
        return cursor.lastrowid


async def get_duel_by_code(code: str):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM duels WHERE code = ?", (code,)) as c:
            return await c.fetchone()


async def get_duel_by_id(duel_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM duels WHERE id = ?", (duel_id,)) as c:
            return await c.fetchone()


async def join_duel(code: str, opponent_id: int) -> dict | None:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM duels WHERE code = ? AND status = 'waiting'", (code,)
        ) as c:
            duel = await c.fetchone()
        if not duel:
            return None
        await db.execute(
            "UPDATE duels SET opponent_id = ?, status = 'active' WHERE id = ?",
            (opponent_id, duel["id"])
        )
        await db.commit()
        # re-fetch
        async with db.execute("SELECT * FROM duels WHERE id = ?", (duel["id"],)) as c:
            return await c.fetchone()


async def update_duel_player_done(duel_id: int, player: str, score: int, correct: int):
    """player = 'challenger' or 'opponent'"""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(f"""
            UPDATE duels SET {player}_score = ?, {player}_correct = ?, {player}_done = 1
            WHERE id = ?
        """, (score, correct, duel_id))
        await db.commit()


async def finish_duel(duel_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE duels SET status = 'finished', finished_at = datetime('now') WHERE id = ?",
            (duel_id,)
        )
        await db.commit()


async def expire_old_duels(minutes: int = 10):
    """Expire duels in 'waiting' status older than N minutes."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            UPDATE duels SET status = 'expired'
            WHERE status = 'waiting'
            AND datetime(created_at, '+' || ? || ' minutes') < datetime('now')
        """, (minutes,))
        await db.commit()


async def get_user_duel_stats(user_id: int) -> dict:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("""
            SELECT
                COUNT(*) as total,
                SUM(CASE
                    WHEN (challenger_id = ? AND challenger_score > opponent_score) OR
                         (opponent_id = ? AND opponent_score > challenger_score) THEN 1 ELSE 0
                END) as wins,
                SUM(CASE
                    WHEN (challenger_id = ? AND challenger_score < opponent_score) OR
                         (opponent_id = ? AND opponent_score < challenger_score) THEN 1 ELSE 0
                END) as losses,
                SUM(CASE WHEN challenger_score = opponent_score THEN 1 ELSE 0 END) as draws
            FROM duels
            WHERE status = 'finished'
            AND (challenger_id = ? OR opponent_id = ?)
        """, (user_id, user_id, user_id, user_id, user_id, user_id)) as c:
            row = await c.fetchone()
            return {
                "total": row[0] or 0,
                "wins": row[1] or 0,
                "losses": row[2] or 0,
                "draws": row[3] or 0,
            }
