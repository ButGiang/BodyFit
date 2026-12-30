"""Cầu nối Streamlit ↔ db: một kết nối dùng chung, cache dữ liệu đọc, xoá cache khi ghi.

Có DATABASE_URL (secrets.toml hoặc biến môi trường) → PostgreSQL, không có → SQLite data/body.db.
"""
import os
import time
from pathlib import Path

import streamlit as st

from . import auth
from . import db
from . import scan as scan_core

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "body.db"


def _secret(name, default=None):
    try:
        v = st.secrets.get(name)
    except Exception:          # chưa có file secrets.toml
        v = None
    return v or os.environ.get(name) or default


@st.cache_resource(show_spinner="Đang kết nối tới cơ sở dữ liệu…")
def conn():
    url = _secret("DATABASE_URL")
    if url:
        c = db.connect(url)
    else:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        c = db.connect(DB_PATH)
    db.init(c)
    return c


def storage_label():
    return db.storage_label(conn())


def is_remote():
    return bool(_secret("DATABASE_URL"))


# ---------- đăng nhập ----------
def login_mode():
    """'on' khi đã cấu hình APP_USER + APP_PASSWORD_HASH; 'off' khi chạy trên máy không cấu hình;
    'misconfigured' khi chạy với CSDL online mà chưa cấu hình đăng nhập (chặn để không lộ dữ liệu)."""
    if _secret("APP_USER") and _secret("APP_PASSWORD_HASH"):
        return "on"
    return "misconfigured" if is_remote() or _secret("REQUIRE_LOGIN") else "off"


@st.cache_resource
def _login_guard():
    return {"fails": []}           # dùng chung mọi phiên: chống dò mật khẩu bằng cách tải lại trang


LOCK_AFTER, LOCK_WINDOW, LOCK_SECONDS = 8, 600, 300


def login_locked_for():
    g = _login_guard()
    now = time.time()
    g["fails"] = [t for t in g["fails"] if now - t < LOCK_WINDOW]
    if len(g["fails"]) >= LOCK_AFTER:
        return max(0, int(g["fails"][-1] + LOCK_SECONDS - now))
    return 0


def check_login(username, password):
    ok = auth.check_login(username, password, _secret("APP_USER"), _secret("APP_PASSWORD_HASH"))
    g = _login_guard()
    if ok:
        g["fails"] = []
    else:
        g["fails"].append(time.time())
        time.sleep(1)
    return ok


# ---------- đọc (có cache) ----------
@st.cache_data
def latest_body() -> dict:
    return {z: v for z, v, _ in db.latest_values(conn())}


@st.cache_data
def latest_table():
    return db.latest_values(conn())


@st.cache_data
def weights():
    return db.weights(conn())


@st.cache_data
def sessions():
    return db.sessions(conn())


@st.cache_data
def body_long():
    return db.body_long(conn())


@st.cache_data
def items():
    return db.list_items(conn())


@st.cache_data
def item(iid):
    return db.get_item(conn(), iid)


@st.cache_data
def chart(iid):
    return db.get_chart(conn(), iid)


@st.cache_data
def hw(iid):
    return db.get_hw(conn(), iid)


@st.cache_data
def feedback(iid):
    return db.list_feedback(conn(), iid)


@st.cache_data
def brand_offset(brand, category):
    return db.brand_offset(conn(), brand, category)


@st.cache_data
def images():
    return db.get_images(conn())


@st.cache_data
def image_stats():
    return db.image_stats(conn())


@st.cache_data
def refs():
    return db.list_refs(conn())


@st.cache_data
def outfits():
    return db.list_outfits(conn())


@st.cache_data
def outfit_layers(oid):
    return db.get_outfit_layers(conn(), oid)


@st.cache_data
def setting(key, default=None):
    return db.get_setting(conn(), key, default)


_READS = [latest_body, latest_table, weights, sessions, body_long,
          items, item, chart, hw, feedback, brand_offset, images, image_stats, refs, outfits, outfit_layers, setting]


def _invalidate():
    for f in _READS:
        f.clear()


def latest_weight():
    w = weights()
    return float(w["weight"].iloc[-1]) if not w.empty else None


# ---------- ghi (xoá cache sau khi ghi) ----------
def _writer(fn):
    def wrapped(*a, **k):
        out = fn(conn(), *a, **k)
        _invalidate()
        return out
    return wrapped


save_session = _writer(db.save_session)
delete_session = _writer(db.delete_session)
save_item = _writer(db.save_item)
delete_item = _writer(db.delete_item)
add_feedback = _writer(db.add_feedback)
delete_feedback = _writer(db.delete_feedback)
restore = _writer(db.restore)
seed_demo = _writer(db.seed_demo)
set_item_colors = _writer(db.set_item_colors)
save_outfit = _writer(db.save_outfit)
delete_outfit = _writer(db.delete_outfit)
set_setting = _writer(db.set_setting)
set_ref = _writer(db.set_ref)
confirm_ref = _writer(db.confirm_ref)
set_ref_altered = _writer(db.set_ref_altered)
update_item = _writer(db.update_item)
set_image_url = _writer(db.set_image_url)
set_item_image = _writer(db.set_item_image)


def backup_bytes():
    return db.backup_bytes(conn())


# ---------- scan ----------
def api_key():
    return _secret("GEMINI_KEY") or _secret("GEMINI_API_KEY")


@st.cache_data(show_spinner="Đang đọc bảng size…", max_entries=50)
def scan(img_bytes: bytes, zones: tuple) -> dict:
    """Cache theo nội dung ảnh → cùng một ảnh không gọi API lần hai."""
    return scan_core.read_chart(img_bytes, zones, api_key(),
                                _secret("GEMINI_MODEL", "gemini-2.5-flash"))
