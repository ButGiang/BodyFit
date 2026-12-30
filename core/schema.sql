CREATE TABLE IF NOT EXISTS zones (
  key   TEXT PRIMARY KEY,
  label TEXT NOT NULL,
  grp   TEXT,
  kind  TEXT CHECK (kind IN ('circ', 'len')),
  guide TEXT,
  sort  INTEGER
);

CREATE TABLE IF NOT EXISTS sessions (
  id          INTEGER PRIMARY KEY,
  measured_at TEXT NOT NULL,
  weight      REAL,
  note        TEXT
);

CREATE TABLE IF NOT EXISTS body_values (
  session_id INTEGER NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
  zone       TEXT    NOT NULL REFERENCES zones(key),
  value_cm   REAL    NOT NULL,
  PRIMARY KEY (session_id, zone)
);

CREATE TABLE IF NOT EXISTS items (
  id         INTEGER PRIMARY KEY,
  category   TEXT NOT NULL,
  brand      TEXT,
  name       TEXT,
  url        TEXT,
  stretch    INTEGER NOT NULL DEFAULT 0,
  chart_type TEXT NOT NULL DEFAULT 'garment' CHECK (chart_type IN ('garment', 'body')),
  style      TEXT,
  color1     TEXT,
  color2     TEXT,
  ref_size   TEXT,
  ref_altered TEXT,            -- số đo của size mẫu sau khi sửa đồ, JSON {vùng: cm}, chỉ ghi vùng đã đổi
  ref_body   TEXT,             -- số đo cơ thể lúc xác nhận món mẫu mặc vừa, JSON {vùng: cm, "weight": kg}
  image_url  TEXT,             -- link ảnh sản phẩm (không tốn dung lượng)            -- size đang dùng làm mẫu chuẩn (NULL = không)
  note       TEXT,
  created_at TEXT NOT NULL DEFAULT (date('now', 'localtime'))
);

-- Ảnh sản phẩm tải lên (đã nén ~20–60 KB, base64). Ảnh theo link chỉ lưu ở items.image_url
CREATE TABLE IF NOT EXISTS item_images (
  item_id INTEGER PRIMARY KEY REFERENCES items(id) ON DELETE CASCADE,
  mime    TEXT NOT NULL,
  data    TEXT NOT NULL,
  width   INTEGER,
  height  INTEGER,
  size    INTEGER
);

CREATE TABLE IF NOT EXISTS chart_values (
  item_id  INTEGER NOT NULL REFERENCES items(id) ON DELETE CASCADE,
  size     TEXT    NOT NULL,
  pos      INTEGER NOT NULL DEFAULT 0,
  zone     TEXT    NOT NULL REFERENCES zones(key),
  value_cm REAL    NOT NULL,
  PRIMARY KEY (item_id, size, zone)
);

-- Bảng size theo chiều cao (cm) / cân nặng (kg)
CREATE TABLE IF NOT EXISTS chart_ranges (
  item_id INTEGER NOT NULL REFERENCES items(id) ON DELETE CASCADE,
  size    TEXT    NOT NULL,
  pos     INTEGER NOT NULL DEFAULT 0,
  metric  TEXT    NOT NULL CHECK (metric IN ('height', 'weight')),
  lo      REAL    NOT NULL,
  hi      REAL    NOT NULL,
  PRIMARY KEY (item_id, size, metric)
);

CREATE TABLE IF NOT EXISTS feedback (
  id         INTEGER PRIMARY KEY,
  item_id    INTEGER NOT NULL REFERENCES items(id) ON DELETE CASCADE,
  size       TEXT NOT NULL,
  result     TEXT NOT NULL CHECK (result IN ('chat', 'vua', 'rong')),
  predicted  TEXT,             -- app dự đoán size này chật/vừa/rộng lúc ghi phản hồi
  predicted_circ TEXT,         -- như trên nhưng chỉ xét số đo vòng (dùng để hiệu chỉnh theo hãng)
  altered    INTEGER NOT NULL DEFAULT 0,   -- 1: đã bóp / nới số đo vòng → không dùng để hiệu chỉnh theo hãng
  note       TEXT,
  created_at TEXT NOT NULL DEFAULT (date('now', 'localtime'))
);

-- Bộ phối đồ
CREATE TABLE IF NOT EXISTS outfits (
  id         INTEGER PRIMARY KEY,
  name       TEXT NOT NULL,
  occasion   TEXT,
  note       TEXT,
  score      REAL,
  created_at TEXT NOT NULL DEFAULT (date('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS outfit_layers (
  outfit_id INTEGER NOT NULL REFERENCES outfits(id) ON DELETE CASCADE,
  layer     TEXT NOT NULL CHECK (layer IN ('inner', 'outer', 'bottom', 'shoe')),
  item_id   INTEGER REFERENCES items(id) ON DELETE SET NULL,
  category  TEXT,
  color1    TEXT NOT NULL,
  color2    TEXT,
  label     TEXT,
  PRIMARY KEY (outfit_id, layer)
);

-- Cài đặt (vd tông da do người dùng tự chọn)
CREATE TABLE IF NOT EXISTS settings (
  key   TEXT PRIMARY KEY,
  value TEXT
);

CREATE INDEX IF NOT EXISTS idx_sessions_date ON sessions(measured_at);
CREATE INDEX IF NOT EXISTS idx_items_brand_lc ON items(lower(brand));
CREATE INDEX IF NOT EXISTS idx_feedback_item ON feedback(item_id);
