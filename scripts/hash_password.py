"""Tạo giá trị APP_PASSWORD_HASH cho đăng nhập BodyFit.

Chạy:  .venv\\Scripts\\python scripts\\hash_password.py
Rồi dán dòng kết quả vào biến môi trường APP_PASSWORD_HASH trên Render
(hoặc vào .streamlit/secrets.toml khi chạy trên máy).
"""
import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core.auth import hash_password  # noqa: E402

pw = getpass.getpass("Mật khẩu mới: ")
if len(pw) < 8:
    sys.exit("Mật khẩu nên dài ít nhất 8 ký tự.")
if getpass.getpass("Nhập lại: ") != pw:
    sys.exit("Hai lần nhập không khớp.")
print("\nAPP_PASSWORD_HASH =")
print(hash_password(pw))
