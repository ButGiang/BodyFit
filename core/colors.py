"""Màu sắc: bảng màu, phân loại, lấy màu từ ảnh, chấm điểm phối màu, gợi ý, hình phẳng.
Hàm thuần (không phụ thuộc Streamlit) → test được bằng pytest."""
import io
import math
import random
from itertools import combinations

from .config import CATEGORIES

# ---------- Bảng màu thời trang nam ----------
# key: (tên, mã màu, trung tính?)
PALETTE = {
    "den": ("Đen", "#1C1C1E", True),
    "trang": ("Trắng", "#F5F5F2", True),
    "kem": ("Kem", "#EFE6D2", True),
    "xam_nhat": ("Xám nhạt", "#C8CACC", True),
    "xam": ("Xám", "#8A8D91", True),
    "xam_than": ("Xám than", "#3F4246", True),
    "navy": ("Navy", "#1F2A44", True),
    "xanh_jean": ("Xanh jean", "#3B5B8C", True),
    "jean_nhat": ("Jean nhạt", "#7FA1C3", True),
    "be": ("Be", "#D8C3A5", True),
    "kaki": ("Kaki", "#C3B091", True),
    "camel": ("Camel", "#B5835A", True),
    "nau": ("Nâu", "#6B4423", True),
    "nau_dam": ("Nâu đậm", "#3E2A1E", True),
    "xanh_reu": ("Xanh rêu", "#4B5320", True),
    "xanh_la": ("Xanh lá", "#2E6B3F", False),
    "xanh_duong": ("Xanh dương", "#2F5DA8", False),
    "xanh_baby": ("Xanh baby", "#A9C7E8", False),
    "xanh_ngoc": ("Xanh ngọc", "#1F7A7A", False),
    "do_do": ("Đỏ đô", "#7B1E2B", False),
    "do": ("Đỏ", "#C62828", False),
    "cam_dat": ("Cam đất", "#C0623B", False),
    "vang_mu_tat": ("Vàng mù tạt", "#D4A017", False),
    "hong": ("Hồng", "#E8A0B4", False),
    "tim": ("Tím", "#5B3F7A", False),
}

LAYERS = ["inner", "outer", "bottom", "shoe"]
LAYER_LABEL = {"inner": "Áo trong", "outer": "Áo khoác", "bottom": "Quần", "shoe": "Giày / dép"}
LAYER_CATS = {
    "inner": [k for k, v in CATEGORIES.items() if v["group"] == "top" and k not in ("ao_khoac", "blazer")],
    "outer": ["ao_khoac", "blazer", "hoodie"],
    "bottom": [k for k, v in CATEGORIES.items() if v["group"] == "bottom"],
    "shoe": [k for k, v in CATEGORIES.items() if v["group"] == "shoe"],
}
DEFAULT_CAT = {"inner": "ao", "outer": "ao_khoac", "bottom": "quan_jean", "shoe": "giay"}
DEFAULT_COLOR = {"inner": PALETTE["trang"][1], "outer": PALETTE["navy"][1],
                 "bottom": PALETTE["xanh_jean"][1], "shoe": PALETTE["trang"][1]}
AREA = {"inner": 0.35, "outer": 0.40, "bottom": 0.35, "shoe": 0.10}   # diện tích tương đối khi mặc
OCCASIONS = ["Đi làm", "Đi chơi", "Cà phê cuối tuần", "Hẹn hò", "Thể thao", "Du lịch", "Sự kiện / tiệc", "Ở nhà"]

