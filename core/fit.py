"""Logic chấm độ vừa. Hàm thuần, không phụ thuộc Streamlit → test được bằng pytest."""
import math

from .config import (BODY_TOL, CATEGORIES, EST_WEIGHT, HW_LABEL, HW_MAX, HW_MIN, HW_RULE, LENGTH_ZONES,
                     PANTS_CATS, PREF_SHIFT, SHOE_CATS, SHOE_OFFSET_SCALE, SHOE_PENALTY, STRETCH_RELAX,
                     STRETCH_SKIP, STYLES, TOP_CATS, UPPER_ZONES, ZONE_KIND, ZONE_LABEL,
                     default_style, pref_applies, ALTER, ALTER_COST, alter_rule)

REF_TOL = {"circ": 2.0, "len": 1.5}     # mẫu chuẩn: chấp nhận lệch ± so với món đang mặc vừa
REF_WARN = {"circ": 4.0, "len": 3.0}    # lệch quá mức này so với mức chung → nhắc kiểm tra số đo


def style_ease(category, zone, style):
    """Khoảng độ dư (lo, hi) của kiểu dáng cho vùng, đã cộng độ dày lớp (số đo vòng) hoặc phần dài hơn
    áo thun của loại đồ (dài thân); None nếu không có."""
    cat = CATEGORIES[category]
    st = STYLES.get(cat["group"], {}).get(style or "")
    if not st or zone not in st["ease"]:
        return None
    lo, hi = st["ease"][zone]
    add = cat.get("layer", 0) if ZONE_KIND[zone] == "circ" else 0
    if zone == "torso" and zone in cat["ease"]:
        add = cat["ease"][zone][0] - CATEGORIES["ao"]["ease"][zone][0]
    return lo + add, hi + add


def personal_bounds(refs, body, category, style=None, exclude_id=None):
    """Khoảng độ dư riêng của bạn, suy từ các món mẫu chuẩn CÙNG loại đồ và CÙNG kiểu dáng.

    Độ dư của mẫu = số đo mẫu − số đo cơ thể; khoảng vừa = [nhỏ nhất − dung sai, lớn nhất + dung sai].
    Vì món mới cũng trừ cùng số đo cơ thể, thực chất app đang so trực tiếp món mới với món mẫu.
    """
    st = style or default_style(category)
    use = [r for r in refs if r["category"] == category and r.get("chart_type", "garment") == "garment"
           and (r.get("style") or default_style(category)) == st and r["id"] != exclude_id]
    out, stretch = {}, {}
    for z in CATEGORIES[category]["ease"]:
        have = [r for r in use if z in r["values"] and body.get(z)]
        if not have:
            continue
        eases = [r["values"][z] - body[z] for r in have]
        tol = REF_TOL[ZONE_KIND[z]]
        out[z] = (round(min(eases) - tol, 1), round(max(eases) + tol, 1))
        stretch[z] = any(r.get("stretch") for r in have)
    return {"bounds": out, "refs": use, "stretch": stretch}


def ref_warnings(personal, category, style=None):
    """Vùng có khoảng mẫu chuẩn lệch xa mức chung → [(vùng, chênh cm)] (thường do số đo cơ thể sai)."""
    out = []
    for z, (lo, hi) in (personal or {}).get("bounds", {}).items():
        glo, ghi, _ = bounds(category, z, "vua", False, "garment", style)
        diff = (lo + hi) / 2 - (glo + ghi) / 2
        if abs(diff) > REF_WARN[ZONE_KIND[z]]:
            out.append((z, round(diff, 1)))
    return out


def bounds(category, zone, pref="vua", stretch=False, chart_type="garment", style=None, personal=None):
    """Khoảng độ dư chấp nhận (lo, hi) và trọng số của một vùng."""
    lo, hi, w = CATEGORIES[category]["ease"][zone]
    kind = ZONE_KIND[zone]
    shift = PREF_SHIFT.get(pref, 0) if pref_applies(category, zone) else 0
    if chart_type == "body":
        lo, hi = BODY_TOL["foot"] if category in SHOE_CATS else BODY_TOL[kind]
        shift *= 0.5
    elif personal and zone in personal["bounds"]:
        lo, hi = personal["bounds"][zone]
    elif style_ease(category, zone, style):
        lo, hi = style_ease(category, zone, style)
    lo, hi = lo + shift, hi + shift
    ref_stretch = bool(personal and chart_type != "body" and personal["stretch"].get(zone))
    if stretch and kind == "circ" and zone not in STRETCH_SKIP and not ref_stretch:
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


