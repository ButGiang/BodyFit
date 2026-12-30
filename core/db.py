"""Lớp lưu trữ: SQLite (chạy trên máy) hoặc PostgreSQL (khi có DATABASE_URL). Không phụ thuộc Streamlit.

SQL viết một lần theo cú pháp chung với tham số '?'. Với Postgres tự đổi '?' → '%s'
và GROUP_CONCAT → string_agg (xem to_pg).
"""
import json
import os
import sqlite3
import tempfile
import threading
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

import pandas as pd

from .config import VN_TZ, ZONES, today

HERE = Path(__file__).parent
SCHEMA = {"sqlite": HERE / "schema.sql", "pg": HERE / "schema_pg.sql"}
FEEDBACK_SCORE = {"chat": -2.0, "vua": 0.0, "rong": 2.0}
# Thứ tự bảng theo khoá ngoại (cha trước, con sau) — dùng cho sao lưu / khôi phục
TABLES = ["sessions", "body_values", "items", "item_images", "chart_values", "chart_ranges", "feedback",
          "outfits", "outfit_layers", "settings"]
ID_TABLES = ["sessions", "items", "feedback", "outfits"]
IDLE_PING = 60            # giây: lâu không dùng thì kiểm tra lại kết nối Postgres (Neon tự ngắt khi rảnh)


def to_pg(sql):
    return sql.replace("%", "%%").replace("?", "%s").replace("GROUP_CONCAT(", "string_agg(")


def _py(v):
    """numpy int64/float64 → kiểu Python (psycopg và sqlite3 không nhận kiểu numpy)."""
    if v is None or isinstance(v, (str, bytes, int, float)):
        return v
    return v.item() if hasattr(v, "item") else v


def _params(p):
    return tuple(_py(v) for v in p)


class DB:
    def __init__(self, target):
        t = str(target)
        self.kind = "pg" if t.startswith(("postgres://", "postgresql://")) else "sqlite"
        self.target = t
        self.lock = threading.RLock()
        self._raw = None
        self._last = 0.0
        self._open()

    # ----- kết nối -----
    def _open(self):
        if self.kind == "pg":
            import psycopg
            # prepare_threshold=None: tương thích PgBouncer / pooled connection của Neon
            self._raw = psycopg.connect(self.target, autocommit=True, prepare_threshold=None,
                                        connect_timeout=8)
        else:
            c = sqlite3.connect(self.target, check_same_thread=False, isolation_level=None)
            c.execute("PRAGMA foreign_keys = ON")
            c.execute("PRAGMA journal_mode = WAL")
            c.execute("PRAGMA synchronous = NORMAL")
            # Gộp WAL vào file .db sau mỗi lần ghi. Mặc định chờ đủ ~4 MB nên với CSDL nhỏ, dữ liệu
            # nằm mãi trong body.db-wal và chép riêng body.db sẽ thiếu dữ liệu.
            c.execute("PRAGMA wal_autocheckpoint = 1")
            self._raw = c
        self._last = time.monotonic()

    def _conn_error(self, e):
        if self.kind != "pg":
            return False
        import psycopg
        return isinstance(e, (psycopg.OperationalError, psycopg.InterfaceError))

    def _alive(self):
        if self.kind != "pg":
            return
        r = self._raw
        if r.closed or r.broken or time.monotonic() - self._last > IDLE_PING:
            try:
                if r.closed or r.broken:
                    raise ConnectionError
                r.execute("SELECT 1")
            except Exception:
                try:
                    r.close()
                except Exception:
                    pass
                self._open()

    def sql(self, q):
        return to_pg(q) if self.kind == "pg" else q

    def close(self):
        try:
            self._raw.close()
        except Exception:
            pass

    # ----- đọc -----
    def query(self, q, params=()):
        """(rows, cột). Tự kết nối lại một lần nếu Postgres bị ngắt."""
        with self.lock:
            for attempt in (0, 1):
                try:
                    self._alive()
                    cur = self._raw.execute(self.sql(q), _params(params))
                    rows = cur.fetchall() if cur.description else []
                    cols = [d[0] for d in cur.description] if cur.description else []
                    self._last = time.monotonic()
                    return rows, cols
                except Exception as e:
                    if attempt or not self._conn_error(e):
                        raise
                    self._open()

    def rows(self, q, params=()):
        return self.query(q, params)[0]

    def df(self, q, params=()):
        rows, cols = self.query(q, params)
        return pd.DataFrame([tuple(r) for r in rows], columns=cols)

    def one(self, q, params=()):
        rows, cols = self.query(q, params)
        return dict(zip(cols, rows[0])) if rows else None

    def columns(self, table):
        if self.kind == "pg":
            return {r[0] for r in self.rows(
                "SELECT column_name FROM information_schema.columns "
                "WHERE table_schema = current_schema() AND table_name = ?", (table,))}
        return {r[1] for r in self.rows(f"PRAGMA table_info({table})")}

    # ----- ghi (giao dịch) -----
    @contextmanager
    def tx(self):
        with self.lock:
            self._alive()
            if self.kind == "pg":
                with self._raw.transaction():
                    yield _Tx(self)
            else:
                self._raw.execute("BEGIN")
                try:
                    yield _Tx(self)
                except BaseException:
                    self._raw.execute("ROLLBACK")
                    raise
                self._raw.execute("COMMIT")
            self._last = time.monotonic()


