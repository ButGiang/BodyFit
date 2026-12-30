"""Logic chấm độ vừa. Hàm thuần, không phụ thuộc Streamlit → test được bằng pytest."""
import math

from . import form
from .body import estimate_missing
from .config import (BODY_CHEST_MAX, BODY_TOL, CATEGORIES, EST_WEIGHT, GOOD_SCORE, HW_LABEL, HW_MAX, HW_MIN,
                     HW_RULE, KEY_ZONE, LENGTH_ZONES, LOOSE_COST, LOOSE_STYLES, OK_SCORE, PREF_SHIFT, RESULT_LABEL,
                     SHOE_CATS, SHOE_OFFSET_SCALE, SHOE_PENALTY, STRETCH_RELAX, STRETCH_SKIP, STYLES, TOP_CATS, ZONE_KIND, ZONE_LABEL,
                     default_style, pref_applies, ALTER, ALTER_COST, alter_rule, waist_extra)

REF_TOL = {"circ": 2.0, "len": 1.5}     # mẫu chuẩn: chấp nhận lệch ± so với món đang mặc vừa
REF_WARN = {"circ": 5.0, "len": 3.0}    # lệch quá mức này so với mức chung → nhắc kiểm tra số đo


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


def ref_body(ref, body, estimated=()):
    """Số đo cơ thể lúc món mẫu được xác nhận là vừa (không phải số đo hiện tại: tăng cân thì món mẫu cũng chật).
    Chỉ áp cho số đo vòng: vai, tay, chân… của người lớn không tự đổi, số mới tức là đo lại cho đúng → dùng số mới.
    Vùng lúc đó chưa đo: đang ước lượng thì ước lượng lại theo số lúc đó, đã đo sau này thì dùng số đo sau này."""
    snap = {z: v for z, v in (ref.get("body") or {}).items() if z != "weight"}
    then = estimate_missing(snap, (ref.get("body") or {}).get("weight"))[0]
    return {z: (snap.get(z) or (then.get(z) if z in estimated else None) or v) if ZONE_KIND[z] == "circ" else v
            for z, v in body.items()}


def ref_drift(ref, body):
    """Số đo vòng đã đổi từ 1 cm trở lên so với lúc xác nhận món mẫu → [(vùng, lúc đó, bây giờ)]."""
    snap = ref.get("body") or {}
    return [(z, snap[z], body[z]) for z in CATEGORIES[ref["category"]]["ease"]
            if ZONE_KIND[z] == "circ" and z in ref["values"] and snap.get(z) and body.get(z)
            and round(abs(snap[z] - body[z]), 1) >= 1]


def personal_bounds(refs, body, category, style=None, exclude_id=None, adjust=True, estimated=()):
    """Khoảng độ dư riêng của bạn, suy từ các món mẫu chuẩn CÙNG loại đồ và CÙNG kiểu dáng.

    Độ dư của mẫu = số đo mẫu − số đo cơ thể LÚC thấy vừa; khoảng vừa = [nhỏ nhất − dung sai, lớn nhất + dung sai].
    Món mới trừ số đo cơ thể hiện tại, nên cơ thể thay đổi thì size gợi ý cũng đổi theo.
    adjust: chỉnh món mẫu theo hãng của nó, như món mới (trừ vùng đã sửa, vì đó là số bạn đo thật). Đặt False khi món mới cũng dùng số gốc trên bảng size.
    """
    st = style or default_style(category)
    use = [r for r in refs if r["category"] == category and r.get("chart_type", "garment") == "garment"
           and (r.get("style") or default_style(category)) == st and r["id"] != exclude_id]
    then = {r["id"]: ref_body(r, body, estimated) for r in use}
    out, stretch = {}, {}
    for z in CATEGORIES[category]["ease"]:
        have = [r for r in use if z in r["values"] and body.get(z)]
        if not have:
            continue
        off = lambda r: (zone_offset(category, z, r.get("offset", 0))
                         if adjust and z not in r.get("altered", {}) else 0)
        eases = [r["values"][z] + off(r) - then[r["id"]][z] for r in have]
        tol = REF_TOL[ZONE_KIND[z]]
        out[z] = (round(min(eases) - tol, 1), round(max(eases) + tol, 1))
        stretch[z] = any(r.get("stretch") for r in have)
    return {"bounds": out, "refs": use, "stretch": stretch, "extra": waist_extra(category, body)}


def own_reference(refs, item_id, body, chart, estimated=()):
    """Món đang xem chính là mẫu chuẩn → (personal, chart) để chấm theo chính nó; None nếu không phải.
    Bạn đã mặc và thấy vừa nên size mẫu là mốc (đồ đã sửa thì tính số sau khi sửa), các size khác so với nó
    trên những vùng size mẫu có."""
    me = next((r for r in refs if r["id"] == item_id), None)
    if not me:
        return None
    p = personal_bounds([me], body, me["category"], me.get("style"), adjust=False, estimated=estimated)
    if not p["bounds"]:
        return None
    p["own"] = True
    rows = {s: {z: v for z, v in row.items() if z in me["values"]} for s, row in chart.items()}
    return p, {**rows, me["size"]: me["values"]}


