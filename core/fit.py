"""Logic chấm độ vừa. Hàm thuần, không phụ thuộc Streamlit → test được bằng pytest."""
import math

from .config import (BODY_TOL, CATEGORIES, EST_WEIGHT, HW_LABEL, HW_RULE, LENGTH_ZONES,
                     PANTS_CATS, PREF_SHIFT, SHOE_CATS, SHOE_OFFSET_SCALE, STRETCH_RELAX,
                     STRETCH_SKIP, STYLES, TOP_CATS, UPPER_ZONES, ZONE_KIND, ZONE_LABEL)


def style_ease(category, zone, style):
    """Khoảng độ dư (lo, hi) của kiểu dáng cho vùng, đã cộng độ dày lớp; None nếu không có."""
    cat = CATEGORIES[category]
    st = STYLES.get(cat["group"], {}).get(style or "")
    if not st or zone not in st["ease"]:
        return None
    lo, hi = st["ease"][zone]
    layer = cat.get("layer", 0) if ZONE_KIND[zone] == "circ" else 0
    return lo + layer, hi + layer


def bounds(category, zone, pref="vua", stretch=False, chart_type="garment", style=None):
    """Khoảng độ dư chấp nhận (lo, hi) và trọng số của một vùng."""
    lo, hi, w = CATEGORIES[category]["ease"][zone]
    kind = ZONE_KIND[zone]
    shift = PREF_SHIFT.get(pref, 0) if kind == "circ" else 0
    if chart_type == "body":
        lo, hi = BODY_TOL["foot"] if category in SHOE_CATS else BODY_TOL[kind]
        shift *= 0.5
    elif style_ease(category, zone, style):
        lo, hi = style_ease(category, zone, style)
    lo, hi = lo + shift, hi + shift
    if stretch and kind == "circ" and zone not in STRETCH_SKIP:
        lo -= STRETCH_RELAX
    return lo, hi, w


def zone_offset(category, zone, offset):
    """Phần hiệu chỉnh theo hãng áp cho một vùng: chỉ số đo vòng; giày dép chỉ chiều dài chân, thu nhỏ."""
    if not offset:
        return 0.0
    if category in SHOE_CATS:
        return offset * SHOE_OFFSET_SCALE if zone == "foot_len" else 0.0
    return offset if ZONE_KIND[zone] == "circ" else 0.0


def zone_penalty(ease, lo, hi):
    if ease < lo:
        return (lo - ease) * 2      # chật phạt gấp đôi
    if ease > hi:
        return ease - hi
    return 0.0


def hw_penalty(value, lo, hi, unit_pen):
    """Chiều cao / cân nặng: người lớn hơn khoảng của size → size chật (phạt x2)."""
    if value > hi:
        return (value - hi) * unit_pen * 2, "chat"
    if value < lo:
        return (lo - value) * unit_pen, "rong"
    return 0.0, "vua"


def size_order(chart, hw=None):
    return list(dict.fromkeys([*chart, *(hw or {})]))