class _Tx:
    def __init__(self, db):
        self.db = db

    def execute(self, q, params=()):
        return self.db._raw.execute(self.db.sql(q), _params(params))

    def executemany(self, q, seq):
        seq = [_params(p) for p in seq]
        if not seq:
            return
        if self.db.kind == "pg":
            with self.db._raw.cursor() as cur:
                cur.executemany(self.db.sql(q), seq)
        else:
            self.db._raw.executemany(q, seq)

    def insert(self, q, params=()):
        """INSERT và trả về id vừa tạo."""
        if self.db.kind == "pg":
            return self.execute(q + " RETURNING id", params).fetchone()[0]
        return self.execute(q, params).lastrowid


def connect(target):
    return DB(target)


def _statements(script):
    out = []
    for chunk in script.split(";"):
        body = "\n".join(l for l in chunk.splitlines() if not l.strip().startswith("--")).strip()
        if body:
            out.append(body)
    return out


def init(c):
    with c.tx() as t:
        for s in _statements(SCHEMA[c.kind].read_text("utf-8")):
            t.execute(s)
    # Nâng cấp CSDL cũ: thêm cột mới nếu chưa có (dữ liệu cũ giữ nguyên)
    items_cols, fb_cols = c.columns("items"), c.columns("feedback")
    with c.tx() as t:
        for col in ("style", "color1", "color2", "ref_size", "ref_altered", "ref_body", "image_url"):
            if col not in items_cols:
                t.execute(f"ALTER TABLE items ADD COLUMN {col} TEXT")
        for col in ("predicted", "predicted_circ"):
            if col not in fb_cols:
                t.execute(f"ALTER TABLE feedback ADD COLUMN {col} TEXT")
        if "altered" not in fb_cols:
            t.execute("ALTER TABLE feedback ADD COLUMN altered INTEGER NOT NULL DEFAULT 0")
        t.executemany(
            """INSERT INTO zones(key, label, grp, kind, guide, sort) VALUES (?,?,?,?,?,?)
               ON CONFLICT(key) DO UPDATE SET label=excluded.label, grp=excluded.grp,
               kind=excluded.kind, guide=excluded.guide, sort=excluded.sort""",
            [(k, l, g, kd, gd, i) for i, (k, l, g, kd, gd) in enumerate(ZONES)])
    # Món mẫu đặt từ bản cũ chưa ghi số đo cơ thể → coi như vẫn vừa với số đo hiện tại
    old = [r[0] for r in c.rows("SELECT id FROM items WHERE ref_size IS NOT NULL AND ref_body IS NULL")]
    body = body_snapshot(c) if old else None
    if body:
        with c.tx() as t:
            t.executemany("UPDATE items SET ref_body = ? WHERE id = ?", [(body, i) for i in old])


def storage_label(c):
    if c.kind == "pg":
        from urllib.parse import urlparse
        u = urlparse(c.target)
        return f"PostgreSQL · {u.hostname or '?'} / {(u.path or '/').lstrip('/') or 'postgres'}"
    return f"SQLite · {Path(c.target).name}"


