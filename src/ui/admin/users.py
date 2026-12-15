"""Admin-only user management page; never exposes password hashes or deletes accounts."""

from datetime import timedelta
from html import escape
import secrets
import pymysql
import streamlit as st

from src.auth.admin_actions import (
    create_admin_user,
    read_admin_users,
    reset_admin_user_password,
    update_admin_user,
)
from src.auth.service import AuthenticationUnavailable
from src.auth.session import AccessDenied, AuthenticationRequired
from src.auth.ui import page_guard
from src.database.user_management import UserManagementError
from src.ui.admin import layout as admin
from src.ui.shared.assets import asset_text
from src.ui.shared.formatters import number
from src.ui.shared.header import page_header
from src.ui.shared.paths import ROOT

ROLE_FILTERS = {None: "Semua Peran", "admin": "Admin Sistem", "executive": "Pimpinan"}
ROLE_CHOICES = {"executive": "Pimpinan (Executive)", "admin": "Admin Sistem"}
STATUS_FILTERS = {None: "Semua Status", "active": "Aktif", "inactive": "Nonaktif"}
DEFAULTS = dict(au_search="", au_role=None, au_status=None, au_modal=None)


def timestamp(value):
    if value is None:
        return "Belum tercatat"
    local = value + timedelta(hours=7)
    month = ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des")[local.month - 1]
    return f"{local.day:02d} {month} {local.year}, {local:%H.%M} WIB"


def reset_filters():
    st.session_state["au_search"] = ""
    st.session_state["au_role"] = None
    st.session_state["au_status"] = None


def close_modal():
    modal = st.session_state.get("au_modal")
    if isinstance(modal, tuple):
        kind, uid = modal
        if kind == "create":
            st.session_state.pop("au_create_form_epoch", None)
        elif kind == "edit" and uid is not None:
            for key in (f"au_edit_display_{uid}", f"au_edit_role_{uid}", f"au_edit_active_{uid}"):
                st.session_state.pop(key, None)
        elif kind == "password" and uid is not None:
            st.session_state.pop(f"au_pw_form_epoch_{uid}", None)
    st.session_state["au_modal"] = None


def open_modal(kind, user_id=None):
    close_modal()
    st.session_state["au_modal"] = (kind, user_id)


def _run_dialog_action(action, *args, **kwargs):
    try:
        return action(st.session_state, *args, **kwargs), None
    except (AuthenticationRequired, AccessDenied, AuthenticationUnavailable):
        st.error("Akses berubah atau sesi berakhir. Masuk kembali melalui halaman utama.")
        st.stop()
    except UserManagementError as error:
        return None, str(error)
    except (pymysql.MySQLError, OSError, ValueError):
        return None, "Operasi belum dapat diproses. Periksa kembali data input lalu coba lagi."


@st.dialog("Tambah Pengguna Baru", width="small", on_dismiss=close_modal)
def create_dialog():
    page_guard("admin")
    epoch = st.session_state.setdefault("au_create_form_epoch", secrets.token_hex(8))
    with st.container(key="au_dialog"):
        st.caption("Akun baru akan langsung berstatus aktif dengan kata sandi tersimpan dalam format Argon2id.")
        with st.form("au_create_form_" + epoch, clear_on_submit=True, border=False):
            # Password inputs never bind persistent session_state keys and clear on submit.
            username = st.text_input(
                "Username *",
                max_chars=100,
                placeholder="Contoh: pimpinan_2 atau admin_bi",
                help="Gunakan huruf kecil, angka, dan garis bawah tanpa spasi.",
            )
            display_name = st.text_input(
                "Nama Tampilan *",
                max_chars=150,
                placeholder="Contoh: Budi Santoso",
            )
            role_code = st.selectbox(
                "Peran *",
                list(ROLE_CHOICES),
                format_func=ROLE_CHOICES.get,
            )
            password = st.text_input(
                "Kata Sandi *",
                type="password",
                max_chars=1024,
                help="Minimal 8 karakter.",
            )
            confirm_password = st.text_input(
                "Konfirmasi Kata Sandi *",
                type="password",
                max_chars=1024,
            )
            submitted = st.form_submit_button("Simpan Pengguna", type="primary", width="stretch")
        if st.button("Batal", key="au_create_cancel", width="stretch"):
            close_modal()
            st.rerun()
        if submitted:
            try:
                created, error = _run_dialog_action(
                    create_admin_user,
                    username=username,
                    display_name=display_name,
                    password=password,
                    confirm_password=confirm_password,
                    role_code=role_code,
                )
            finally:
                password = confirm_password = None
            if error:
                st.error(error)
            else:
                st.session_state["au_notice"] = (
                    f"Akun @{created['username']} ({created['display_name']}) berhasil ditambahkan sebagai {ROLE_CHOICES[created['role_code']]}."
                )
                close_modal()
                st.rerun()


