"""
Centralised role/permission helpers.

Roles (stored in DB table `admins`):
  super_admin   — full access, manages other admins
  backup_admin  — same rights as super_admin (emergency access)
  moderator     — proposals + reports only

Bootstrap: if the admins table is empty and the user's username matches
ADMIN_USERNAME env-var, they are auto-added as super_admin on their first
/admin command.
"""
import os
from database import get_admin_role as _db_get_role, get_all_admins, add_admin

ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "Janatlfirdaous").lstrip("@").lower()

ROLE_LABEL: dict[str, str] = {
    "super_admin":  "👑 مدير عام",
    "backup_admin": "🛡️ مدير احتياطي",
    "moderator":    "✍️ مشرف تربوي",
}

ROLE_NAME_AR: dict[str, str] = {
    "super_admin":  "مدير عام",
    "backup_admin": "مدير احتياطي",
    "moderator":    "مشرف تربوي",
}

_SUPER_ROLES = {"super_admin", "backup_admin"}


async def get_role(user_id: int) -> "str | None":
    """Return the admin role for user_id, or None if not an admin."""
    return await _db_get_role(user_id)


async def is_any_admin(user_id: int) -> bool:
    """True for any registered admin role."""
    return await _db_get_role(user_id) is not None


async def is_super(user_id: int) -> bool:
    """True for super_admin or backup_admin only."""
    role = await _db_get_role(user_id)
    return role in _SUPER_ROLES


async def bootstrap_super_admin(user_id: int, username: str, first_name: str) -> bool:
    """
    If the admins table is empty AND the username matches ADMIN_USERNAME,
    auto-register user_id as super_admin.
    Returns True if bootstrap happened.
    """
    admins = await get_all_admins()
    if admins:
        return False
    if not username:
        return False
    if username.lstrip("@").lower() != ADMIN_USERNAME:
        return False
    await add_admin(user_id, "super_admin", None, username, first_name)
    return True
