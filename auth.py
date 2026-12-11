import hashlib
import hmac
import secrets
import time

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, OperationalError

from database import get_engine


_SCRYPT_N = 2**14
_SCRYPT_R = 8
_SCRYPT_P = 1
_LOGIN_SESSION_SECONDS = 30 * 24 * 60 * 60


def _hash_password(password, salt):
    return hashlib.scrypt(
        password.encode("utf-8"),
        salt=bytes.fromhex(salt),
        n=_SCRYPT_N,
        r=_SCRYPT_R,
        p=_SCRYPT_P,
        dklen=64,
    ).hex()


def create_user(full_name, email, password):
    salt = secrets.token_hex(16)
    password_hash = _hash_password(password, salt)
    engine = get_engine()
    try:
        with engine.begin() as conn:
            conn.execute(
                text("""
                    INSERT INTO user_accounts (email, full_name, salt, password_hash)
                    VALUES (:email, :full_name, :salt, :password_hash)
                """),
                {
                    "email": email.strip().lower(),
                    "full_name": full_name.strip(),
                    "salt": salt,
                    "password_hash": password_hash,
                },
            )
        return True
    except IntegrityError:
        return False


def authenticate_user(email, password):
    engine = get_engine()
    with engine.connect() as conn:
        row = conn.execute(
            text("""
                SELECT full_name, salt, password_hash
                FROM user_accounts
                WHERE email = :email
            """),
            {"email": email.strip().lower()},
        ).fetchone()

    if not row:
        return None
    full_name, salt, stored_hash = row
    attempted_hash = _hash_password(password, salt)
    if hmac.compare_digest(attempted_hash, stored_hash):
        return {"name": full_name, "email": email.strip().lower()}
    return None


def create_login_session(email):
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    expires_at = int(time.time()) + _LOGIN_SESSION_SECONDS

    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(
            text("""
                INSERT INTO login_sessions (token_hash, email, expires_at)
                VALUES (:token_hash, :email, :expires_at)
            """),
            {
                "token_hash": token_hash,
                "email": email.strip().lower(),
                "expires_at": expires_at,
            },
        )

    return token


def get_user_from_login_session(token):
    if not isinstance(token, str) or not token or len(token) > 256:
        return None

    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    engine = get_engine()
    row = None
    for attempt in range(2):
        try:
            with engine.connect() as conn:
                row = conn.execute(
                    text("""
                        SELECT u.full_name, u.email
                        FROM login_sessions AS s
                        JOIN user_accounts AS u ON u.email = s.email
                        WHERE s.token_hash = :token_hash
                          AND s.revoked_at IS NULL
                          AND s.expires_at > :now_ts
                    """),
                    {"token_hash": token_hash, "now_ts": int(time.time())},
                ).fetchone()
            break
        except OperationalError:
            if attempt == 0:
                time.sleep(0.35)
                continue
            return None

    if row:
        return {"name": row[0], "email": row[1]}
    return None


def revoke_login_session(token):
    if not isinstance(token, str) or not token or len(token) > 256:
        return

    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(
            text("""
                UPDATE login_sessions
                SET revoked_at = CURRENT_TIMESTAMP
                WHERE token_hash = :token_hash
                  AND revoked_at IS NULL
            """),
            {"token_hash": token_hash},
        )