@st.dialog("Ubah Akun Pengguna", width="small", on_dismiss=close_modal)
def edit_dialog(target, actor_user_id):
    page_guard("admin")
    uid = target["user_id"]
    is_self = uid == actor_user_id
    with st.container(key="au_dialog"):
        st.markdown(f"**Username:** `@{target['username']}`")
        display_name = st.text_input(
            "Nama Tampilan *",
            value=target["display_name"],
            key=f"au_edit_display_{uid}",
            max_chars=150,
        )
        role_options = list(ROLE_CHOICES)
        default_role_index = role_options.index(target["role_code"]) if target["role_code"] in role_options else 0
        role_code = st.selectbox(
            "Peran *",
            role_options,
            index=default_role_index,
            format_func=ROLE_CHOICES.get,
            key=f"au_edit_role_{uid}",
            disabled=is_self,
        )
        if is_self:
            st.caption("Admin tidak dapat mencabut peran admin atau menonaktifkan akunnya sendiri.")
        is_active = st.checkbox(
            "Akun aktif (dapat masuk ke sistem)",
            value=bool(target["is_active"]),
            key=f"au_edit_active_{uid}",
            disabled=is_self,
        )
        st.caption("Penghapusan akun permanen tidak tersedia demi menjaga jejak audit unggahan dan publikasi; gunakan status nonaktif.")
        left, right = st.columns(2, gap="small")
        with left:
            if st.button("Batal", key=f"au_edit_cancel_{uid}", width="stretch"):
                close_modal()
                st.rerun()
        with right:
            submitted = st.button("Simpan Perubahan", key=f"au_edit_submit_{uid}", type="primary", width="stretch")
        if submitted:
            updated, error = _run_dialog_action(
                update_admin_user,
                uid,
                display_name=display_name,
                role_code=target["role_code"] if is_self else role_code,
                is_active=True if is_self else bool(is_active),
            )
            if error:
                st.error(error)
            else:
                status_text = "Aktif" if updated["is_active"] else "Nonaktif"
                st.session_state["au_notice"] = (
                    f"Perubahan akun @{updated['username']} disimpan ({ROLE_CHOICES[updated['role_code']]} · {status_text})."
                )
                close_modal()
                st.rerun()


@st.dialog("Reset Kata Sandi", width="small", on_dismiss=close_modal)
def password_dialog(target):
    page_guard("admin")
    uid = target["user_id"]
    epoch = st.session_state.setdefault(f"au_pw_form_epoch_{uid}", secrets.token_hex(8))
    with st.container(key="au_dialog"):
        st.markdown(f"Atur ulang kata sandi untuk **{escape(target['display_name'])}** (`@{escape(target['username'])}`).")
        with st.form(f"au_pw_form_{uid}_" + epoch, clear_on_submit=True, border=False):
            # Password inputs never bind persistent session_state keys and clear on submit.
            new_password = st.text_input(
                "Kata Sandi Baru *",
                type="password",
                max_chars=1024,
                help="Minimal 8 karakter.",
            )
            confirm_password = st.text_input(
                "Konfirmasi Kata Sandi Baru *",
                type="password",
                max_chars=1024,
            )
            submitted = st.form_submit_button("Simpan Kata Sandi Baru", type="primary", width="stretch")
        if st.button("Batal", key=f"au_pw_cancel_{uid}", width="stretch"):
            close_modal()
            st.rerun()
        if submitted:
            try:
                updated, error = _run_dialog_action(
                    reset_admin_user_password,
                    uid,
                    new_password=new_password,
                    confirm_password=confirm_password,
                )
            finally:
                new_password = confirm_password = None
            if error:
                st.error(error)
            else:
                st.session_state["au_notice"] = f"Kata sandi akun @{updated['username']} berhasil diperbarui."
                close_modal()
                st.rerun()