def evaluate(body, chart, category, pref="vua", stretch=False, chart_type="garment",
             offset=0.0, hw=None, weight=None, estimated=(), shape=None, style=None):
    """
    body  = {'chest': 92, ...}                 (có thể gồm số đo ước lượng)
    chart = {'M': {'chest': 100, ...}, ...}    số đo theo vùng (cm)
    hw    = {'M': {'height': (165, 172), 'weight': (58, 65)}, ...}
    offset: hiệu chỉnh theo hãng (cm cộng vào số đo món đồ), lấy từ phản hồi.
    estimated: các vùng là số ước lượng → nửa trọng số.
    shape: dáng người (body_shape) → tăng trọng số vùng quan trọng.
    Trả về danh sách size đã xếp hạng; phần tử đầu có n > 0 là size nên chọn.
    """
    hw = hw or {}
    mult = (shape or {}).get("mult", {})
    personal = {"height": body.get("height"), "weight": weight}
    results = []
    for size in size_order(chart, hw):
        zones = chart.get(size, {})
        detail, hwd, score, dev = {}, {}, 0.0, 0.0
        for z in CATEGORIES[category]["ease"]:
            if z not in zones or not body.get(z):
                continue
            lo, hi, w = bounds(category, z, pref, stretch, chart_type, style)
            w *= mult.get(z, 1.0) * (EST_WEIGHT if z in estimated else 1.0)
            garment = zones[z] + zone_offset(category, z, offset)
            ease = garment - body[z]
            p = zone_penalty(ease, lo, hi)
            score += p * w
            # độ lệch khỏi giữa khoảng vừa: dùng để chọn giữa các size cùng "vừa"
            dev += w * abs(ease - (lo + hi) / 2) / ((hi - lo) or 1)
            status = "vua" if p == 0 else ("chat" if ease < lo else "rong")
            detail[z] = {"body": body[z], "garment": round(garment, 1),
                         "ease": round(ease, 1), "lo": lo, "hi": hi, "est": z in estimated,
                         "status": status, "penalty": round(p * w, 2)}
        for m, (lo, hi) in hw.get(size, {}).items():
            v = personal.get(m)
            if not v:
                continue
            unit_pen, w = HW_RULE[m]
            p, status = hw_penalty(v, lo, hi, unit_pen)
            score += p * w
            dev += w * abs(v - (lo + hi) / 2) / ((hi - lo) or 1)
            hwd[m] = {"body": v, "lo": lo, "hi": hi, "status": status, "penalty": round(p * w, 2)}
        results.append({"size": size, "score": round(score, 2), "dev": round(dev, 3),
                        "n": len(detail) + len(hwd), "detail": detail, "hw": hwd})
    # Size thiếu số đo (ít tiêu chí hơn size đầy đủ nhất) xếp sau, để ô trống không bị coi là "vừa"
    max_n = max((r["n"] for r in results), default=0)
    for r in results:
        r["partial"] = 0 < r["n"] < max_n
    return sorted(results, key=lambda r: (r["n"] == 0, r["partial"], r["score"], r["dev"], -r["n"]))


def size_verdict(r):
    """Đánh giá tổng của một size: 'vua' | 'chat' | 'rong' | 'na' (không có dữ liệu)."""
    if not r or r["n"] == 0:
        return "na"
    sts = [d["status"] for d in r["detail"].values()] + [d["status"] for d in r["hw"].values()]
    if all(s == "vua" for s in sts):
        return "vua"
    return "chat" if "chat" in sts else "rong"


def overall_label(score):
    if score == 0:
        return "Rất vừa", "success"
    if score <= 3:
        return "Khá vừa", "success"
    if score <= 10:
        return "Tạm được, nên thử trước khi mua", "warning"
    return "Không có size nào thật sự vừa", "error"


# ---------- Cảnh báo lệch size giữa các vùng ----------
def best_by_zone(results):
    """Size hợp nhất với từng vùng (kể cả chiều cao, cân nặng)."""
    best = {}
    for r in results:
        pairs = [(z, d, d["ease"]) for z, d in r["detail"].items()]
        pairs += [(m, d, d["body"]) for m, d in r["hw"].items()]
        for z, d, val in pairs:
            key = (d["penalty"], abs(val - (d["lo"] + d["hi"]) / 2))
            if z not in best or key < best[z][0]:
                best[z] = (key, r["size"])
    return {z: s for z, (_, s) in best.items()}


def label_of(zone):
    return ZONE_LABEL.get(zone) or HW_LABEL.get(zone, zone)