# ---------- Tông da (người dùng tự chọn) ----------
SKIN = {
    "am": {"label": "Tông ấm", "desc": "Da ánh vàng hoặc nâu. Hợp màu đất và màu ấm.",
           "good": ["be", "kaki", "camel", "nau", "kem", "xanh_reu", "cam_dat", "vang_mu_tat", "do_do", "xanh_ngoc"],
           "avoid": ["xanh_baby", "hong", "xam_nhat", "tim"]},
    "lanh": {"label": "Tông lạnh", "desc": "Da ánh hồng hoặc đỏ. Hợp màu lạnh và màu đậm.",
             "good": ["navy", "xam", "xam_than", "trang", "den", "xanh_duong", "tim", "do_do", "xanh_ngoc", "hong"],
             "avoid": ["cam_dat", "vang_mu_tat", "camel", "kaki"]},
    "trung_tinh": {"label": "Tông trung tính", "desc": "Hợp hầu hết các màu, chỉ nên tránh màu quá chói.",
                   "good": ["navy", "xam", "be", "trang", "xanh_reu", "do_do", "xanh_ngoc", "xanh_jean"],
                   "avoid": []},
}
SKIN_QUIZ = [
    ("Gân ở cổ tay nhìn có màu gì?",
     [("Xanh dương / tím", "lanh"), ("Xanh lá", "am"), ("Khó phân biệt", "trung_tinh")]),
    ("Bạn hợp trang sức màu nào hơn?", [("Bạc", "lanh"), ("Vàng", "am"), ("Cả hai", "trung_tinh")]),
    ("Khi đi nắng, da bạn thường?",
     [("Dễ ửng đỏ, cháy nắng", "lanh"), ("Dễ rám nâu", "am"), ("Lúc đỏ lúc rám", "trung_tinh")]),
]


def skin_from_quiz(answers):
    votes = [a for a in answers if a in SKIN]
    if not votes:
        return None
    best = max(SKIN, key=votes.count)
    tie = [k for k in SKIN if votes.count(k) == votes.count(best)]
    return best if len(tie) == 1 else "trung_tinh"


# ---------- Chuyển đổi màu ----------
def hex_to_rgb(h):
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(rgb):
    return "#{:02X}{:02X}{:02X}".format(*(max(0, min(255, int(round(c)))) for c in rgb))


def _lin(c):
    c /= 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def to_lab(hexv):
    r, g, b = (_lin(v) for v in hex_to_rgb(hexv))
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883
    f = lambda t: t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    fx, fy, fz = f(x), f(y), f(z)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def to_hsv(hexv):
    r, g, b = (v / 255 for v in hex_to_rgb(hexv))
    mx, mn = max(r, g, b), min(r, g, b)
    d = mx - mn
    if d == 0:
        h = 0.0
    elif mx == r:
        h = 60 * (((g - b) / d) % 6)
    elif mx == g:
        h = 60 * ((b - r) / d + 2)
    else:
        h = 60 * ((r - g) / d + 4)
    return h, (0.0 if mx == 0 else d / mx), mx


def delta_e(h1, h2):
    return math.dist(to_lab(h1), to_lab(h2))


def hue_diff(a, b):
    d = abs(a - b) % 360
    return min(d, 360 - d)


def shade(hexv, f):
    """f < 1: tối đi; f > 1: sáng lên (1.4 = pha thêm 40% trắng)."""
    rgb = hex_to_rgb(hexv)
    if f <= 1:
        return rgb_to_hex(tuple(c * f for c in rgb))
    return rgb_to_hex(tuple(c + (255 - c) * (f - 1) for c in rgb))


def nearest(hexv):
    """(key bảng màu gần nhất, khoảng cách ΔE)."""
    return min(((k, delta_e(hexv, v[1])) for k, v in PALETTE.items()), key=lambda t: t[1])


_INFO = {}


def info(hexv):
    """Thông tin màu: tên, độ sáng L (0–100), độ bão hoà, trung tính hay màu nổi."""
    hexv = hexv.upper()
    if hexv in _INFO:
        return _INFO[hexv]
    L, a, b = to_lab(hexv)
    h, s, v = to_hsv(hexv)
    chroma = math.hypot(a, b)
    key, de = nearest(hexv)
    name, _, pal_neutral = PALETTE[key]
    if de < 12:
        neutral = pal_neutral
    else:
        neutral = (chroma < 12 or (200 <= h <= 235 and s < 0.7 and v < 0.6)
                   or (15 <= h <= 55 and s < 0.6 and v < 0.8 and chroma < 40))
    out = {"hex": hexv, "L": L, "chroma": chroma, "hue": h, "sat": s, "val": v, "neutral": neutral,
           "key": key, "name": name if de < 8 else f"Tông {name.lower()}"}
    _INFO[hexv] = out
    return out