def render():
    principal = page_guard("admin")
    for key, value in DEFAULTS.items():
        st.session_state.setdefault(key, value)
    st.html(
        "<style>"
        + asset_text(ROOT / "assets/css/admin_modern_shell.css")
        + asset_text(ROOT / "assets/css/admin_users.css")
        + "</style>"
    )
    with st.container(key="admin_page"), st.container(key="admin_users_page"), st.container(key="admin_users_redesign"):
        left, right = st.columns([4, 1.8], vertical_alignment="center")
        with left:
            page_header("Manajemen Pengguna")
        with right, st.container(key="au_new_user", horizontal=True, horizontal_alignment="right"):
            if st.button("Tambah Pengguna", key="au_open_create", type="primary", icon=":material/person_add:"):
                open_modal("create")
                st.rerun()
        if st.session_state.get("au_notice"):
            st.success(st.session_state.pop("au_notice"))

        result = admin.call(
            read_admin_users,
            search=st.session_state["au_search"],
            role=st.session_state["au_role"],
            status=st.session_state["au_status"],
        )
        summary = result["summary"]
        st.html(
            '<section class="au-summary" aria-label="Ringkasan akun pengguna">'
            f'<div class="au-card"><span>Total Akun</span><strong>{number(summary["total"])}</strong><small>Seluruh akun terdaftar di sistem</small></div>'
            f'<div class="au-card active"><span>Akun Aktif</span><strong>{number(summary["active"])}</strong><small>{number(summary["admin_active"])} admin · {number(summary["executive_active"])} pimpinan</small></div>'
            f'<div class="au-card"><span>Akun Nonaktif</span><strong>{number(summary["inactive"])}</strong><small>Dipertahankan untuk jejak audit</small></div>'
            "</section>"
        )

        with st.container(key="au_filters"):
            c1, c2, c3, c4 = st.columns([3.1, 1.8, 1.6, 1.5], gap="small", vertical_alignment="bottom")
            with c1:
                st.text_input(
                    "Cari username atau nama tampilan",
                    key="au_search",
                    placeholder="Cari username atau nama tampilan…",
                    label_visibility="collapsed",
                    icon=":material/search:",
                    max_chars=100,
                )
            with c2:
                st.selectbox("Peran", list(ROLE_FILTERS), format_func=ROLE_FILTERS.get, key="au_role")
            with c3:
                st.selectbox("Status", list(STATUS_FILTERS), format_func=STATUS_FILTERS.get, key="au_status")
            with c4:
                st.button("Reset filter", key="au_reset", on_click=reset_filters, icon=":material/restart_alt:", width="stretch")

        rows = result["rows"]
        with st.container(key="au_inventory"):
            st.html(
                '<div class="au-result-summary">'
                f'<strong>Menampilkan {number(len(rows))} dari {number(summary["total"])} akun</strong>'
                '<span>Penghapusan permanen dinonaktifkan demi keutuhan jejak audit unggahan dan publikasi.</span>'
                "</div>"
            )
            if not rows:
                st.html('<div class="au-empty" role="status">Tidak ada akun pengguna yang sesuai filter.</div>')
            else:
                st.html(
                    '<div class="au-table-head" aria-hidden="true">'
                    "<span>Pengguna</span><span>Peran</span><span>Status</span><span>Dibuat</span><span>Aksi</span>"
                    "</div>"
                )
                for row in rows:
                    uid = row["user_id"]
                    is_self = uid == principal.user_id
                    role_code = row["role_code"] or "none"
                    role_label = ROLE_FILTERS.get(role_code, "Belum diatur")
                    status_cls = "active" if row["is_active"] else "inactive"
                    status_label = "Aktif" if row["is_active"] else "Nonaktif"
                    self_badge = '<span class="au-self-tag">Anda</span>' if is_self else ""
                    with st.container(key=f"au_row_{uid}"):
                        col_id, col_role, col_status, col_time, col_actions = st.columns(
                            [2.2, 1.05, 0.95, 1.35, 2.25], gap="small", vertical_alignment="center"
                        )
                        with col_id:
                            st.html(
                                '<div class="au-identity">'
                                f'<strong>{escape(row["display_name"])}</strong>{self_badge}'
                                f'<small>@{escape(row["username"])}</small>'
                                "</div>"
                            )
                        with col_role:
                            st.html(f'<span class="au-chip {escape(role_code)}">{escape(role_label)}</span>')
                        with col_status:
                            st.html(f'<span class="au-chip {status_cls}">● {status_label}</span>')
                        with col_time:
                            st.html(f'<span class="au-time">{escape(timestamp(row["created_at"]))}</span>')
                        with col_actions:
                            a1, a2 = st.columns([0.85, 1.15], gap="small")
                            with a1:
                                if st.button("Ubah", key=f"au_edit_{uid}", width="stretch"):
                                    open_modal("edit", uid)
                                    st.rerun()
                            with a2:
                                if st.button("Reset Sandi", key=f"au_pw_{uid}", width="stretch"):
                                    open_modal("password", uid)
                                    st.rerun()

        st.html(
            '<aside class="au-governance">Perubahan status nonaktif atau peran berlaku segera pada permintaan berikutnya. Sistem selalu menjaga minimal 1 akun admin aktif.</aside>'
        )
        st.html(
            '<footer class="au-footer">Sistem Business Intelligence KSPPS BMT Lubuk Malako • Modul Administrasi &amp; Manajemen Pengguna</footer>'
        )

        modal = st.session_state.get("au_modal")
        if isinstance(modal, tuple):
            kind, target_id = modal
            if kind == "create":
                create_dialog()
            elif kind in ("edit", "password") and target_id is not None:
                all_rows = rows
                target = next((r for r in all_rows if r["user_id"] == target_id), None)
                if target is None:
                    full = admin.call(read_admin_users)
                    target = next((r for r in full["rows"] if r["user_id"] == target_id), None)
                if target is None:
                    close_modal()
                elif kind == "edit":
                    edit_dialog(target, principal.user_id)
                else:
                    password_dialog(target)