def close_ranges(hw):
    """Khoảng để ngỏ ("đến 70 kg") lấy đầu còn thiếu từ size kề bên: M đến 63, L đến 70 → L là 63–70.
    Size nhỏ nhất / lớn nhất không có size kề thì vẫn để ngỏ."""
    out = {s: dict(r) for s, r in hw.items()}
    for m in HW_RULE:
        have = [r[m] for r in hw.values() if m in r]
        for s, r in hw.items():
            if m not in r:
                continue
            lo, hi = r[m]
            if lo <= HW_MIN:
                lo = max((h for _, h in have if h < hi), default=lo)
            elif hi >= HW_MAX:
                hi = min((l for l, _ in have if l > lo), default=hi)
            out[s][m] = (lo, hi)
    return out


def size_order(chart, hw=None):
    return list(dict.fromkeys([*chart, *(hw or {})]))


def evaluate(body, chart, category, pref="vua", stretch=False, chart_type="garment",
             offset=0.0, hw=None, weight=None, estimated=(), shape=None, style=None, personal=None,
             alter=False):
    """
    body  = {'chest': 92, ...}                 (có thể gồm số đo ước lượng)
    chart = {'M': {'chest': 100, ...}, ...}    số đo theo vùng (cm)
    hw    = {'M': {'height': (165, 172), 'weight': (58, 65)}, ...}
    offset: hiệu chỉnh theo hãng (cm cộng vào số đo món đồ), lấy từ phản hồi.
    estimated: các vùng là số ước lượng → nửa trọng số.
    shape: dáng người (body_shape) → tăng trọng số vùng quan trọng.
    alter: chấp nhận sửa đồ (lên gấu, bóp eo…) → vùng dài / rộng hơn mức vừa trong giới hạn sửa được
           không bị phạt nặng, ghi số cm cần sửa (chỉ với bảng số đo sản phẩm).
    Trả về danh sách size đã xếp hạng; phần tử đầu có n > 0 là size nên chọn.
    """
    hw = close_ranges(hw or {})
    unit = SHOE_PENALTY if category in SHOE_CATS else 1
    mult = (shape or {}).get("mult", {})
    me = {"height": body.get("height"), "weight": weight}
    results = []
    for size in size_order(chart, hw):
        zones = chart.get(size, {})
        detail, hwd, score, dev = {}, {}, 0.0, 0.0
        for z in CATEGORIES[category]["ease"]:
            if z not in zones or not body.get(z):
                continue
            lo, hi, w = bounds(category, z, pref, stretch, chart_type, style, personal)
            w *= mult.get(z, 1.0) * (EST_WEIGHT if z in estimated else 1.0)
            garment = zones[z] + zone_offset(category, z, offset)
            ease = garment - body[z]
            p = zone_penalty(ease, lo, hi) * unit
            fix = None
            rule = alter_rule(category, style or default_style(category), z) if alter else None
            if rule and chart_type == "garment" and ease > hi:
                need = ease - hi                        # phần dư ra khỏi khoảng vừa, buộc phải sửa
                # Trong giới hạn chỉ phạt nhẹ, phần vượt giới hạn phạt như thường. Điểm tăng liền mạch,
                # nên người to lên không bị gợi ý size nhỏ đi, và bật sửa đồ không làm điểm xấu đi.
                p = ALTER_COST * min(need, rule[1]) + max(0.0, need - rule[1])
                if round(need, 1) <= rule[1]:
                    # nên sửa về giữa khoảng vừa, nhưng không quá giới hạn
                    fix = round(min(ease - (lo + hi) / 2, rule[1]), 1)
            score += p * w
            # độ lệch khỏi giữa khoảng vừa: dùng để chọn giữa các size cùng "vừa"
            dev += w * abs(ease - (lo + hi) / 2) / ((hi - lo) or 1)
            status = "sua" if fix else ("vua" if p == 0 else ("chat" if ease < lo else "rong"))
            detail[z] = {"body": body[z], "garment": round(garment, 1),
                         "ease": round(ease, 1), "lo": lo, "hi": hi, "est": z in estimated,
                         "ref": bool(personal and chart_type != "body" and z in personal["bounds"]),
                         "status": status, "penalty": round(p * w, 2), "fix": fix,
                         "fix_note": rule[2] if (fix and rule) else None,
                         "fix_max": rule[1] if rule else None}
        for m, (lo, hi) in hw.get(size, {}).items():
            v = me.get(m)
            if not v:
                continue
            unit_pen, w = HW_RULE[m]
            p, status = hw_penalty(v, lo, hi, unit_pen)
            score += p * w
            if lo > HW_MIN and hi < HW_MAX:      # khoảng để ngỏ không có điểm giữa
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
    if all(s in ("vua", "sua") for s in sts):
        return "sua"
    return "chat" if "chat" in sts else "rong"