def altered_zones(orig, new, current=None):
    """So số trên bảng size với số sau khi sửa → {vùng: cm} các vùng đã đổi. Lên gấu làm ngắn cả dài chân trong
    lẫn ngoài, nên chỉ đổi một số thì số kia tự đổi theo. current: số đang lưu (mặc định là bảng size)."""
    now = {**orig, **(current or {})}
    vals = {z: round(new.get(z) or now[z], 1) for z in orig}
    if "inseam" in orig and "outseam" in orig:
        d_in, d_out = vals["inseam"] - now["inseam"], vals["outseam"] - now["outseam"]
        if d_in and not d_out:
            vals["outseam"] = round(now["outseam"] + d_in, 1)
        elif d_out and not d_in:
            vals["inseam"] = round(now["inseam"] + d_out, 1)
    return {z: v for z, v in vals.items() if v != round(orig[z], 1)}


def ref_warnings(personal, category, style=None):
    """Vùng có khoảng mẫu chuẩn lệch xa mức chung → [(vùng, chênh cm)] (thường do số đo cơ thể sai)."""
    out = []
    for z, (lo, hi) in (personal or {}).get("bounds", {}).items():
        glo, ghi, _ = bounds(category, z, "vua", False, "garment", style, extra=personal.get("extra", 0))
        diff = (lo + hi) / 2 - (glo + ghi) / 2
        if abs(diff) > REF_WARN[ZONE_KIND[z]]:
            out.append((z, round(diff, 1)))
    return out