# ---------- Lấy màu từ ảnh ----------
def dominant_colors(img_bytes, n=3):
    """Các màu chủ đạo trong ảnh sản phẩm (bỏ màu nền ở viền ảnh). [{'hex', 'share'}]"""
    from PIL import Image, ImageOps

    img = ImageOps.exif_transpose(Image.open(io.BytesIO(img_bytes))).convert("RGB")
    img.thumbnail((160, 160))
    w, h = img.size
    q = img.quantize(colors=8, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()
    px = q.load()
    border = ([px[x, 0] for x in range(w)] + [px[x, h - 1] for x in range(w)]
              + [px[0, y] for y in range(h)] + [px[w - 1, y] for y in range(h)])
    bg = max(set(border), key=border.count)
    drop_bg = border.count(bg) / len(border) > 0.5
    out = []
    for cnt, idx in sorted(q.getcolors(), reverse=True):
        if drop_bg and idx == bg:
            continue
        hexv = rgb_to_hex(pal[idx * 3:idx * 3 + 3])
        same = next((o for o in out if delta_e(o["hex"], hexv) < 10), None)
        if same:
            same["share"] += cnt
        else:
            out.append({"hex": hexv, "share": cnt})
    total = sum(o["share"] for o in out) or 1
    for o in out:
        o["share"] = round(o["share"] / total, 3)
    return sorted(out, key=lambda o: -o["share"])[:n]


# ---------- Chấm điểm phối màu ----------
def _pieces(layers):
    pcs = []
    has_outer = bool((layers.get("outer") or {}).get("c1"))
    for l in LAYERS:
        it = layers.get(l)
        if not it or not it.get("c1"):
            continue
        area = 0.12 if (l == "inner" and has_outer) else AREA[l]
        if it.get("c2"):
            pcs += [{"layer": l, "hex": it["c1"], "area": area * 0.8, "main": True},
                    {"layer": l, "hex": it["c2"], "area": area * 0.2, "main": False}]
        else:
            pcs.append({"layer": l, "hex": it["c1"], "area": area, "main": True})
    for p in pcs:
        p["info"] = info(p["hex"])
    return pcs


def _scheme(accents):
    hs = [g["info"]["hue"] for g in accents]
    if not hs:
        return "Trung tính"
    if len(hs) == 1:
        return "Trung tính + 1 màu nhấn"
    ds = [hue_diff(a, b) for a, b in combinations(hs, 2)]
    if max(ds) <= 35:
        return "Tương đồng"
    if len(hs) == 2 and ds[0] >= 150:
        return "Bổ túc"
    if len(hs) == 3 and all(100 <= d <= 140 for d in ds):
        return "Bộ ba"
    return "Tự do"


def score_label(s):
    if s >= 8.5:
        return "Rất hài hoà", "success"
    if s >= 7:
        return "Hài hoà", "success"
    if s >= 5:
        return "Tạm được", "warning"
    return "Chưa hợp", "error"


def score_outfit(layers, skin=None):
    """layers = {'inner': {'c1': '#..', 'c2': ..., 'cat': ...}, 'bottom': ..., ...}
    → {'score', 'scheme', 'groups', 'notes': [(good|warn|info, text)]} hoặc None nếu trống."""
    pcs = _pieces(layers)
    if not pcs:
        return None
    nm = lambda hexv: info(hexv)["name"].lower()
    notes, score = [], 10.0

    groups = []
    for p in pcs:
        g = next((g for g in groups if delta_e(g["hex"], p["hex"]) < 14), None)
        if g:
            g["area"] += p["area"]
            g["layers"].add(p["layer"])
        else:
            groups.append({"hex": p["hex"], "info": p["info"], "area": p["area"], "layers": {p["layer"]}})
    total = sum(g["area"] for g in groups)
    for g in groups:
        g["share"] = g["area"] / total
    groups.sort(key=lambda g: -g["share"])
    accents = [g for g in groups if not g["info"]["neutral"]]

    # 1. Số màu nổi
    if len(accents) > 3:
        score -= 3
        notes.append(("warn", f"Có {len(accents)} màu nổi, nhiều hơn 3 nên dễ rối mắt. Đổi bớt sang màu trung tính "
                              "(đen, trắng, xám, navy, be)."))
    elif len(accents) == 3:
        score -= 1
        notes.append(("info", "3 màu nổi là mức tối đa. Thử thay một món bằng màu trung tính cho gọn."))
    elif not accents:
        notes.append(("good", "Toàn màu trung tính: an toàn, dễ mặc. Có thể thêm một điểm nhấn nhỏ (giày, áo trong)."))

    # 2. Màu nổi chọi nhau
    triad = len(accents) == 3 and all(100 <= hue_diff(a["info"]["hue"], b["info"]["hue"]) <= 140
                                      for a, b in combinations(accents, 2))
    for a, b in combinations(accents, 2):
        d = hue_diff(a["info"]["hue"], b["info"]["hue"])
        pair = f"{nm(a['hex'])} và {nm(b['hex'])}"
        if d <= 35:
            notes.append(("good", f"{pair.capitalize()} cùng họ màu, phối tương đồng hài hoà."))
        elif d >= 150:
            if a["info"]["sat"] > 0.55 and b["info"]["sat"] > 0.55 and min(a["share"], b["share"]) > 0.25:
                score -= 1
                notes.append(("warn", f"{pair.capitalize()} là cặp bổ túc rực và cùng chiếm diện tích lớn. "
                                      "Để một màu chỉ làm điểm nhấn nhỏ."))
            else:
                notes.append(("good", f"{pair.capitalize()} là cặp màu bổ túc, tạo điểm nhấn rõ."))
        elif triad:
            continue
        elif 60 <= d < 100:
            score -= 1.5
            notes.append(("warn", f"{pair.capitalize()} lệch tông nhau, dễ chọi màu. Giữ một màu, đổi màu kia "
                                  "sang trung tính."))
        else:
            score -= 0.5
    if triad:
        notes.append(("info", "Phối bộ ba màu khá táo bạo; nên để một màu chủ đạo, hai màu còn lại thật nhỏ."))

    # 3. Tương phản áo – quần
    top = layers.get("outer") if (layers.get("outer") or {}).get("c1") else layers.get("inner")
    bottom = layers.get("bottom")
    if top and top.get("c1") and bottom and bottom.get("c1"):
        t, b = top["c1"], bottom["c1"]
        de, dl = delta_e(t, b), abs(info(t)["L"] - info(b)["L"])
        tl = "áo khoác" if top is layers.get("outer") else "áo"
        if de < 8:
            score -= 1.5
            notes.append(("warn", f"{tl.capitalize()} và quần gần như cùng màu nên dễ bị bệt. Tăng chênh lệch sáng – tối "
                                  "hoặc thêm món tương phản."))
        elif dl < 10 and de < 20:
            score -= 0.5
            notes.append(("info", f"{tl.capitalize()} {nm(t)} và quần {nm(b)} tương phản thấp. Bộ đồ hơi nhạt, có thể "
                                  "chọn quần sáng hơn hoặc tối hơn."))
        elif dl >= 25:
            notes.append(("good", f"{tl.capitalize()} {nm(t)} và quần {nm(b)} tương phản sáng – tối tốt."))

    # 4. Áo khoác và áo trong
    o, i = layers.get("outer"), layers.get("inner")
    if o and i and o.get("c1") and i.get("c1") and delta_e(o["c1"], i["c1"]) < 6:
        score -= 0.5
        notes.append(("info", "Áo khoác trùng màu áo trong nên mất cảm giác nhiều lớp. Chọn áo trong sáng hơn."))

    # 5. Giày
    sh = layers.get("shoe")
    if sh and sh.get("c1"):
        si = info(sh["c1"])
        others = [p for p in pcs if p["layer"] != "shoe"]
        echo = next((p for p in others if delta_e(sh["c1"], p["hex"]) < 25), None)
        if not si["neutral"] and others:
            if echo:
                notes.append(("good", f"Giày {nm(sh['c1'])} lặp lại màu của {LAYER_LABEL[echo['layer']].lower()}, "
                                      "bộ đồ liền mạch."))
            else:
                score -= 1
                notes.append(("warn", f"Giày {nm(sh['c1'])} quá nổi so với phần còn lại. Chọn giày trắng, đen, nâu, "
                                      "hoặc thêm một món cùng màu giày."))

    # 6. Hai mảng màu rực lớn
    loud = [g for g in accents if g["info"]["sat"] > 0.7 and g["info"]["val"] > 0.6 and g["share"] > 0.25]
    if len(loud) >= 2:
        score -= 1
        notes.append(("warn", "Có hai mảng màu rực lớn. Giảm một mảng xuống màu trầm hơn."))

    # 7. Tỉ lệ 60-30-10
    if len(groups) >= 3 and groups[0]["share"] < 0.35:
        score -= 0.5
        notes.append(("info", "Các màu chia đều diện tích, thiếu màu chủ đạo. Nên có một màu chiếm khoảng 60%."))

    # 8. Tông da (chỉ khi người dùng đã tự chọn)
    if skin in SKIN:
        near = [p for p in pcs if p["layer"] in ("inner", "outer") and p["main"]]
        hit = lambda lst: next((p for p in near if p["info"]["key"] in lst
                                and delta_e(p["hex"], PALETTE[p["info"]["key"]][1]) < 14), None)
        lab = SKIN[skin]["label"].lower()
        bad, good = hit(SKIN[skin]["avoid"]), hit(SKIN[skin]["good"])
        if bad:
            score -= 0.5
            notes.append(("info", f"Màu {nm(bad['hex'])} ở gần mặt không tôn {lab} lắm. Có thể đổi áo sang màu "
                                  "hợp hơn ở mục Tông da."))
        elif good:
            notes.append(("good", f"Màu {nm(good['hex'])} hợp {lab}."))

    return {"score": round(max(0.0, min(10.0, score)), 1), "scheme": _scheme(accents),
            "groups": groups, "notes": notes}


# ---------- Gợi ý ----------
def suggest_colors(layers, target, skin=None, k=6, cat=None):
    """Các màu trong bảng màu hợp nhất cho lớp `target`, khi các lớp khác giữ nguyên."""
    out = []
    for key, (name, hexv, _) in PALETTE.items():
        trial = dict(layers)
        trial[target] = {"c1": hexv, "cat": cat or DEFAULT_CAT[target]}
        out.append({"key": key, "name": name, "hex": hexv, "score": score_outfit(trial, skin)["score"]})
    return sorted(out, key=lambda r: -r["score"])[:k]


def rank_items(layers, target, items, skin=None):
    """Xếp hạng các món trong tủ đồ cho lớp `target`."""
    out = []
    for it in items:
        if any(it.get("id") is not None and it.get("id") == v.get("id") for v in layers.values() if v):
            continue
        trial = dict(layers)
        trial[target] = it
        out.append({"item": it, "score": score_outfit(trial, skin)["score"]})
    return sorted(out, key=lambda r: -r["score"])


def random_outfits(pool, skin=None, n=3, rng=None, samples=400):
    """Phối ngẫu nhiên từ tủ đồ: chọn ngẫu nhiên trong các bộ điểm cao. Lớp còn thiếu → màu gợi ý."""
    rng = rng or random.Random()
    if not (pool.get("inner") or pool.get("outer") or pool.get("bottom")):
        return []
    seen, cand = set(), []
    for _ in range(samples):
        o = {}
        for l in LAYERS:
            opts = list(pool.get(l) or [])
            if l == "outer" and opts:
                opts += [None] * len(opts)          # khoảng một nửa số bộ không khoác
            if not opts:
                continue
            pick = rng.choice(opts)
            if pick and not any(pick["id"] == v["id"] for v in o.values()):
                o[l] = pick
        key = tuple(sorted((l, v["id"]) for l, v in o.items()))
        if o and key not in seen:
            seen.add(key)
            cand.append(o)
    scored = sorted(((score_outfit(o, skin)["score"], i, o) for i, o in enumerate(cand)),
                    key=lambda t: (-t[0], t[1]))
    top = scored[:max(n * 3, n)]
    picks = sorted(rng.sample(top, min(n, len(top))), key=lambda t: (-t[0], t[1]))
    out = []
    for _, _, o in picks:
        o = {l: dict(v) for l, v in o.items()}
        for l in ("inner", "bottom", "shoe"):
            if l not in o:
                s = suggest_colors(o, l, skin, k=1)[0]
                o[l] = {"cat": DEFAULT_CAT[l], "c1": s["hex"], "suggested": True,
                        "label": f"Gợi ý: {LAYER_LABEL[l].lower()} {s['name'].lower()}"}
        out.append(o)
    return out


# ---------- Hình phẳng (flat-lay) ----------
TEE = ("M72,44 L88,36 Q100,48 112,36 L128,44 L152,62 L141,79 L128,71 L128,140 L72,140 L72,71 "
       "L59,79 L48,62 Z")
LONG = ("M72,44 L88,36 Q100,48 112,36 L128,44 L146,56 L156,128 L143,130 L131,80 L128,82 L128,140 "
        "L72,140 L72,82 L69,80 L57,130 L44,128 L54,56 Z")
TANK = "M80,38 Q100,64 120,38 L128,42 Q127,58 133,66 L130,140 L70,140 L67,66 Q73,58 72,42 Z"
JACKET = ("M70,42 L88,34 L100,44 L112,34 L130,42 L148,54 L159,132 L145,134 L133,82 L131,152 L69,152 "
          "L67,82 L55,134 L41,132 L52,54 Z")
HOOD = "M82,42 Q84,18 100,16 Q116,18 118,42 L112,36 Q100,28 88,36 Z"
STRIP = "M92,40 L100,52 L108,40 L108,150 L92,150 Z"
LAPELS = ["M92,40 L86,36 L84,74 L95,90 Z", "M108,40 L114,36 L116,74 L105,90 Z"]
COLLAR = ["M88,36 L100,50 L93,56 L83,41 Z", "M112,36 L100,50 L107,56 L117,41 Z"]
CUFFS_LONG = ["M44,128 L57,130 L56,136 L43,134 Z", "M156,128 L143,130 L144,136 L157,134 Z"]
CUFFS_JACKET = ["M41,132 L55,134 L54,140 L40,138 Z", "M159,132 L145,134 L146,140 L160,138 Z"]
HEM_JACKET = "M69,146 L131,146 L131,152 L69,152 Z"
PANTS = "M70,138 L130,138 L137,252 L106,252 L100,170 L94,252 L63,252 Z"
PANTS_SLIM = "M70,138 L130,138 L132,252 L108,252 L100,170 L92,252 L68,252 Z"
PANTS_WIDE = "M70,138 L130,138 L142,252 L104,252 L100,172 L96,252 L58,252 Z"
PANTS_SHORT = "M70,138 L130,138 L138,196 L104,196 L100,166 L96,196 L62,196 Z"
WAISTBAND = "M70,138 L130,138 L130.6,147 L69.4,147 Z"
CUFFS_PANTS = ["M68,246 L92,246 L92,252 L68,252 Z", "M108,246 L132,246 L132,252 L108,252 Z"]
SHOES = ["M60,274 Q60,262 73,262 L83,264 Q97,267 99,276 L99,281 L60,281 Z",
         "M140,274 Q140,262 127,262 L117,264 Q103,267 101,276 L101,281 L140,281 Z"]
SOLES = ["M59,279 L99,279 L99,285 L59,285 Z", "M101,279 L141,279 L141,285 L101,285 Z"]
SANDAL_SOLES = ["M60,276 Q60,270 70,270 L90,270 Q99,272 99,278 L99,284 L60,284 Z",
                "M140,276 Q140,270 130,270 L110,270 Q101,272 101,278 L101,284 L140,284 Z"]
STRAPS = ["M65,276 Q78,258 92,276", "M135,276 Q122,258 108,276"]


def _stroke(hexv):
    return shade(hexv, 0.7) if info(hexv)["L"] > 28 else shade(hexv, 1.45)


def _path(d, fill):
    return (f'<path d="{d}" fill="{fill}" stroke="{_stroke(fill)}" stroke-width="1.3" '
            f'stroke-linejoin="round"/>')


def _ghost(d):
    return f'<path d="{d}" fill="none" stroke="#C7CDDA" stroke-width="1.3" stroke-dasharray="4 3"/>'


def _get(layers, l):
    it = layers.get(l)
    return it if it and it.get("c1") else None


def flatlay_svg(layers, width=220):
    """Hình phẳng của bộ đồ (áo khoác, áo trong, quần, giày) tô đúng màu. Trả về chuỗi SVG."""
    inner, outer, bottom, shoe = (_get(layers, l) for l in LAYERS)
    g = []
    # quần
    if bottom:
        c1, c2 = bottom["c1"], bottom.get("c2")
        cat, style = bottom.get("cat"), bottom.get("style")
        if CATEGORIES.get(cat, {}).get("length") == "short":
            d = PANTS_SHORT
        elif style in ("wide", "baggy", "flare", "bootcut"):
            d = PANTS_WIDE
        elif style in ("skinny", "slim", "tapered", "jogger") or cat == "jogger":
            d = PANTS_SLIM
        else:
            d = PANTS
        g.append(_path(d, c1))
        g.append(_path(WAISTBAND, c2 or shade(c1, 0.85)))
        g.append(f'<path d="M100,147 L100,166" stroke="{_stroke(c1)}" stroke-width="1.2"/>')
        if d == PANTS_SLIM and (cat == "jogger" or style == "jogger"):
            g += [_path(x, c2 or shade(c1, 0.85)) for x in CUFFS_PANTS]
    else:
        g.append(_ghost(PANTS))
    # giày / dép
    if shoe:
        c1, c2 = shoe["c1"], shoe.get("c2")
        if shoe.get("cat") == "dep":
            g += [_path(x, c2 or shade(c1, 0.75)) for x in SANDAL_SOLES]
            g += [f'<path d="{x}" fill="none" stroke="{c1}" stroke-width="7" stroke-linecap="round"/>'
                  for x in STRAPS]
        else:
            sole = c2 or ("#EDEDED" if info(c1)["L"] < 45 else shade(c1, 0.82))
            g += [_path(x, c1) for x in SHOES] + [_path(x, sole) for x in SOLES]
    else:
        g += [_ghost(x) for x in SHOES]
    # áo
    if outer:
        c1, c2, cat = outer["c1"], outer.get("c2"), outer.get("cat")
        if cat == "hoodie":
            g.append(_path(HOOD, c1))
        g.append(_path(JACKET, c1))
        if inner:
            g.append(_path(STRIP, inner["c1"]))
            if inner.get("c2"):
                g.append(f'<path d="M92,40 L100,52 L108,40" fill="none" stroke="{inner["c2"]}" stroke-width="3"/>')
        else:
            g.append(f'<path d="M100,44 L100,152" stroke="{_stroke(c1)}" stroke-width="1.3"/>')
        g += [f'<path d="M{x},44 L{x},152" stroke="{_stroke(c1)}" stroke-width="1.1"/>' for x in (92, 108)]
        if cat == "blazer":
            g += [_path(x, shade(c1, 0.85)) for x in LAPELS]
        if c2:
            g += [_path(x, c2) for x in CUFFS_JACKET] + [_path(HEM_JACKET, c2)]
    elif inner:
        c1, c2, cat = inner["c1"], inner.get("c2"), inner.get("cat")
        spec = CATEGORIES.get(cat, {})
        sleeve = spec.get("sleeve", "short")
        if cat == "hoodie":
            g.append(_path(HOOD, c1))
        g.append(_path({"none": TANK, "long": LONG}.get(sleeve, TEE), c1))
        if spec.get("collar"):
            g += [_path(x, c2 or shade(c1, 0.9)) for x in COLLAR]
        elif c2 and sleeve != "none":
            g.append(f'<path d="M88,36 Q100,48 112,36" fill="none" stroke="{c2}" stroke-width="3.5" '
                     f'stroke-linecap="round"/>')
        if c2 and sleeve == "long":
            g += [_path(x, c2) for x in CUFFS_LONG]
    else:
        g.append(_ghost(TEE))
    h = int(width * 280 / 132)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="34 10 132 280" width="{width}" height="{h}" '
            f'role="img">{"".join(g)}</svg>')