# ---------- số đo cơ thể ----------
def save_session(c, measured_at, weight, values, note=""):
    with c.tx() as t:
        sid = t.insert("INSERT INTO sessions(measured_at, weight, note) VALUES (?,?,?)",
                       (measured_at, weight or None, note or None))
        t.executemany("INSERT INTO body_values(session_id, zone, value_cm) VALUES (?,?,?)",
                      [(sid, z, float(v)) for z, v in values.items() if v])
    return sid


def delete_session(c, sid):
    with c.tx() as t:
        t.execute("DELETE FROM sessions WHERE id = ?", (sid,))


def latest_values(c):
    """Giá trị mới nhất của từng vùng (kể cả khi lần đo gần nhất không đo đủ)."""
    return [tuple(r) for r in c.rows("""
        SELECT zone, value_cm, measured_at FROM (
          SELECT bv.zone, bv.value_cm, s.measured_at,
                 ROW_NUMBER() OVER (PARTITION BY bv.zone
                                    ORDER BY s.measured_at DESC, s.id DESC) AS rn
          FROM body_values bv JOIN sessions s ON s.id = bv.session_id) AS t
        WHERE rn = 1""")]


def body_snapshot(c):
    """Số đo cơ thể mới nhất dạng JSON, để ghi kèm món mẫu; None nếu chưa có số đo."""
    out = {z: v for z, v, _ in latest_values(c)}
    w = c.rows("SELECT weight FROM sessions WHERE weight IS NOT NULL ORDER BY measured_at DESC, id DESC LIMIT 1")
    if w:
        out["weight"] = w[0][0]
    return json.dumps(out) if out else None


def weights(c):
    return c.df("""SELECT measured_at, weight FROM sessions
                   WHERE weight IS NOT NULL ORDER BY measured_at, id""")


def sessions(c):
    return c.df("SELECT id, measured_at, weight, note FROM sessions ORDER BY measured_at DESC, id DESC")


def body_long(c):
    return c.df("SELECT session_id, zone, value_cm FROM body_values")