def bounds(category, zone, pref="vua", stretch=False, chart_type="garment", style=None, personal=None, extra=0.0):
    """Khoảng độ dư chấp nhận (lo, hi) và trọng số của một vùng. extra: phần nới mức tối đa ở eo áo (waist_extra)."""
    lo, hi, w = CATEGORIES[category]["ease"][zone]
    kind = ZONE_KIND[zone]
    shift = PREF_SHIFT.get(pref, 0) if pref_applies(category, zone) else 0
    if chart_type == "body":
        lo, hi = BODY_TOL["foot"] if category in SHOE_CATS else BODY_TOL[kind]
        shift *= 0.5
    elif personal and zone in personal["bounds"]:
        lo, hi = personal["bounds"][zone]
    else:
        lo, hi = style_ease(category, zone, style) or (lo, hi)
        hi += extra if zone == "waist" else 0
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
    hw    = {'M': {'height': (165, 172), 'weight': (58, 65)}, ...}; chỉ dùng cho size mà số đo không đủ để
            đánh giá, tức thiếu số đo thật ở vùng quyết định (KEY_ZONE: ngực / eo / dài chân).
    offset: hiệu chỉnh theo hãng (cm cộng vào số đo món đồ), lấy từ phản hồi.
    estimated: các vùng là số ước lượng → nửa trọng số.
    shape: dáng người (body_shape) → tăng trọng số vùng quan trọng.
    alter: chấp nhận sửa đồ (lên gấu, bóp eo…) → vùng dài / rộng hơn mức vừa trong giới hạn sửa được
           không bị phạt nặng, ghi số cm cần sửa (chỉ với bảng số đo sản phẩm).
    Trả về danh sách size đã xếp hạng; phần tử đầu có n > 0 là size nên chọn.
    score chỉ nói về độ vừa; form (xem core/form.py) là đánh giá riêng, chỉ góp vào thứ tự xếp hạng.
    """
    hw = close_ranges(hw or {})
    unit = SHOE_PENALTY if category in SHOE_CATS else 1
    mult = (shape or {}).get("mult", {})
    extra = waist_extra(category, body)
    me = {"height": body.get("height"), "weight": weight}
    key = KEY_ZONE[CATEGORIES[category]["group"]]
    results = []
    for size in size_order(chart, hw):
        zones = chart.get(size, {})
        detail, hwd, score, dev = {}, {}, 0.0, 0.0
        for z in CATEGORIES[category]["ease"]:
            if z not in zones or not body.get(z):
                continue
            lo, hi, w = bounds(category, z, pref, stretch, chart_type, style, personal, extra)
            w *= mult.get(z, 1.0) * (EST_WEIGHT if z in estimated else 1.0)
            # điểm giữa lấy theo vải thường: vải co giãn chỉ cho phép chật hơn, không có nghĩa là nên mặc chật hơn
            lo0 = bounds(category, z, pref, False, chart_type, style, personal, extra)[0]
            mid = (lo0 + hi) / 2
            garment = zones[z] + zone_offset(category, z, offset)
            ease = round(garment - body[z], 3)          # bỏ sai số dấu phẩy động ở sát mép khoảng
            p = zone_penalty(ease, lo, hi) * unit
            comfy = lo                                  # dưới mức này mới thật sự chật
            if style in LOOSE_STYLES and chart_type == "garment":
                comfy = min(lo, bounds(category, z, pref, stretch)[0])
            if ease < lo and comfy < lo:
                p = LOOSE_COST * (lo - max(ease, comfy)) + zone_penalty(ease, comfy, hi)
            fix = None
            rule = alter_rule(category, style or default_style(category), z) if alter else None
            if rule and chart_type == "garment" and ease > hi:
                need = ease - hi                        # phần dư ra khỏi khoảng vừa, buộc phải sửa
                # Trong giới hạn chỉ phạt nhẹ, phần vượt giới hạn phạt như thường. Điểm tăng liền mạch,
                # nên người to lên không bị gợi ý size nhỏ đi, và bật sửa đồ không làm điểm xấu đi.
                p = ALTER_COST * min(need, rule[1]) + max(0.0, need - rule[1])
                if round(need, 1) <= rule[1]:
                    # nên sửa về giữa khoảng vừa, nhưng không quá giới hạn
                    fix = round(min(ease - mid, rule[1]), 1)
            score += p * w
            # độ lệch khỏi giữa khoảng vừa: dùng để chọn giữa các size cùng "vừa"
            dev += w * abs(ease - mid) / ((hi - lo0) or 1)
            status = "sua" if fix else ("vua" if p == 0 else ("chat" if ease < comfy else "thieu" if ease < lo else "rong"))
            detail[z] = {"body": body[z], "garment": round(garment, 1),
                         "ease": round(ease, 1), "lo": lo, "hi": hi, "est": z in estimated,
                         "ref": bool(personal and chart_type != "body" and z in personal["bounds"]),
                         "status": status, "penalty": round(p * w, 2), "fix": fix,
                         "fix_note": rule[2] if (fix and rule) else None,
                         "fix_max": rule[1] if rule else None}
        measured = key in detail and key not in estimated
        for m, (lo, hi) in ({} if measured else hw.get(size, {})).items():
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
                        "n": len(detail) + len(hwd), "detail": detail, "hw": hwd,
                        "measured": measured,
                        "no_key": key not in detail and "weight" not in hwd
                                  and not (personal or {}).get("own"),
                        "form": (form.judge(detail, body, category, style, pref, personal)
                                 if chart_type == "garment" and detail else None)})
    # Size thiếu số đo (ít tiêu chí hơn size đầy đủ nhất) xếp sau, để ô trống không bị coi là "vừa".
    # Đã có size chấm được bằng số đo thì size chỉ có chiều cao / cân nặng cũng xếp sau.
    top = [r for r in results if r["measured"]] or results
    max_n = max((r["n"] for r in top), default=0)
    for r in results:
        r["partial"] = 0 < r["n"] and (r["n"] < max_n or r["measured"] != top[0]["measured"])

    def rank(r):
        """Độ vừa trước. Form chỉ góp điểm giữa các size mặc được, nên không bao giờ kéo sang size chật hẳn."""
        if r["score"] > GOOD_SCORE:
            return True, r["score"]
        return False, round(r["score"] + (r["form"] or {}).get("points", 0), 2)

    return sorted(results, key=lambda r: (r["n"] == 0, r["no_key"], r["partial"], *rank(r), r["dev"], -r["n"]))


def size_verdict(r):
    """Đánh giá tổng của một size: 'vua' | 'sua' | 'chat' | 'rong' | 'thieu' (mặc được nhưng chưa đủ rộng so với
    kiểu dáng) | 'na' (không có dữ liệu)."""
    if not r or r["n"] == 0:
        return "na"
    sts = [d["status"] for d in r["detail"].values()] + [d["status"] for d in r["hw"].values()]
    if all(s == "vua" for s in sts):
        return "vua"
    if all(s in ("vua", "sua") for s in sts):
        return "sua"
    return next(s for s in ("chat", "rong", "thieu") if s in sts)


def circ_verdict(r, category):
    """Đánh giá chỉ trên các vùng mà hiệu chỉnh theo hãng tác động (số đo vòng; giày dép: dài chân).

    Dùng để học từ phản hồi: app báo 'chật' chỉ vì ống ngắn thì không nói gì về số đo vòng của hãng.
    Bảng không có vùng nào như vậy → dựa vào chiều cao / cân nặng nếu có, không thì 'na'.
    """
    if not r:
        return "na"
    return size_verdict(_circ_part(r, category))


def _circ_part(r, category):
    det = {z: d for z, d in r["detail"].items() if zone_offset(category, z, 1.0)}
    hw = {} if det else r["hw"]
    return {"n": len(det) + len(hw), "detail": det, "hw": hw,
            "score": sum(d["penalty"] for d in (*det.values(), *hw.values()))}


def feedback_prediction(r, category, result):
    """(predicted, predicted_circ) để ghi kèm phản hồi. Lệch ít ("Hơi chật") mà mặc thấy vừa hoặc chật thì
    app đều đoán đúng → ghi trùng thực tế, để không hiệu chỉnh cả hãng chỉ vì vài mm."""
    v = size_verdict(r)
    if v == "na":
        return None, None
    circ = circ_verdict(r, category)
    v, circ = ("vua" if x == "thieu" else x for x in (v, circ))       # chưa đủ rộng so với kiểu vẫn là mặc vừa
    if circ in ("chat", "rong") and _circ_part(r, category)["score"] <= GOOD_SCORE:
        circ = result if result in ("vua", circ) else "vua"
    return v, circ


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
    if score <= GOOD_SCORE:
        return "Khá vừa", "success"
    if score <= OK_SCORE:
        return "Tạm được, nên thử trước khi mua", "warning"
    return "Không có size nào thật sự vừa", "error"


def status_word(zone, status):
    """Chữ cho trạng thái của một vùng: số đo dài thì nói ngắn / dài thay vì chật / rộng."""
    if zone in LENGTH_ZONES or zone == "foot_len":
        return {"chat": "Ngắn", "rong": "Dài", "thieu": "Chưa đủ dài"}.get(status, RESULT_LABEL[status])
    return RESULT_LABEL[status]


def _misfits(r):
    """Vùng không vừa, nặng nhất trước → [(vùng, chữ)], cùng hướng với đánh giá tổng của size."""
    v = size_verdict(r)
    both = {**r["detail"], **r["hw"]}
    off = sorted((z for z, d in both.items() if d["status"] == v), key=lambda z: -both[z]["penalty"])
    return [(z, status_word(z, v)) for z in off]


def size_label(r):
    """Nhãn ngắn cho ô của một size → (mã màu, chữ). Cùng ngưỡng điểm với result_label nên không trái nhau:
    lệch ít thì ghi "Hơi chật", không ghi "Chật"."""
    v = size_verdict(r)
    if v == "na":
        return v, "Thiếu dữ liệu"
    if v != "chat" and r["no_key"]:
        return "na", "Chưa đủ dữ liệu"
    if v == "vua":
        return v, "Vừa"
    if v == "sua":
        return v, "Vừa nếu sửa"
    word = _misfits(r)[0][1]
    if v == "thieu":
        return v, word
    return ("rong", f"Hơi {word.lower()}") if r["score"] <= GOOD_SCORE else (v, word)


def result_label(r):
    """Nhãn chính cho size nên chọn → (chữ, success | warning | error), gộp độ vừa, thiếu số đo và form."""
    label, kind = overall_label(r["score"])
    v, level = size_verdict(r), (r.get("form") or {}).get("level")
    if r["no_key"] and kind != "error":
        return "Chưa đủ dữ liệu để kết luận", "warning"
    if v == "sua":            # còn vùng chật / quá rộng thì sửa cũng không vừa → giữ nhãn theo điểm
        label = "Vừa nếu sửa"
    if kind == "success" and level == "xau":
        return ("Sửa xong vẫn luộm thuộm" if v == "sua" else "Mặc được nhưng form luộm thuộm"), "warning"
    if kind == "success" and level == "hoi":
        return ("Vừa nếu sửa, form hơi thùng" if v == "sua" else "Mặc được, form hơi thùng"), kind
    if v == "thieu":
        return (f"Mặc được, {_misfits(r)[0][1].lower()} so với kiểu này",
                "success" if kind == "success" else "warning")
    if kind == "success" and v in ("chat", "rong"):
        zone, word = _misfits(r)[0]
        if zone in HW_LABEL:
            return f"Khá vừa, {HW_LABEL[zone].lower()} hơi {'vượt' if v == 'chat' else 'dưới'} khoảng của size", kind
        return f"Khá vừa, {label_of(zone).lower()} hơi {word.lower()}", kind
    return label, kind


def label_of(zone):
    return ZONE_LABEL.get(zone) or HW_LABEL.get(zone, zone)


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


def looks_like_garment(chart, category):
    """Bảng đánh dấu "số đo cơ thể" nhưng trông như số đo của chính cái áo: có dài áo, hoặc ngực quá lớn so với
    tên size (size M ngực 104 là số của áo, không phải của người mặc size M)."""
    if category not in TOP_CATS:
        return False
    return any("torso" in row or row.get("chest", 0) > BODY_CHEST_MAX.get(size.strip().upper(), 999)
               for size, row in chart.items())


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