def circ_verdict(r, category):
    """Đánh giá chỉ trên các vùng mà hiệu chỉnh theo hãng tác động (số đo vòng; giày dép: dài chân).

    Dùng để học từ phản hồi: app báo 'chật' chỉ vì ống ngắn thì không nói gì về số đo vòng của hãng.
    Bảng không có vùng nào như vậy → dựa vào chiều cao / cân nặng nếu có, không thì 'na'.
    """
    if not r:
        return "na"
    det = {z: d for z, d in r["detail"].items() if zone_offset(category, z, 1.0)}
    hw = {} if det else r["hw"]
    return size_verdict({"n": len(det) + len(hw), "detail": det, "hw": hw})


def alterations(r):
    """Các việc cần sửa của một size → [(việc, cm)]. Lên gấu chỉ ghi một lần (lấy số lớn hơn)."""
    out = {}
    det = (r or {}).get("detail", {})
    for z, d in det.items():
        if d.get("fix"):
            act = ALTER[z]
            out[act] = max(out.get(act, 0), d["fix"])
    if (det.get("inseam") or {}).get("fix"):        # lên gấu: ưu tiên số của dài chân trong
        out[ALTER["inseam"]] = det["inseam"]["fix"]
    return list(out.items())


def overall_label(score):
    if score == 0:
        return "Rất vừa", "success"
    if score <= 3:
        return "Khá vừa", "success"
    if score <= 10:
        return "Tạm được, nên thử trước khi mua", "warning"
    return "Không có size nào thật sự vừa", "error"


# ---------- Cảnh báo lệch size giữa các vùng ----------
def best_by_zone(results, best_size=None):
    """Size hợp nhất với từng vùng (kể cả chiều cao, cân nặng). Vùng mà best_size đã vừa thì tính cho best_size:
    size khác nằm gần giữa khoảng hơn không phải lý do để đổi size."""
    best = {}
    for r in results:
        pairs = [(z, d, d["ease"]) for z, d in r["detail"].items()]
        pairs += [(m, d, d["body"]) for m, d in r["hw"].items()]
        for z, d, val in pairs:
            pen = 0 if d["status"] in ("vua", "sua") else d["penalty"]
            key = (pen, r["size"] != best_size, abs(val - (d["lo"] + d["hi"]) / 2))
            if z not in best or key < best[z][0]:
                best[z] = (key, r["size"])
    return {z: s for z, (_, s) in best.items()}


def label_of(zone):
    return ZONE_LABEL.get(zone) or HW_LABEL.get(zone, zone)


