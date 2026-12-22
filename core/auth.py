"""Mật khẩu: băm PBKDF2-SHA256 (thư viện chuẩn), không lưu mật khẩu gốc."""
import hashlib
import hmac
import secrets

ITERATIONS = 390_000


def hash_password(password, iterations=ITERATIONS):
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), iterations)
    return f"pbkdf2_sha256${iterations}${salt}${dk.hex()}"


def verify_password(password, stored):
    try:
        algo, iters, salt, digest = (stored or "").strip().split("$")
        if algo != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac("sha256", (password or "").encode("utf-8"), bytes.fromhex(salt), int(iters))
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(dk.hex(), digest)


def check_login(username, password, cfg_user, cfg_hash):
    """So khớp tên (không phân biệt hoa thường) và mật khẩu. Luôn chạy băm để thời gian phản hồi như nhau."""
    ok_pw = verify_password(password, cfg_hash)
    ok_user = hmac.compare_digest((username or "").strip().lower().encode(), (cfg_user or "").strip().lower().encode())
    return bool(cfg_user) and ok_user and ok_pw
