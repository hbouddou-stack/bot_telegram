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
                subject TEXT,
                topic TEXT,
                lesson TEXT,
                question TEXT,
                choice_a TEXT,
                choice_b TEXT,
                choice_c TEXT,
                choice_d TEXT,
                correct_answer TEXT,
                status TEXT DEFAULT 'pending',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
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
        await db.commit()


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


async def get_exam_history(user_id: int, limit: int = 10):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT * FROM exam_history WHERE user_id = ?
            ORDER BY created_at DESC LIMIT ?
        """, (user_id, limit)) as cursor:
            return await cursor.fetchall()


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


async def save_proposed_question(user_id: int, data: dict):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO questions_proposees
            (user_id, subject, topic, lesson, question, choice_a, choice_b, choice_c, choice_d, correct_answer)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            user_id,
            data["subject"], data["topic"], data["lesson"],
            data["question"],
            data["choice_a"], data["choice_b"], data["choice_c"], data["choice_d"],
            data["correct_answer"]
        ))
        await db.commit()


async def get_pending_proposals():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM questions_proposees WHERE status = 'pending' ORDER BY created_at"
        ) as cursor:
            return await cursor.fetchall()


async def update_proposal_status(proposal_id: int, status: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE questions_proposees SET status = ? WHERE id = ?",
                         (status, proposal_id))
        await db.commit()


async def get_user_count():
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM users") as cursor:
            row = await cursor.fetchone()
            return row[0]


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


async def get_all_user_ids() -> list:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT telegram_id FROM users") as cursor:
            rows = await cursor.fetchall()
            return [r[0] for r in rows]


async def record_correct_answer(user_id: int, question_id: int):
    """Enregistre une bonne réponse unique par élève (INSERT OR IGNORE)."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO user_correct_answers (user_id, question_id) VALUES (?, ?)",
            (user_id, question_id)
        )
        await db.commit()


async def get_unique_correct_count(user_id: int) -> int:
    """Retourne le nombre de questions distinctes réussies par un élève."""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT COUNT(*) FROM user_correct_answers WHERE user_id = ?", (user_id,)
        ) as cursor:
            row = await cursor.fetchone()
            return row[0] if row else 0


async def get_user_proposals(user_id: int) -> list:
    """Get all proposals submitted by a specific user."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM questions_proposees WHERE user_id = ? ORDER BY created_at DESC",
            (user_id,)
        ) as cursor:
            return await cursor.fetchall()


async def get_leaderboard(limit: int = 10) -> list:
    """Classement des élèves par nombre de bonnes réponses uniques."""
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
