"""Admin user management over app_users and app_user_roles; never deletes accounts or returns password hashes."""

from contextlib import contextmanager
import re

import pymysql

from src.auth.passwords import hash_password
from src.database.active_candidates import active_write_transaction
from src.database.connection import get_connection
from src.database.publication_checks import PublicationError, require_admin

MANAGED_ROLES = ("admin", "executive")
USERNAME_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_]{0,99}$")


class UserManagementError(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


@contextmanager
def _readonly_snapshot(factory):
    connection = factory()
    try:
        connection.rollback()
        with connection.cursor() as cursor:
            cursor.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
            cursor.execute("START TRANSACTION READ ONLY")
            yield cursor
    finally:
        try:
            connection.rollback()
        finally:
            connection.close()


def _validate_user_id(user_id):
    if isinstance(user_id, bool) or not isinstance(user_id, int) or user_id <= 0:
        raise UserManagementError("USER_INVALID", "ID pengguna tidak valid.")
    return user_id


def _validate_username(username):
    if not isinstance(username, str):
        raise UserManagementError("USERNAME_INVALID", "Username wajib diisi.")
    clean = username.strip()
    if not USERNAME_PATTERN.fullmatch(clean):
        raise UserManagementError(
            "USERNAME_INVALID",
            "Username hanya boleh huruf kecil, angka, dan garis bawah tanpa spasi (diawali huruf/angka, maksimal 100 karakter).",
        )
    return clean


def _validate_display_name(display_name):
    if not isinstance(display_name, str):
        raise UserManagementError("DISPLAY_NAME_INVALID", "Nama tampilan wajib diisi.")
    clean = display_name.strip()
    if not clean or len(clean) > 150 or any(ord(ch) < 32 or ord(ch) == 127 for ch in clean):
        raise UserManagementError(
            "DISPLAY_NAME_INVALID",
            "Nama tampilan wajib diisi, maksimal 150 karakter, tanpa karakter kontrol.",
        )
    return clean


def _validate_role(role_code):
    if role_code not in MANAGED_ROLES:
        raise UserManagementError("ROLE_INVALID", "Peran pengguna harus admin atau executive.")
    return role_code


def _hash_confirmed_password(password, confirm_password):
    if not isinstance(password, str) or not isinstance(confirm_password, str):
        raise UserManagementError("PASSWORD_INVALID", "Kata sandi dan konfirmasi wajib diisi.")
    if password != confirm_password:
        raise UserManagementError("PASSWORD_MISMATCH", "Konfirmasi kata sandi tidak cocok.")
    try:
        return hash_password(password)
    except ValueError as error:
        raise UserManagementError("PASSWORD_INVALID", str(error)) from None


def _require_admin_actor(cursor, actor_user_id):
    try:
        require_admin(cursor, actor_user_id, lock=True)
    except PublicationError as error:
        raise UserManagementError("ADMIN_REQUIRED", str(error)) from None


def list_users(*, search="", role=None, status=None, connection_factory=get_connection):
    if not isinstance(search, str) or len(search) > 100:
        raise UserManagementError("SEARCH_INVALID", "Kata kunci pencarian maksimal 100 karakter.")
    if role is not None and role not in MANAGED_ROLES:
        raise UserManagementError("ROLE_INVALID", "Filter peran tidak valid.")
    if status is not None and status not in ("active", "inactive"):
        raise UserManagementError("STATUS_INVALID", "Filter status tidak valid.")

    with _readonly_snapshot(connection_factory) as cursor:
        cursor.execute(
            """SELECT u.user_id,u.username,u.display_name,u.is_active,u.created_at,r.role_code
            FROM app_users u
            LEFT JOIN app_user_roles r USING(user_id)
            ORDER BY u.user_id ASC,r.role_code ASC"""
        )
        grouped = {}
        for row in cursor.fetchall():
            uid = row["user_id"]
            item = grouped.get(uid)
            if item is None:
                item = {
                    "user_id": uid,
                    "username": row["username"],
                    "display_name": row["display_name"],
                    "is_active": bool(row["is_active"]),
                    "created_at": row["created_at"],
                    "roles": [],
                }
                grouped[uid] = item
            if row["role_code"] in MANAGED_ROLES and row["role_code"] not in item["roles"]:
                item["roles"].append(row["role_code"])

    all_users = []
    for item in grouped.values():
        roles = tuple(item["roles"])
        primary_role = "admin" if "admin" in roles else ("executive" if "executive" in roles else None)
        all_users.append(
            {
                "user_id": item["user_id"],
                "username": item["username"],
                "display_name": item["display_name"],
                "roles": roles,
                "role_code": primary_role,
                "is_active": item["is_active"],
                "created_at": item["created_at"],
            }
        )

    summary = {
        "total": len(all_users),
        "active": sum(u["is_active"] for u in all_users),
        "inactive": sum(not u["is_active"] for u in all_users),
        "admin_active": sum(u["is_active"] and "admin" in u["roles"] for u in all_users),
        "executive_active": sum(u["is_active"] and "executive" in u["roles"] for u in all_users),
    }

    needle = search.strip().lower()
    filtered = []
    for user in all_users:
        if role is not None and role not in user["roles"]:
            continue
        if status == "active" and not user["is_active"]:
            continue
        if status == "inactive" and user["is_active"]:
            continue
        if needle and needle not in user["username"].lower() and needle not in user["display_name"].lower():
            continue
        filtered.append(user)

    return {
        "rows": filtered,
        "summary": summary,
        "filters": {"search": search, "role": role, "status": status},
    }


def create_user(
    actor_user_id,
    *,
    username,
    display_name,
    password,
    confirm_password,
    role_code,
    connection_factory=get_connection,
    lock_timeout=10,
):
    clean_username = _validate_username(username)
    clean_display = _validate_display_name(display_name)
    clean_role = _validate_role(role_code)
    encoded_hash = _hash_confirmed_password(password, confirm_password)

    try:
        with active_write_transaction(connection_factory=connection_factory, lock_timeout=lock_timeout) as cursor:
            _require_admin_actor(cursor, actor_user_id)
            cursor.execute("SELECT user_id FROM app_users WHERE LOWER(username)=LOWER(%s) FOR UPDATE", (clean_username,))
            if cursor.fetchone() is not None:
                raise UserManagementError("USERNAME_EXISTS", "Username sudah digunakan; pilih username lain.")
            cursor.execute(
                "INSERT INTO app_users(username,password_hash,display_name,is_active) VALUES(%s,%s,%s,%s)",
                (clean_username, encoded_hash, clean_display, True),
            )
            user_id = cursor.lastrowid
            cursor.execute(
                "INSERT INTO app_user_roles(user_id,role_code) VALUES(%s,%s)",
                (user_id, clean_role),
            )
            cursor.execute(
                "SELECT user_id,username,display_name,is_active,created_at FROM app_users WHERE user_id=%s",
                (user_id,),
            )
            created = cursor.fetchone()
        return {
            "user_id": created["user_id"],
            "username": created["username"],
            "display_name": created["display_name"],
            "role_code": clean_role,
            "roles": (clean_role,),
            "is_active": bool(created["is_active"]),
            "created_at": created["created_at"],
        }
    except pymysql.IntegrityError as error:
        if error.args and error.args[0] == 1062:
            raise UserManagementError("USERNAME_EXISTS", "Username sudah digunakan; pilih username lain.") from None
        raise


def update_user(
    actor_user_id,
    target_user_id,
    *,
    display_name,
    role_code,
    is_active,
    connection_factory=get_connection,
    lock_timeout=10,
):
    target_id = _validate_user_id(target_user_id)
    clean_display = _validate_display_name(display_name)
    clean_role = _validate_role(role_code)
    if not isinstance(is_active, bool):
        raise UserManagementError("STATUS_INVALID", "Status aktif pengguna harus berupa boolean.")

    with active_write_transaction(connection_factory=connection_factory, lock_timeout=lock_timeout) as cursor:
        _require_admin_actor(cursor, actor_user_id)
        cursor.execute(
            "SELECT user_id,username,display_name,is_active,created_at FROM app_users WHERE user_id=%s FOR UPDATE",
            (target_id,),
        )
        target = cursor.fetchone()
        if target is None:
            raise UserManagementError("USER_NOT_FOUND", "Akun pengguna tidak ditemukan.")

        cursor.execute("SELECT role_code FROM app_user_roles WHERE user_id=%s FOR UPDATE", (target_id,))
        current_roles = {row["role_code"] for row in cursor.fetchall()}

        if target_id == actor_user_id and not is_active:
            raise UserManagementError("SELF_DEACTIVATE_FORBIDDEN", "Admin tidak dapat menonaktifkan akunnya sendiri.")
        if target_id == actor_user_id and clean_role != "admin":
            raise UserManagementError("SELF_DEMOTE_FORBIDDEN", "Admin tidak dapat mencabut peran admin miliknya sendiri.")

        loses_active_admin = (
            "admin" in current_roles
            and bool(target["is_active"])
            and (not is_active or clean_role != "admin")
        )
        if loses_active_admin:
            cursor.execute(
                """SELECT u.user_id FROM app_users u JOIN app_user_roles r USING(user_id)
                WHERE u.is_active=1 AND r.role_code=%s FOR UPDATE""",
                ("admin",),
            )
            active_admins = {row["user_id"] for row in cursor.fetchall()}
            if len(active_admins - {target_id}) < 1:
                raise UserManagementError(
                    "LAST_ADMIN_PROTECTED",
                    "Sistem wajib menyisakan minimal 1 akun admin aktif.",
                )

        cursor.execute(
            "UPDATE app_users SET display_name=%s,is_active=%s WHERE user_id=%s",
            (clean_display, is_active, target_id),
        )
        if current_roles != {clean_role}:
            cursor.execute(
                "DELETE FROM app_user_roles WHERE user_id=%s AND role_code<>%s",
                (target_id, clean_role),
            )
            if clean_role not in current_roles:
                cursor.execute(
                    "INSERT INTO app_user_roles(user_id,role_code) VALUES(%s,%s)",
                    (target_id, clean_role),
                )

        return {
            "user_id": target["user_id"],
            "username": target["username"],
            "display_name": clean_display,
            "role_code": clean_role,
            "roles": (clean_role,),
            "role_changed": current_roles != {clean_role},
            "is_active": is_active,
            "created_at": target["created_at"],
        }


def reset_user_password(
    actor_user_id,
    target_user_id,
    *,
    new_password,
    confirm_password,
    connection_factory=get_connection,
    lock_timeout=10,
):
    target_id = _validate_user_id(target_user_id)
    encoded_hash = _hash_confirmed_password(new_password, confirm_password)

    with active_write_transaction(connection_factory=connection_factory, lock_timeout=lock_timeout) as cursor:
        _require_admin_actor(cursor, actor_user_id)
        cursor.execute(
            "SELECT user_id,username,display_name,is_active FROM app_users WHERE user_id=%s FOR UPDATE",
            (target_id,),
        )
        target = cursor.fetchone()
        if target is None:
            raise UserManagementError("USER_NOT_FOUND", "Akun pengguna tidak ditemukan.")
        cursor.execute(
            "UPDATE app_users SET password_hash=%s WHERE user_id=%s",
            (encoded_hash, target_id),
        )

    return {
        "user_id": target["user_id"],
        "username": target["username"],
        "display_name": target["display_name"],
        "is_active": bool(target["is_active"]),
        "password_reset": True,
    }
