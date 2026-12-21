"""Lớp SQLite thuần (không phụ thuộc Streamlit). Mọi truy vấn dùng tham số '?'."""
import os
import shutil
import sqlite3
import tempfile
import threading
from datetime import date
from pathlib import Path

import pandas as pd

from .config import ZONES

SCHEMA = Path(__file__).with_name("schema.sql")
_LOCK = threading.RLock()          # Streamlit chạy nhiều luồng → khoá khi dùng chung kết nối
FEEDBACK_SCORE = {"chat": -2.0, "vua": 0.0, "rong": 2.0}


# ---------- kết nối ----------
def connect(path):
    c = sqlite3.connect(str(path), check_same_thread=False)
    c.execute("PRAGMA foreign_keys = ON")
    c.execute("PRAGMA journal_mode = WAL")
    c.execute("PRAGMA synchronous = NORMAL")
    return c


def init(c):
    with _LOCK:
        c.executescript(SCHEMA.read_text("utf-8"))
        # Nâng cấp CSDL cũ: thêm cột mới nếu chưa có (dữ liệu cũ giữ nguyên)
        cols = {r[1] for r in c.execute("PRAGMA table_info(items)")}
        for col in ("style", "color1", "color2"):
            if col not in cols:
                c.execute(f"ALTER TABLE items ADD COLUMN {col} TEXT")
        fcols = {r[1] for r in c.execute("PRAGMA table_info(feedback)")}
        if "predicted" not in fcols:
            c.execute("ALTER TABLE feedback ADD COLUMN predicted TEXT")
        with c:
            c.executemany(
                """INSERT INTO zones(key, label, grp, kind, guide, sort) VALUES (?,?,?,?,?,?)
                   ON CONFLICT(key) DO UPDATE SET label=excluded.label, grp=excluded.grp,
                   kind=excluded.kind, guide=excluded.guide, sort=excluded.sort""",
                [(k, l, g, kd, gd, i) for i, (k, l, g, kd, gd) in enumerate(ZONES)])


def _rows(c, sql, params=()):
    with _LOCK:
        return c.execute(sql, params).fetchall()


def _df(c, sql, params=()):
    with _LOCK:
        return pd.read_sql_query(sql, c, params=params)


# ---------- số đo cơ thể ----------
def save_session(c, measured_at, weight, values, note=""):
    with _LOCK, c:
        cur = c.execute("INSERT INTO sessions(measured_at, weight, note) VALUES (?,?,?)",
                        (measured_at, weight or None, note or None))
        sid = cur.lastrowid
        c.executemany("INSERT INTO body_values(session_id, zone, value_cm) VALUES (?,?,?)",
                      [(sid, z, float(v)) for z, v in values.items() if v])
    return sid


def delete_session(c, sid):
    with _LOCK, c:
        c.execute("DELETE FROM sessions WHERE id = ?", (sid,))


def latest_values(c):
    """Giá trị mới nhất của từng vùng (kể cả khi lần đo gần nhất không đo đủ)."""
    return _rows(c, """
        SELECT zone, value_cm, measured_at FROM (
          SELECT bv.zone, bv.value_cm, s.measured_at,
                 ROW_NUMBER() OVER (PARTITION BY bv.zone
                                    ORDER BY s.measured_at DESC, s.id DESC) AS rn
          FROM body_values bv JOIN sessions s ON s.id = bv.session_id)
        WHERE rn = 1""")


def weights(c):
    return _df(c, """SELECT measured_at, weight FROM sessions
                     WHERE weight IS NOT NULL ORDER BY measured_at, id""")


def sessions(c):
    return _df(c, "SELECT id, measured_at, weight, note FROM sessions ORDER BY measured_at DESC, id DESC")


def body_long(c):
    return _df(c, "SELECT session_id, zone, value_cm FROM body_values")


