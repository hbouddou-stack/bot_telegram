# أكاديمية الإمام الباجي للعلوم الشرعية — Telegram Bot

A comprehensive Telegram bot for the Imam Al-Baji Religious Sciences Academy — a full Arabic educational platform with structured learning, interactive exams, student tracking, and an admin dashboard.

## Run & Operate

- Workflow: `Telegram Bot` — runs `cd telegram-bot && python bot.py`
- Required env: `TELEGRAM_BOT_TOKEN` — Telegram bot token (set in Secrets)
- Optional env: `ADMIN_USERNAME` — Telegram username for admin access (default: Janatlfirdaous)

## Stack

- Python 3.11
- aiogram 3.x (async Telegram bot framework)
- aiosqlite (async SQLite database)
- FSM (Finite State Machine) for multi-step flows

## Where things live

- `telegram-bot/bot.py` — entry point
- `telegram-bot/handlers/` — all bot handlers (start, exam, stats, errors_favorites, propose, admin)
- `telegram-bot/keyboards.py` — all inline keyboard builders
- `telegram-bot/database.py` — all async DB operations
- `telegram-bot/utils.py` — helper functions
- `telegram-bot/data/mock_data.py` — questions database and course structure

## Architecture decisions

- Questions come exclusively from `mock_data.py` (no AI generation). Future: migrate to Google Sheets.
- `questions_officielles` (used in exams) and `questions_proposees` (student proposals) are strictly separated.
- Admin access is username-based via `ADMIN_USERNAME` env var.
- Exam sessions stored in-memory (`exam_sessions` dict) keyed by user_id.
- SQLite used for all persistence (users, history, errors, favorites, proposals).

## Product

- Onboarding with gender selection (for personalized Arabic messages)
- 5 subjects: الفقه، السيرة النبوية، النحو، التجويد، التوحيد والعقيدة
- 4 exam modes: Normal, Chrono, Random, Errors-only review
- Full statistics: general, mastery by subject, pedagogical analysis, hard questions
- Favorites, error tracking, exam history
- Student question proposal flow (admin review required)
- Admin dashboard: global stats, gender stats, top errors, student tracking, proposal management

## User preferences

- All bot content in Arabic
- Interface via inline buttons only
- Admin username: @Janatlfirdaous

## Gotchas

- The bot uses polling mode, not webhooks. Only one instance should run at a time.
- Exam sessions are in-memory — restarting the bot clears active exam sessions.
- Admin access is checked by Telegram username (case-insensitive).
