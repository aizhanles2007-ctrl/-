"""Парольді қауіпсіз сақтау: парольдің өзі емес, оның хэші сақталады."""
import hashlib
import hmac
import secrets


def _digest(password: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000).hex()


def hash_password(password: str) -> str:
    salt = secrets.token_hex(8)
    return f"{salt}${_digest(password, salt)}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, digest = stored.split("$")
    except ValueError:
        return False
    return hmac.compare_digest(_digest(password, salt), digest)
