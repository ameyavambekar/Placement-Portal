"""Accounts, sessions and password resets."""

import hashlib
import secrets
import time
import uuid
from typing import Any

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError

from .config import Settings
from .db import IntegrityErrors, transaction
from .errors import ApiError

MINUTE = 60
DAY = 24 * 60 * MINUTE

hasher = PasswordHasher()
# Checked when an address has no account, so the answer takes as long either way.
NO_ACCOUNT_HASH = hasher.hash(secrets.token_hex())


def now() -> int:
    return int(time.time())


def new_token() -> tuple[str, str]:
    """A random token for the person, and the hash of it for the database."""
    token = secrets.token_urlsafe(32)
    return token, hash_token(token)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def password_matches(password_hash: str, password: str) -> bool:
    try:
        return hasher.verify(password_hash, password)
    except VerificationError:
        return False


def take_attempt(conn: Any, kind: str, email: str, limit: int, seconds: int) -> bool:
    """Record an attempt, unless there were already `limit` within `seconds`.
    One statement, so attempts made at the same moment cannot slip past the limit."""
    conn.execute("DELETE FROM attempts WHERE created_at < ?", (now() - DAY,))
    cursor = conn.execute(
        "INSERT INTO attempts (kind, email, created_at) SELECT ?, ?, ? WHERE "
        "(SELECT count(*) FROM attempts WHERE kind = ? AND email = ? AND created_at > ?) < ?",
        (kind, email, now(), kind, email, now() - seconds, limit),
    )
    return cursor.rowcount == 1


def limit_emails(conn: Any, kind: str, email: str) -> None:
    """Applied before looking for an account, so being refused reveals nothing."""
    if not take_attempt(conn, kind, email, limit=5, seconds=60 * MINUTE):
        raise ApiError(
            429,
            "too_many_emails",
            "Too many emails were requested for this address. Try again in an hour.",
            {"Retry-After": str(60 * MINUTE)},
        )


def register(
    conn: Any, settings: Settings, email: str, password: str, role: str
) -> str | None:
    """Returns the token for the confirmation link, or None if the address already has
    an account. The caller must not reveal which."""
    limit_emails(conn, "register", email)
    password_hash = hasher.hash(password)
    if conn.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone():
        return None
    token, token_hash = new_token()
    conn.execute(
        "DELETE FROM pending_registrations WHERE expires_at < ?", (now() - 7 * DAY,)
    )
    conn.execute(
        "INSERT INTO pending_registrations "
        "(id, email, password_hash, role, token_hash, created_at, expires_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            str(uuid.uuid4()),
            email,
            password_hash,
            role,
            token_hash,
            now(),
            now() + settings.confirm_link_seconds,
        ),
    )
    return token


def confirm_email(conn: Any, token: str) -> None:
    try:
        with transaction(conn):
            row = conn.execute(
                "DELETE FROM pending_registrations WHERE token_hash = ? AND expires_at > ? "
                "RETURNING email, password_hash, role",
                (hash_token(token), now()),
            ).fetchone()
            if row is None:
                raise bad_link()
            _insert_user(conn, row["email"], row["password_hash"], row["role"])
            conn.execute(
                "DELETE FROM pending_registrations WHERE email = ?", (row["email"],)
            )
    except IntegrityErrors:
        raise bad_link() from None  # The address was confirmed by another link.


def create_admin(conn: Any, email: str, password: str) -> bool:
    try:
        _insert_user(conn, email, hasher.hash(password), "admin")
    except IntegrityErrors:
        return False
    return True


def _insert_user(conn: Any, email: str, password_hash: str, role: str) -> None:
    conn.execute(
        "INSERT INTO users (id, email, password_hash, role, created_at) "
        "VALUES (?, ?, ?, ?, ?)",
        (str(uuid.uuid4()), email, password_hash, role, now()),
    )


def bad_link() -> ApiError:
    return ApiError(
        400, "bad_link", "This link has expired or was already used. Ask for a new one."
    )


class NotConfirmed(Exception):
    """The password is right, but the email address is still to be confirmed.
    `token` is for a fresh link, or None if too many were sent lately."""

    def __init__(self, token: str | None) -> None:
        super().__init__()
        self.token = token


