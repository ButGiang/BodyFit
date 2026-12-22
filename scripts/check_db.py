"""Kiểm tra kết nối PostgreSQL (Neon) từng bước, không in mật khẩu.

Chạy:  .venv\\Scripts\\python scripts\\check_db.py
"""
import socket
import sys
import time
import tomllib
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def step(name):
    print(f"\n[{time.strftime('%H:%M:%S')}] {name}…", flush=True)
    return time.time()


def done(t0, msg="OK"):
    print(f"    {msg}  ({time.time() - t0:.1f}s)", flush=True)


sec = ROOT / ".streamlit" / "secrets.toml"
try:
    url = tomllib.loads(sec.read_text("utf-8")).get("DATABASE_URL", "")
except Exception as e:
    sys.exit(f"Không đọc được {sec}: {e}")
if not url:
    sys.exit("secrets.toml chưa có DATABASE_URL.")
u = urlparse(url)
print("Host:", u.hostname, "| DB:", u.path.lstrip("/"), "| user:", u.username,
      "| có mật khẩu:", bool(u.password) and "*" not in u.password)

t = step("1. Phân giải DNS")
ips = sorted({a[4][0] for a in socket.getaddrinfo(u.hostname, 5432, proto=socket.IPPROTO_TCP)})
done(t, ", ".join(ips))

t = step("2. Mở cổng 5432")
socket.create_connection((u.hostname, 5432), timeout=8).close()
done(t)

import psycopg  # noqa: E402

print("\npsycopg", psycopg.__version__, "| libpq", psycopg.pq.version())
t = step("3. Đăng nhập PostgreSQL (TLS + mật khẩu)")
try:
    c = psycopg.connect(url, autocommit=True, prepare_threshold=None, connect_timeout=10)
except Exception as e:
    done(t, f"LỖI {type(e).__name__}: {e}")
    if "channel_binding" in url:
        t = step("3b. Thử lại không có channel_binding")
        try:
            c = psycopg.connect(url.replace("&channel_binding=require", "").replace("channel_binding=require&", ""),
                                autocommit=True, prepare_threshold=None, connect_timeout=10)
            done(t, "OK → hãy xoá '&channel_binding=require' khỏi DATABASE_URL")
        except Exception as e2:
            done(t, f"LỖI {type(e2).__name__}: {e2}")
            sys.exit(1)
    else:
        sys.exit(1)
else:
    done(t, c.execute("select version()").fetchone()[0][:60])

t = step("4. Tạo bảng / khởi tạo BodyFit")
from core import db  # noqa: E402
d = db.connect(url)
db.init(d)
done(t, f"{len(d.rows('select key from zones'))} vùng đo")

t = step("5. Đọc dữ liệu")
done(t, f"{len(db.sessions(d))} lần đo, {len(db.list_items(d))} món")
print("\nTất cả OK. Chạy lại run.bat là dùng được.")
