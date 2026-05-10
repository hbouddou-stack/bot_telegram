"""
In-memory cache of hidden student menu button IDs.
Loaded from DB at startup. Updated in real-time when an admin toggles visibility.
"""
_hidden: set = set()

# Define all available student menu buttons
AVAILABLE_BUTTONS = {
    "menu_exam_direct": {"text": "📝 امتحان تجريبي", "row": 0},
    "menu_exams": {"text": "🚀 تمارين تدريبية", "row": 0},
    "menu_stats": {"text": "📊 إحصائياتي", "row": 1},
    "menu_history": {"text": "📜 سجلي", "row": 1},
    "menu_errors": {"text": "❌ أخطائي", "row": 2},
    "menu_favorites": {"text": "⭐ أسئلتي المفضلة", "row": 2},
    "menu_community_challenge": {"text": "🧠 تحدي المجتمع", "row": 2},
    "menu_leaderboard": {"text": "🏆 الترتيب", "row": 3},
    "menu_corner": {"text": "📬 ركن التفاعل", "row": 3},
    "corner_faq": {"text": "❓ الأسئلة الشائعة", "row": 4},
    "contrib_menu": {"text": "🤝 مساهمات الطلبة", "row": 4},
    "menu_tutorial": {"text": "📖 دليل الاستخدام", "row": 5},
}


def is_hidden(button_id: str) -> bool:
    return button_id in _hidden


def set_hidden(button_id: str, val: bool):
    if val:
        _hidden.add(button_id)
    else:
        _hidden.discard(button_id)


def get_hidden() -> frozenset:
    return frozenset(_hidden)


async def load_from_db():
    """Call once at bot startup to populate the cache from DB."""
    from database import get_hidden_student_buttons
    button_ids = await get_hidden_student_buttons()
    _hidden.clear()
    _hidden.update(button_ids)