# ---------- đồ / bảng size ----------
def save_item(c, category, brand, name, url, stretch, chart_type, chart, note="", hw=None,
              style=None, color1=None, color2=None, ref_size=None, image_url=None):
    hw = hw or {}
    order = list(dict.fromkeys([*chart, *hw]))
    ref_size = ref_size if ref_size in chart else None
    ref_body = body_snapshot(c) if ref_size else None
    with c.tx() as t:
        iid = t.insert(
            """INSERT INTO items(category, brand, name, url, stretch, chart_type, note, style,
                                 color1, color2, ref_size, ref_body, image_url)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (category, brand or None, name or None, url or None, int(bool(stretch)),
             chart_type, note or None, style or None, color1 or None, color2 or None,
             ref_size, ref_body, image_url or None))
        t.executemany(
            "INSERT INTO chart_values(item_id, size, pos, zone, value_cm) VALUES (?,?,?,?,?)",
            [(iid, size, order.index(size), z, v) for size, zs in chart.items() for z, v in zs.items()])
        t.executemany(
            "INSERT INTO chart_ranges(item_id, size, pos, metric, lo, hi) VALUES (?,?,?,?,?,?)",
            [(iid, size, order.index(size), m, lo, hi) for size, r in hw.items()
             for m, (lo, hi) in r.items()])
    return iid


def list_items(c):
    return c.df("""
        SELECT i.id, i.category, i.brand, i.name, i.url, i.chart_type, i.stretch, i.style, i.created_at,
               i.color1, i.color2, i.ref_size, i.image_url,
               (SELECT GROUP_CONCAT(f.size || ':' || f.result, ', ')
                  FROM feedback f WHERE f.item_id = i.id) AS feedback
        FROM items i ORDER BY i.id DESC""")


def get_item(c, iid):
    return c.one("SELECT * FROM items WHERE id = ?", (iid,))


def get_chart(c, iid):
    chart = {}
    for size, z, v in c.rows("""SELECT size, zone, value_cm FROM chart_values
                                WHERE item_id = ? ORDER BY pos, size""", (iid,)):
        chart.setdefault(size, {})[z] = v
    return chart


def get_hw(c, iid):
    hw = {}
    for size, m, lo, hi in c.rows("""SELECT size, metric, lo, hi FROM chart_ranges
                                    WHERE item_id = ? ORDER BY pos, size""", (iid,)):
        hw.setdefault(size, {})[m] = (lo, hi)
    return hw


def update_item(c, iid, brand, name, url, stretch, chart_type, chart, hw=None, style=None):
    """Sửa thông tin và thay toàn bộ bảng size của một món. Giữ phản hồi và màu;
    giữ mẫu chuẩn nếu size đó vẫn còn và bảng vẫn là số đo sản phẩm."""
    hw = hw or {}
    order = list(dict.fromkeys([*chart, *hw]))
    cur = c.one("SELECT ref_size, ref_altered FROM items WHERE id = ?", (iid,)) or {}
    ref = cur.get("ref_size")
    ref = ref if (ref in chart and chart_type == "garment") else None
    altered = {z: v for z, v in _altered(cur.get("ref_altered")).items() if z in chart.get(ref, {})}
    with c.tx() as t:
        t.execute("""UPDATE items SET brand = ?, name = ?, url = ?, stretch = ?, chart_type = ?, style = ?,
                     ref_size = ?, ref_altered = ? WHERE id = ?""",
                  (brand or None, name or None, url or None, int(bool(stretch)), chart_type, style or None,
                   ref, json.dumps(altered) if altered else None, iid))
        t.execute("DELETE FROM chart_values WHERE item_id = ?", (iid,))
        t.execute("DELETE FROM chart_ranges WHERE item_id = ?", (iid,))
        t.executemany(
            "INSERT INTO chart_values(item_id, size, pos, zone, value_cm) VALUES (?,?,?,?,?)",
            [(iid, size, order.index(size), z, v) for size, zs in chart.items() for z, v in zs.items()])
        t.executemany(
            "INSERT INTO chart_ranges(item_id, size, pos, metric, lo, hi) VALUES (?,?,?,?,?,?)",
            [(iid, size, order.index(size), m, lo, hi) for size, r in hw.items() for m, (lo, hi) in r.items()])


def set_image_url(c, iid, url):
    with c.tx() as t:
        t.execute("UPDATE items SET image_url = ? WHERE id = ?", (url or None, iid))


def set_item_image(c, iid, thumb):
    """Lưu (thumb = dict từ images.make_thumb) hoặc xoá (None) ảnh tải lên của một món."""
    with c.tx() as t:
        t.execute("DELETE FROM item_images WHERE item_id = ?", (iid,))
        if thumb:
            t.execute("INSERT INTO item_images(item_id, mime, data, width, height, size) VALUES (?,?,?,?,?,?)",
                      (iid, thumb["mime"], thumb["data"], thumb.get("width"), thumb.get("height"), thumb.get("size")))


def get_images(c):
    """{item_id: thumb} của mọi ảnh tải lên."""
    return {r[0]: {"mime": r[1], "data": r[2], "width": r[3], "height": r[4], "size": r[5]}
            for r in c.rows("SELECT item_id, mime, data, width, height, size FROM item_images")}


def image_stats(c):
    r = c.rows("SELECT COUNT(*), COALESCE(SUM(size), 0) FROM item_images")[0]
    n_url = c.rows("SELECT COUNT(*) FROM items WHERE image_url IS NOT NULL")[0][0]
    return {"uploaded": int(r[0]), "bytes": int(r[1]), "links": int(n_url)}


def set_ref(c, iid, size):
    """Đặt (size) hoặc bỏ (None) món đồ làm mẫu chuẩn. Số đo sau khi sửa của size cũ bị xoá theo."""
    body = body_snapshot(c) if size else None
    with c.tx() as t:
        t.execute("UPDATE items SET ref_size = ?, ref_altered = NULL, ref_body = ? WHERE id = ?",
                  (size or None, body, iid))


def confirm_ref(c, iid):
    """Món mẫu vẫn mặc vừa với số đo hiện tại → lấy số đo hiện tại làm mốc mới."""
    body = body_snapshot(c)
    with c.tx() as t:
        t.execute("UPDATE items SET ref_body = ? WHERE id = ?", (body, iid))


def _altered(text):
    return json.loads(text) if text else {}


def set_ref_altered(c, iid, values):
    """Số đo của size mẫu sau khi sửa đồ: {vùng: cm} các vùng đã đổi; rỗng = chưa sửa gì."""
    with c.tx() as t:
        t.execute("UPDATE items SET ref_altered = ? WHERE id = ?", (json.dumps(values) if values else None, iid))


def list_refs(c):
    """Các món mẫu chuẩn kèm số đo của đúng size đã chọn (đồ đã sửa thì lấy số sau khi sửa)."""
    out = {}
    for iid, cat, sty, stc, ct, br, nm, rs, alt, rb, z, v in c.rows("""
            SELECT i.id, i.category, i.style, i.stretch, i.chart_type, i.brand, i.name, i.ref_size,
                   i.ref_altered, i.ref_body, cv.zone, cv.value_cm
            FROM items i JOIN chart_values cv ON cv.item_id = i.id AND cv.size = i.ref_size
            WHERE i.ref_size IS NOT NULL ORDER BY i.id"""):
        d = out.setdefault(iid, {"id": iid, "category": cat, "brand": br, "style": sty, "stretch": bool(stc),
                                 "chart_type": ct, "size": rs, "values": {}, "altered": _altered(alt),
                                 "body": json.loads(rb) if rb else {},
                                 "label": " · ".join(x for x in (br, nm) if x) or f"Món #{iid}"})
        d["values"][z] = d["altered"].get(z, v)
    for d in out.values():
        d["offset"] = brand_offset(c, d["brand"], d["category"])[0]
    return list(out.values())


def delete_item(c, iid):
    with c.tx() as t:
        t.execute("DELETE FROM items WHERE id = ?", (iid,))


def add_feedback(c, item_id, size, result, note="", predicted=None, predicted_circ=None, altered=False):
    """predicted: dự đoán chung của size; predicted_circ: dự đoán chỉ xét số đo vòng (fit.circ_verdict),
    'na' = bảng size không có số đo vòng để so. altered: đã bóp / nới món đồ trước khi mặc thấy như vậy."""
    predicted = predicted if predicted in FEEDBACK_SCORE else None
    predicted_circ = predicted_circ if predicted_circ in (*FEEDBACK_SCORE, "na") else None
    with c.tx() as t:
        t.execute("INSERT INTO feedback(item_id, size, result, note, predicted, predicted_circ, altered) "
                  "VALUES (?,?,?,?,?,?,?)",
                  (item_id, size, result, note or None, predicted, predicted_circ, int(bool(altered))))


def list_feedback(c, item_id):
    return c.df("""SELECT id, created_at, size, predicted, result, altered, note FROM feedback
                   WHERE item_id = ? ORDER BY id DESC""", (item_id,))


def delete_feedback(c, fid):
    with c.tx() as t:
        t.execute("DELETE FROM feedback WHERE id = ?", (fid,))


def brand_offset(c, brand, category):
    """
    Hiệu chỉnh theo hãng từ phản hồi, chỉ tính phần CHÊNH giữa thực tế và dự đoán của app:
    app đoán 'vừa' mà mặc thấy 'chật' → đồ hãng này thực tế nhỏ hơn bảng size → trừ bớt số đo.
    App đã đoán 'chật' và đúng là chật → không hiệu chỉnh. Phản hồi cũ chưa có dự đoán coi như
    app đoán 'vừa'. Co về 0 khi ít phản hồi, giới hạn ±4 cm.
    Hiệu chỉnh chỉ cộng vào số đo vòng nên so với dự đoán của riêng số đo vòng (predicted_circ): app báo
    'chật' vì ống ngắn mà mặc thấy 'vừa' → không hiệu chỉnh. Phản hồi cũ chưa có → dùng dự đoán chung.
    Đồ đã bóp / nới thì mặc vừa hay không là do thợ sửa, không nói gì về hãng → bỏ qua.
    """
    if not brand:
        return 0.0, 0
    rows = c.rows("""SELECT f.result, f.predicted, f.predicted_circ FROM feedback f JOIN items i ON i.id = f.item_id
                     WHERE lower(i.brand) = lower(?) AND i.category = ? AND f.altered = 0""", (brand.strip(), category))
    diffs = []
    for res, pred, circ in rows:
        if res == (pred or "vua"):
            diffs.append(0.0)                  # app đoán đúng
        elif circ != "na":                     # 'na': không có số đo vòng → không suy ra được gì
            diffs.append(FEEDBACK_SCORE[res] - FEEDBACK_SCORE[circ or pred or "vua"])
    n = len(diffs)
    if n == 0:
        return 0.0, 0
    mean = sum(diffs) / n
    off = mean * n / (n + 1)
    return round(max(-4.0, min(4.0, off)), 1), n


# ---------- sao lưu / khôi phục (JSON, dùng chung cho SQLite và Postgres) ----------
def dump(c):
    tables = {}
    for tb in TABLES:
        rows, cols = c.query(f"SELECT * FROM {tb}")
        tables[tb] = [dict(zip(cols, r)) for r in rows]
    return {"app": "BodyFit", "version": 1,
            "exported_at": datetime.now(VN_TZ).isoformat(timespec="seconds"), "tables": tables}


def backup_bytes(c):
    return json.dumps(dump(c), ensure_ascii=False, indent=1).encode("utf-8")


def _read_sqlite_file(data):
    """Đọc file .db SQLite (bản sao lưu cũ hoặc data/body.db) thành {bảng: [dòng]}."""
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    path = tmp.name
    try:
        tmp.write(data)
        tmp.close()                      # đóng trước khi mở lại (bắt buộc trên Windows)
        src = sqlite3.connect(path)
        try:
            names = {r[0] for r in src.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            out = {}
            for tb in TABLES:
                if tb in names:
                    cur = src.execute(f"SELECT * FROM {tb}")
                    cols = [d[0] for d in cur.description]
                    out[tb] = [dict(zip(cols, r)) for r in cur.fetchall()]
            return out
        finally:
            src.close()
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


def restore(c, data: bytes):
    """Ghi đè toàn bộ dữ liệu bằng file sao lưu .json (bản mới) hoặc .db (SQLite cũ)."""
    if data[:16] == b"SQLite format 3\x00":
        tables = _read_sqlite_file(data)
        if not tables:
            raise ValueError("File .db này không có dữ liệu của BodyFit. Nếu là data/body.db, dữ liệu có thể còn "
                             "nằm trong file body.db-wal: mở app trên máy rồi dùng nút 'Tải file sao lưu' (.json).")
    else:
        try:
            obj = json.loads(data.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ValueError("File không phải bản sao lưu của BodyFit (.json hoặc .db).")
        if not isinstance(obj, dict) or obj.get("app") != "BodyFit":
            raise ValueError("File JSON không phải bản sao lưu của BodyFit.")
        tables = obj.get("tables") or {}
    if not {"sessions", "body_values", "items", "chart_values"} <= set(tables):
        raise ValueError("File không phải bản sao lưu của BodyFit.")
    known = {tb: c.columns(tb) for tb in TABLES}
    with c.tx() as t:
        for tb in reversed(TABLES):
            t.execute(f"DELETE FROM {tb}")
        for tb in TABLES:
            groups = {}
            for row in tables.get(tb, []):
                keys = tuple(k for k in row if k in known[tb])
                groups.setdefault(keys, []).append(tuple(row[k] for k in keys))
            for keys, vals in groups.items():
                if keys:
                    t.executemany(f"INSERT INTO {tb}({', '.join(keys)}) VALUES "
                                  f"({', '.join('?' * len(keys))})", vals)
        if c.kind == "pg":   # id tự tăng tiếp tục sau id lớn nhất vừa khôi phục
            for tb in ID_TABLES:
                t.execute(f"SELECT setval(pg_get_serial_sequence('{tb}', 'id'), "
                          f"COALESCE((SELECT MAX(id) FROM {tb}), 0) + 1, false)")
    init(c)


# ---------- dữ liệu mẫu ----------
def seed_demo(c):
    """Thêm dữ liệu mẫu. Trả về False nếu đã có dữ liệu mẫu (không thêm trùng)."""
    if c.rows("SELECT 1 FROM items WHERE brand = 'Demo' LIMIT 1") or \
            c.rows("SELECT 1 FROM sessions WHERE note = 'Dữ liệu mẫu' LIMIT 1"):
        return False
    save_session(c, today().isoformat(), 65, {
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
            "XL": {"height": (176, 182), "weight": (70, 78)}}, style="regular",
        color1="#1F2A44")
    save_item(c, "quan_jean", "Demo", "Quần jean slim", "", True, "garment", {
        "29": {"waist": 76, "hip": 94, "thigh": 56, "inseam": 76},
        "30": {"waist": 79, "hip": 97, "thigh": 58, "inseam": 77},
        "31": {"waist": 81, "hip": 99, "thigh": 59.5, "inseam": 77},
        "32": {"waist": 84, "hip": 102, "thigh": 61, "inseam": 78}}, style="slim",
        color1="#3B5B8C", color2="#B5835A")
    save_item(c, "quan", "Demo", "Quần kaki (bảng theo cân nặng)", "", False, "garment", {},
              hw={"29": {"height": (160, 168), "weight": (55, 60)},
                  "30": {"height": (165, 172), "weight": (60, 66)},
                  "31": {"height": (168, 175), "weight": (66, 72)},
                  "32": {"height": (170, 178), "weight": (72, 78)}}, style="straight", color1="#C3B091")
    save_item(c, "giay", "Demo", "Giày chạy bộ", "", False, "body", {
        "40": {"foot_len": 25.0}, "41": {"foot_len": 25.5},
        "42": {"foot_len": 26.0}, "43": {"foot_len": 26.5}}, color1="#F5F5F2", color2="#C62828")
    save_item(c, "ao_khoac", "Demo", "Áo khoác bomber", "", False, "garment", {
        "M": {"chest": 108, "shoulder": 45, "sleeve": 61},
        "L": {"chest": 112, "shoulder": 47, "sleeve": 62}}, style="regular",
        color1="#4B5320", color2="#1C1C1E")
    save_item(c, "polo", "Demo", "Áo polo trắng", "", False, "garment", {
        "M": {"chest": 100, "shoulder": 44}, "L": {"chest": 104, "shoulder": 46}}, style="slim",
        color1="#F5F5F2", color2="#1F2A44")
    save_item(c, "dep", "Demo", "Sandal da", "", False, "body", {
        "41": {"foot_len": 25.5}, "42": {"foot_len": 26.0}}, color1="#6B4423")
    return True


# ---------- màu sắc / bộ phối ----------
def set_item_colors(c, iid, color1, color2=None):
    with c.tx() as t:
        t.execute("UPDATE items SET color1 = ?, color2 = ? WHERE id = ?",
                  (color1 or None, color2 or None, iid))


def save_outfit(c, name, occasion, note, score, layers):
    """layers = {'inner': {'id'?, 'cat', 'c1', 'c2', 'label'}, ...}"""
    with c.tx() as t:
        oid = t.insert("INSERT INTO outfits(name, occasion, note, score) VALUES (?,?,?,?)",
                       (name, occasion or None, note or None, score))
        t.executemany(
            """INSERT INTO outfit_layers(outfit_id, layer, item_id, category, color1, color2, label)
               VALUES (?,?,?,?,?,?,?)""",
            [(oid, l, d.get("id"), d.get("cat"), d["c1"], d.get("c2"), d.get("label"))
             for l, d in layers.items() if d and d.get("c1")])
    return oid


def list_outfits(c):
    return c.df("SELECT id, name, occasion, note, score, created_at FROM outfits ORDER BY id DESC")


def get_outfit_layers(c, oid):
    out = {}
    for l, iid, cat, c1, c2, label in c.rows("""
            SELECT layer, item_id, category, color1, color2, label FROM outfit_layers
            WHERE outfit_id = ?""", (oid,)):
        d = {"cat": cat, "c1": c1, "c2": c2, "label": label}
        if iid is not None:
            d["id"] = iid
        out[l] = d
    return out


def delete_outfit(c, oid):
    with c.tx() as t:
        t.execute("DELETE FROM outfits WHERE id = ?", (oid,))


def get_setting(c, key, default=None):
    rows = c.rows("SELECT value FROM settings WHERE key = ?", (key,))
    return rows[0][0] if rows and rows[0][0] is not None else default


def set_setting(c, key, value):
    with c.tx() as t:
        t.execute("""INSERT INTO settings(key, value) VALUES (?, ?)
                     ON CONFLICT(key) DO UPDATE SET value = excluded.value""", (key, value))