def size_conflicts(results, order, category, best_size=None):
    """None nếu size nên chọn đã vừa, hoặc mọi vùng cùng hợp một size.
    Ngược lại trả về nhóm vùng theo size + lời khuyên. Lời khuyên chỉ nói "chọn" với đúng size nên chọn;
    size khác chỉ là "thử thêm", để không trái với kết quả chính."""
    if not results:
        return None
    best = next((r for r in results if r["size"] == best_size), results[0])
    best_size = best["size"]
    if size_verdict(best) in ("vua", "sua"):
        return None
    by_zone = best_by_zone(results, best_size)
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

    go = lambda s: f"chọn {s}" if s == best_size else f"thử thêm {s}"
    advice = []
    up, waist = pick(UPPER_ZONES), by_zone.get("waist")
    if category in TOP_CATS and up and waist and up != waist:
        if idx[waist] > idx[up]:
            advice.append(f"Vai/ngực hợp {up} nhưng eo cần {waist}: {go(waist)} dáng regular để không bó bụng, "
                          f"hoặc {go(up)} nếu vải co giãn.")
        else:
            advice.append(f"Vai/ngực cần {up}, eo chỉ cần {waist}: {go(up)} để vừa vai, "
                          f"ưu tiên dáng slim fit để eo không bị thùng.")
    low = pick({"hip", "thigh"})
    if category in PANTS_CATS and waist and low and waist != low:
        if idx[low] > idx[waist]:
            advice.append(f"Eo hợp {waist} nhưng mông/đùi cần {low}: {go(low)} và dùng thắt lưng, "
                          f"hoặc {go(waist)} ở dáng rộng hơn (regular/relaxed).")
        else:
            advice.append(f"Eo cần {waist}, mông/đùi chỉ cần {low}: {go(waist)}; "
                          f"dáng slim/tapered sẽ gọn ống hơn.")
    off = [z for z in best["detail"] if z in LENGTH_ZONES and by_zone[z] != best_size]
    names = lambda zs: ", ".join(label_of(z) for z in zs)
    short = [z for z in off if best["detail"][z]["status"] == "chat"]
    long = [z for z in off if best["detail"][z]["status"] == "rong"]
    if short:
        advice.append(f"{names(short)} của size {best_size} hơi ngắn, mà ngắn thì không sửa dài ra được: "
                      f"thử thêm {pick(short)} nếu độ dài quan trọng với bạn.")
    if long:
        cut = all(alter_rule(category, None, z) for z in long)
        advice.append(f"{names(long)} của size {best_size} hơi dài: vẫn nên chọn theo số đo vòng, "
                      + ("phần dài có thể cắt bớt." if cut else "nhưng loại đồ này khó cắt ngắn nên hãy mặc thử."))
    h, w = by_zone.get("height"), by_zone.get("weight")
    if h and w and h != w:
        advice.append(f"Chiều cao hợp {h} nhưng cân nặng hợp {w}: {go(w)}, "
                      f"vì cân nặng quyết định số đo vòng, còn độ dài dễ sửa hơn.")
    if not advice:
        advice.append(f"Size {best_size} cân bằng tốt nhất giữa các vùng. Nên mặc thử nếu có thể.")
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


MM_LIMIT = {"foot_len": 60, "foot_width": 25}   # bàn chân: số lớn hơn mức này gần như chắc là nhập theo mm


def mm_cells(df, zones):
    """Các ô bàn chân có vẻ nhập theo mm (vd 250 thay cho 25,0) → [(size, vùng, giá trị)]."""
    out = []
    for row in df.to_dict("records"):
        size = _size(row)
        for z in zones:
            v = _num(row.get(z))
            if size and v is not None and z in MM_LIMIT and v > MM_LIMIT[z]:
                out.append((size, z, v))
    return out


def df_to_chart(df, zones, unit="cm", flat=False, insole=False):
    """Bảng số đo → dict chart (đã đổi sang cm, vòng đầy đủ). Số đo bàn chân ghi theo mm tự đổi sang cm."""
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
            if z in MM_LIMIT and v > MM_LIMIT[z]:
                v /= 10                      # 250 mm → 25 cm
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
    """Bảng chiều cao/cân nặng → {'M': {'height': (lo, hi), 'weight': (lo, hi)}}.
    Chỉ ghi một đầu ("đến 70 kg") → đầu kia để ngỏ (HW_MIN / HW_MAX), không coi là đúng 70 kg."""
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
            if m == "height":                   # nhập theo mét (1.65) → cm, xét riêng từng ô
                lo, hi = (v * 100 if v is not None and v < 3 else v for v in (lo, hi))
            lo = HW_MIN if lo is None else lo
            hi = HW_MAX if hi is None else hi
            if lo > hi:
                lo, hi = hi, lo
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
                lo, hi = r[m]
                row[a], row[b] = (lo if lo > HW_MIN else None), (hi if hi < HW_MAX else None)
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