# ---------- đồ / bảng size ----------
def save_item(c, category, brand, name, url, stretch, chart_type, chart, note="", hw=None,
              style=None, color1=None, color2=None):
    hw = hw or {}
    order = list(dict.fromkeys([*chart, *hw]))
    with _LOCK, c:
        cur = c.execute(
            """INSERT INTO items(category, brand, name, url, stretch, chart_type, note, style,
                                 color1, color2)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (category, brand or None, name or None, url or None, int(bool(stretch)),
             chart_type, note or None, style or None, color1 or None, color2 or None))
        iid = cur.lastrowid
        c.executemany(
            "INSERT INTO chart_values(item_id, size, pos, zone, value_cm) VALUES (?,?,?,?,?)",
            [(iid, size, order.index(size), z, v) for size, zs in chart.items()
             for z, v in zs.items()])
        c.executemany(
            "INSERT INTO chart_ranges(item_id, size, pos, metric, lo, hi) VALUES (?,?,?,?,?,?)",
            [(iid, size, order.index(size), m, lo, hi) for size, r in hw.items()
             for m, (lo, hi) in r.items()])
    return iid


def list_items(c):
    return _df(c, """
        SELECT i.id, i.category, i.brand, i.name, i.url, i.chart_type, i.stretch, i.style, i.created_at,
               i.color1, i.color2,
               (SELECT GROUP_CONCAT(f.size || ':' || f.result, ', ')
                  FROM feedback f WHERE f.item_id = i.id) AS feedback
        FROM items i ORDER BY i.id DESC""")


def get_item(c, iid):
    with _LOCK:
        cur = c.execute("SELECT * FROM items WHERE id = ?", (iid,))
        row = cur.fetchone()
        return dict(zip([d[0] for d in cur.description], row)) if row else None


def get_chart(c, iid):
    chart = {}
    for size, z, v in _rows(c, """SELECT size, zone, value_cm FROM chart_values
                                  WHERE item_id = ? ORDER BY pos, size""", (iid,)):
        chart.setdefault(size, {})[z] = v
    return chart


def get_hw(c, iid):
    hw = {}
    for size, m, lo, hi in _rows(c, """SELECT size, metric, lo, hi FROM chart_ranges
                                      WHERE item_id = ? ORDER BY pos, size""", (iid,)):
        hw.setdefault(size, {})[m] = (lo, hi)
    return hw


def delete_item(c, iid):
    with _LOCK, c:
        c.execute("DELETE FROM items WHERE id = ?", (iid,))


def add_feedback(c, item_id, size, result, note="", predicted=None):
    predicted = predicted if predicted in FEEDBACK_SCORE else None
    with _LOCK, c:
        c.execute("INSERT INTO feedback(item_id, size, result, note, predicted) VALUES (?,?,?,?,?)",
                  (item_id, size, result, note or None, predicted))


def list_feedback(c, item_id):
    return _df(c, """SELECT id, created_at, size, predicted, result, note FROM feedback
                     WHERE item_id = ? ORDER BY id DESC""", (item_id,))


def brand_offset(c, brand, category):
    """
    Hiệu chỉnh theo hãng từ phản hồi, chỉ tính phần CHÊNH giữa thực tế và dự đoán của app:
    app đoán 'vừa' mà mặc thấy 'chật' → đồ hãng này thực tế nhỏ hơn bảng size → trừ bớt số đo.
    App đã đoán 'chật' và đúng là chật → không hiệu chỉnh. Phản hồi cũ chưa có dự đoán coi như
    app đoán 'vừa'. Co về 0 khi ít phản hồi, giới hạn ±4 cm.
    """
    if not brand:
        return 0.0, 0
    rows = _rows(c, """SELECT f.result, f.predicted FROM feedback f JOIN items i ON i.id = f.item_id
                       WHERE i.brand = ? COLLATE NOCASE AND i.category = ?""",
                 (brand.strip(), category))
    n = len(rows)
    if n == 0:
        return 0.0, 0
    mean = sum(FEEDBACK_SCORE[res] - FEEDBACK_SCORE.get(pred or "vua", 0.0) for res, pred in rows) / n
    off = mean * n / (n + 1)
    return round(max(-4.0, min(4.0, off)), 1), n


# ---------- sao lưu ----------
def backup_bytes(c):
    tmp = tempfile.mkdtemp()
    path = os.path.join(tmp, "backup.db")
    try:
        dst = sqlite3.connect(path)
        with _LOCK:
            c.backup(dst)
        dst.close()
        with open(path, "rb") as f:
            return f.read()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def restore(c, data: bytes):
    tmp = tempfile.mkdtemp()
    path = os.path.join(tmp, "restore.db")
    try:
        with open(path, "wb") as f:
            f.write(data)
        src = sqlite3.connect(path)
        try:
            names = {r[0] for r in src.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if not {"sessions", "body_values", "items", "chart_values"} <= names:
                raise ValueError("File không phải bản sao lưu của app này.")
            with _LOCK:
                src.backup(c)
        finally:
            src.close()
        init(c)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------- dữ liệu mẫu ----------
def seed_demo(c):
    """Thêm dữ liệu mẫu. Trả về False nếu đã có dữ liệu mẫu (không thêm trùng)."""
    if _rows(c, "SELECT 1 FROM items WHERE brand = 'Demo' LIMIT 1") or \
            _rows(c, "SELECT 1 FROM sessions WHERE note = 'Dữ liệu mẫu' LIMIT 1"):
        return False
    save_session(c, date.today().isoformat(), 65, {
        "height": 170, "neck": 38, "shoulder": 44, "chest": 92, "waist": 78,
        "sleeve": 60, "bicep": 30, "torso": 62, "hip": 94, "thigh": 55, "inseam": 76,
        "knee": 37, "calf": 36, "outseam": 100, "foot_len": 25.5, "foot_width": 9.8}, "Dữ liệu mẫu")
    save_item(c, "ao", "Demo", "Áo thun basic", "", False, "garment", {
        "S": {"chest": 96, "shoulder": 42, "torso": 66},
        "M": {"chest": 100, "shoulder": 44, "torso": 68},
        "L": {"chest": 104, "shoulder": 46, "torso": 70},
        "XL": {"chest": 110, "shoulder": 48, "torso": 72}},
        hw={"S": {"height": (155, 163), "weight": (48, 55)},
            "M": {"height": (163, 170), "weight": (55, 63)},
            "L": {"height": (170, 176), "weight": (63, 70)},
            "XL": {"height": (176, 182), "weight": (70, 78)}}, style="regular")
    save_item(c, "quan_jean", "Demo", "Quần jean slim", "", True, "garment", {
        "29": {"waist": 76, "hip": 94, "thigh": 56, "inseam": 76},
        "30": {"waist": 79, "hip": 97, "thigh": 58, "inseam": 77},
        "31": {"waist": 81, "hip": 99, "thigh": 59.5, "inseam": 77},
        "32": {"waist": 84, "hip": 102, "thigh": 61, "inseam": 78}}, style="slim")
    save_item(c, "quan", "Demo", "Quần kaki (bảng theo cân nặng)", "", False, "garment", {},
              hw={"29": {"height": (160, 168), "weight": (55, 60)},
                  "30": {"height": (165, 172), "weight": (60, 66)},
                  "31": {"height": (168, 175), "weight": (66, 72)},
                  "32": {"height": (170, 178), "weight": (72, 78)}}, style="straight")
    save_item(c, "giay", "Demo", "Giày chạy bộ", "", False, "body", {
        "40": {"foot_len": 25.0}, "41": {"foot_len": 25.5},
        "42": {"foot_len": 26.0}, "43": {"foot_len": 26.5}})
    save_item(c, "ao_khoac", "Demo", "Áo khoác bomber", "", False, "garment", {
        "M": {"chest": 108, "shoulder": 45, "sleeve": 61},
        "L": {"chest": 112, "shoulder": 47, "sleeve": 62}}, style="regular",
        color1="#4B5320", color2="#1C1C1E")
    save_item(c, "polo", "Demo", "Áo polo trắng", "", False, "garment", {
        "M": {"chest": 100, "shoulder": 44}, "L": {"chest": 104, "shoulder": 46}}, style="slim",
        color1="#F5F5F2", color2="#1F2A44")
    save_item(c, "dep", "Demo", "Sandal da", "", False, "body", {
        "41": {"foot_len": 25.5}, "42": {"foot_len": 26.0}}, color1="#6B4423")
    with _LOCK, c:
        for name, c1, c2 in (("Áo thun basic", "#1F2A44", None), ("Quần jean slim", "#3B5B8C", "#B5835A"),
                             ("Quần kaki (bảng theo cân nặng)", "#C3B091", None),
                             ("Giày chạy bộ", "#F5F5F2", "#C62828")):
            c.execute("UPDATE items SET color1 = ?, color2 = ? WHERE brand = 'Demo' AND name = ? "
                      "AND color1 IS NULL", (c1, c2, name))
    return True


# ---------- màu sắc / bộ phối ----------
def set_item_colors(c, iid, color1, color2=None):
    with _LOCK, c:
        c.execute("UPDATE items SET color1 = ?, color2 = ? WHERE id = ?",
                  (color1 or None, color2 or None, iid))


def save_outfit(c, name, occasion, note, score, layers):
    """layers = {'inner': {'id'?, 'cat', 'c1', 'c2', 'label'}, ...}"""
    with _LOCK, c:
        cur = c.execute("INSERT INTO outfits(name, occasion, note, score) VALUES (?,?,?,?)",
                        (name, occasion or None, note or None, score))
        oid = cur.lastrowid
        c.executemany(
            """INSERT INTO outfit_layers(outfit_id, layer, item_id, category, color1, color2, label)
               VALUES (?,?,?,?,?,?,?)""",
            [(oid, l, d.get("id"), d.get("cat"), d["c1"], d.get("c2"), d.get("label"))
             for l, d in layers.items() if d and d.get("c1")])
    return oid


def list_outfits(c):
    return _df(c, "SELECT id, name, occasion, note, score, created_at FROM outfits ORDER BY id DESC")


def get_outfit_layers(c, oid):
    out = {}
    for l, iid, cat, c1, c2, label in _rows(c, """
            SELECT layer, item_id, category, color1, color2, label FROM outfit_layers
            WHERE outfit_id = ?""", (oid,)):
        d = {"cat": cat, "c1": c1, "c2": c2, "label": label}
        if iid is not None:
            d["id"] = iid
        out[l] = d
    return out


def delete_outfit(c, oid):
    with _LOCK, c:
        c.execute("DELETE FROM outfits WHERE id = ?", (oid,))


def get_setting(c, key, default=None):
    rows = _rows(c, "SELECT value FROM settings WHERE key = ?", (key,))
    return rows[0][0] if rows and rows[0][0] is not None else default


def set_setting(c, key, value):
    with _LOCK, c:
        c.execute("""INSERT INTO settings(key, value) VALUES (?, ?)
                     ON CONFLICT(key) DO UPDATE SET value = excluded.value""", (key, value))
