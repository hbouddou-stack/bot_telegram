"""
In-memory cache of hidden course numbers.
Loaded from DB at startup. Updated in real-time when an admin toggles visibility.
Import this module in keyboards.py to filter hidden courses from UI.
"""
_hidden: set = set()


def is_hidden(cn: int) -> bool:
    return cn in _hidden


def set_hidden(cn: int, val: bool):
    if val:
        _hidden.add(cn)
    else:
        _hidden.discard(cn)


def get_hidden() -> frozenset:
    return frozenset(_hidden)


async def load_from_db():
    """Call once at bot startup to populate the cache from DB."""
    from database import get_hidden_courses
    cns = await get_hidden_courses()
    _hidden.clear()
    _hidden.update(cns)