def sign_in(conn: Any, settings: Settings, email: str, password: str) -> dict:
    if not take_attempt(conn, "sign_in", email, limit=5, seconds=15 * MINUTE):
        raise ApiError(
            429,
            "too_many_attempts",
            "Too many failed attempts. Wait 15 minutes, or reset your password.",
            {"Retry-After": str(15 * MINUTE)},
        )
    user = conn.execute(
        "SELECT id, password_hash, role FROM users WHERE email = ?", (email,)
    ).fetchone()
    pending = None
    if user is None:
        pending = conn.execute(
            "SELECT id, password_hash FROM pending_registrations WHERE email = ? "
            "ORDER BY created_at DESC, rowid DESC LIMIT 1",
            (email,),
        ).fetchone()
    found = user or pending
    if not password_matches(found["password_hash"] if found else NO_ACCOUNT_HASH, password):
        raise wrong_sign_in()
    clear_attempts(conn, "sign_in", email)

    if user is None:
        raise NotConfirmed(_renew_confirmation(conn, settings, email, pending["id"]))

    token, token_hash = new_token()
    expires_at = now() + settings.session_seconds
    conn.execute("DELETE FROM sessions WHERE expires_at < ?", (now(),))
    # Only if the password is still the one just checked: a reset finishing at this
    # moment must not leave a session behind.
    cursor = conn.execute(
        "INSERT INTO sessions (token_hash, user_id, created_at, expires_at) "
        "SELECT ?, id, ?, ? FROM users WHERE id = ? AND password_hash = ?",
        (token_hash, now(), expires_at, user["id"], user["password_hash"]),
    )
    if cursor.rowcount != 1:
        raise wrong_sign_in()
    return {
        "token": token,
        "expires_at": expires_at,
        "user": {"email": email, "role": user["role"]},
    }


def _renew_confirmation(
    conn: Any, settings: Settings, email: str, pending_id: str
) -> str | None:
    if not take_attempt(conn, "register", email, limit=5, seconds=60 * MINUTE):
        return None
    token, token_hash = new_token()
    conn.execute(
        "UPDATE pending_registrations SET token_hash = ?, expires_at = ? WHERE id = ?",
        (token_hash, now() + settings.confirm_link_seconds, pending_id),
    )
    return token


def wrong_sign_in() -> ApiError:
    return ApiError(401, "wrong_sign_in", "The email address or password is not right.")


def clear_attempts(conn: Any, kind: str, email: str) -> None:
    conn.execute("DELETE FROM attempts WHERE kind = ? AND email = ?", (kind, email))


def session_user(conn: Any, token: str) -> dict | None:
    row = conn.execute(
        "SELECT users.email, users.role FROM sessions "
        "JOIN users ON users.id = sessions.user_id "
        "WHERE sessions.token_hash = ? AND sessions.expires_at > ?",
        (hash_token(token), now()),
    ).fetchone()
    return {"email": row["email"], "role": row["role"]} if row else None


def sign_out(conn: Any, token: str) -> None:
    conn.execute("DELETE FROM sessions WHERE token_hash = ?", (hash_token(token),))


def start_reset(conn: Any, settings: Settings, email: str) -> str | None:
    """Returns the token for the reset link, or None if the address has no account.
    The caller must not reveal which."""
    limit_emails(conn, "reset", email)
    user = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
    if user is None:
        return None
    token, token_hash = new_token()
    conn.execute("DELETE FROM password_resets WHERE expires_at < ?", (now(),))
    conn.execute(
        "INSERT INTO password_resets (token_hash, user_id, expires_at) VALUES (?, ?, ?)",
        (token_hash, user["id"], now() + settings.reset_link_seconds),
    )
    return token


def finish_reset(conn: Any, token: str, password: str) -> None:
    password_hash = hasher.hash(password)
    with transaction(conn):
        row = conn.execute(
            "DELETE FROM password_resets WHERE token_hash = ? AND expires_at > ? "
            "RETURNING user_id",
            (hash_token(token), now()),
        ).fetchone()
        if row is None:
            raise bad_link()
        user = (row["user_id"],)
        conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (password_hash, *user))
        conn.execute("DELETE FROM password_resets WHERE user_id = ?", user)
        conn.execute("DELETE FROM sessions WHERE user_id = ?", user)
        conn.execute(
            "DELETE FROM attempts WHERE kind = 'sign_in' "
            "AND email = (SELECT email FROM users WHERE id = ?)",
            user,
        )
