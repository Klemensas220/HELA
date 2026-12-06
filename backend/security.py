import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone
import jwt

def hash_password(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600_000)
    return f"{salt.hex()}:{digest.hex()}"


def verify_password(password, encoded):
    salt, expected = encoded.split(":")
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 600_000)
    return hmac.compare_digest(digest.hex(), expected)


def jwt_secret():
    secret = os.environ.get("HELA_JWT_SECRET", "")
    if len(secret) < 32:
        raise RuntimeError("Nustatykite HELA_JWT_SECRET (bent 32 simboliai)")
    return secret


def create_token(user_id):
    now = datetime.now(timezone.utc)
    return jwt.encode({"sub": str(user_id), "iat": now,
                       "exp": now + timedelta(hours=2)}, jwt_secret(), algorithm="HS256")


def decode_token(token):
    payload = jwt.decode(token, jwt_secret(), algorithms=["HS256"],
                         options={"require": ["sub", "iat", "exp"]})
    return int(payload["sub"])