def size_conflicts(results, order, category, best_size=None):
    """None nếu mọi vùng cùng hợp một size; ngược lại trả về nhóm vùng theo size + lời khuyên."""
    by_zone = best_by_zone(results)
    if len(set(by_zone.values())) <= 1:
        return None
    idx = {s: i for i, s in enumerate(order)}
    big = lambda sizes: max(sizes, key=lambda s: idx.get(s, 0))
    groups = {}
    for z, s in by_zone.items():
        groups.setdefault(s, []).append(z)
    groups = dict(sorted(groups.items(), key=lambda kv: idx.get(kv[0], 0)))

    def pick(zs):
        sizes = [by_zone[z] for z in zs if z in by_zone]
        return big(sizes) if sizes else None

    advice = []
    up, waist = pick(UPPER_ZONES), by_zone.get("waist")
    if category in TOP_CATS and up and waist and up != waist:
        if idx[waist] > idx[up]:
            advice.append(f"Vai/ngực hợp {up} nhưng eo cần {waist}: chọn {waist} dáng regular để không bó bụng, "
                          f"hoặc {up} nếu vải co giãn.")
        else:
            advice.append(f"Vai/ngực cần {up}, eo chỉ cần {waist}: chọn {up} để vừa vai, "
                          f"ưu tiên dáng slim fit để eo không bị thùng.")
    low = pick({"hip", "thigh"})
    if category in PANTS_CATS and waist and low and waist != low:
        if idx[low] > idx[waist]:
            advice.append(f"Eo hợp {waist} nhưng mông/đùi cần {low}: chọn {low} và dùng thắt lưng, "
                          f"hoặc chọn dáng regular/relaxed ở size {waist}.")
        else:
            advice.append(f"Eo cần {waist}, mông/đùi chỉ cần {low}: chọn {waist}; "
                          f"dáng slim/tapered sẽ gọn ống hơn.")
    length = pick(LENGTH_ZONES)
    circ = pick(set(by_zone) - LENGTH_ZONES - {"height", "weight"})
    if length and circ and length != circ:
        advice.append(f"Độ dài hợp {length} còn số đo vòng hợp {circ}: chọn theo số đo vòng, "
                      f"độ dài có thể sửa (lên gấu, sửa tay áo).")
    h, w = by_zone.get("height"), by_zone.get("weight")
    if h and w and h != w:
        advice.append(f"Chiều cao hợp {h} nhưng cân nặng hợp {w}: ưu tiên theo cân nặng và số đo vòng, "
                      f"vì độ dài dễ sửa hơn.")
    if not advice:
        advice.append(f"Size {best_size or ''} cân bằng tốt nhất giữa các vùng. Nên mặc thử nếu có thể.".replace("  ", " "))
    return {"by_zone": by_zone, "groups": groups, "advice": advice}


# ---------- Chuyển bảng từ data_editor ----------
def _num(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(v) or v <= 0 else v


def _size(row):
    s = str(row.get("size") or "").strip()
    return "" if s.lower() in ("", "nan", "none") else s


def df_to_chart(df, zones, unit="cm", flat=False, insole=False):
    """Bảng số đo → dict chart (đã đổi sang cm, vòng đầy đủ)."""
    factor = 2.54 if unit == "inch" else 1.0
    chart = {}
    for row in df.to_dict("records"):
        size = _size(row)
        if not size:
            continue
        vals = {}
        for z in zones:
            v = _num(row.get(z))
            if v is None:
                continue
            v *= factor
            if flat and ZONE_KIND[z] == "circ":
                v *= 2
            if insole and z == "foot_len":
                v -= 1.0
            vals[z] = round(v, 1)
        if vals:
            chart[size] = vals
    return chart


HW_COLS = (("height", "h_min", "h_max"), ("weight", "w_min", "w_max"))


def df_to_hw(df):
    """Bảng chiều cao/cân nặng → {'M': {'height': (lo, hi), 'weight': (lo, hi)}}."""
    out = {}
    for row in df.to_dict("records"):
        size = _size(row)
        if not size:
            continue
        r = {}
        for m, a, b in HW_COLS:
            lo, hi = _num(row.get(a)), _num(row.get(b))
            if lo is None and hi is None:
                continue
            lo = hi if lo is None else lo
            hi = lo if hi is None else hi
            if lo > hi:
                lo, hi = hi, lo
            if m == "height" and hi < 3:        # nhập theo mét (1.65) → cm
                lo, hi = lo * 100, hi * 100
            r[m] = (round(lo, 1), round(hi, 1))
        if r:
            out[size] = r
    return out


def hw_to_rows(hw):
    rows = []
    for s, r in hw.items():
        row = {"size": s}
        for m, a, b in HW_COLS:
            if m in r:
                row[a], row[b] = r[m]
        rows.append(row)
    return rows


def rows_to_wide(rows, zones):
    """[{size, zone, value}] → list dict dạng ngang, giữ thứ tự size."""
    order, wide = [], {}
    for r in rows:
        s = str(r["size"]).strip()
        if r["zone"] not in zones or not s:
            continue
        if s not in wide:
            order.append(s)
            wide[s] = {"size": s}
        wide[s][r["zone"]] = r["value"]
    return [wide[s] for s in order]
