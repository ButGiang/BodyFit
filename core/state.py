"""Cầu nối Streamlit ↔ db: một kết nối dùng chung, cache dữ liệu đọc, xoá cache khi ghi."""
import os
from pathlib import Path

import streamlit as st

from . import db
from . import scan as scan_core

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "body.db"


@st.cache_resource
def conn():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    c = db.connect(DB_PATH)
    db.init(c)
    return c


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
def outfits():
    return db.list_outfits(conn())


@st.cache_data
def outfit_layers(oid):
    return db.get_outfit_layers(conn(), oid)


@st.cache_data
def setting(key, default=None):
    return db.get_setting(conn(), key, default)


_READS = [latest_body, latest_table, weights, sessions, body_long,
          items, item, chart, hw, feedback, brand_offset, outfits, outfit_layers, setting]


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
restore = _writer(db.restore)
seed_demo = _writer(db.seed_demo)
set_item_colors = _writer(db.set_item_colors)
save_outfit = _writer(db.save_outfit)
delete_outfit = _writer(db.delete_outfit)
set_setting = _writer(db.set_setting)


def backup_bytes():
    return db.backup_bytes(conn())


# ---------- scan ----------
def _secret(name, default=None):
    try:
        return st.secrets.get(name) or os.environ.get(name) or default
    except Exception:          # chưa có file secrets.toml
        return os.environ.get(name) or default


def api_key():
    return _secret("GEMINI_KEY") or _secret("GEMINI_API_KEY")


@st.cache_data(show_spinner="Đang đọc bảng size…", max_entries=50)
def scan(img_bytes: bytes, zones: tuple) -> dict:
    """Cache theo nội dung ảnh → cùng một ảnh không gọi API lần hai."""
    return scan_core.read_chart(img_bytes, zones, api_key(),
                                _secret("GEMINI_MODEL", "gemini-2.5-flash"))
