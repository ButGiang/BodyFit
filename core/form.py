"""Chấm form dáng: mặc lên có đẹp không, tách riêng với độ vừa. Hàm thuần, ngưỡng nằm ở config.FORM / FORM_TOP."""
from .config import (CATEGORIES, FORM_COST, FORM_SHORT, PREF_SHIFT, STYLES, TOP_CATS, ZONE_KIND, ZONE_LABEL,
                     default_style, form_rule, pref_applies, waist_extra)


def _cm(v):
    return f"{v:.1f}".rstrip("0").rstrip(".").replace(".", ",")


def _limits(zone, rule, body, category, style, pref, personal):
    """(đẹp đến, luộm thuộm từ) theo cm độ dư, và có bị hạ vì chiều cao không."""
    ok, bad = rule["len" if zone in ("inseam", "outseam") else zone]
    cat, short = CATEGORIES[category], False
    if ZONE_KIND[zone] == "circ":
        ok, bad = ok / 100 * body[zone], bad / 100 * body[zone]
        h = body.get("height")
        if style in FORM_SHORT["styles"] and h and h < FORM_SHORT["height"]:
            cut = min((FORM_SHORT["height"] - h) * FORM_SHORT["per_cm"], FORM_SHORT["max"])
            ok, bad, short = ok * (1 - cut), bad * (1 - cut), True
    gap = bad - ok
    if category in TOP_CATS:
        if ZONE_KIND[zone] == "circ":
            ok += cat.get("layer", 0) + (waist_extra(category, body) if zone == "waist" else 0)
        elif zone == "torso":                          # sơ mi, blazer… vốn dài hơn áo thun
            ok += cat["ease"]["torso"][0] - CATEGORIES["ao"]["ease"]["torso"][0]
    if personal and zone in personal["bounds"]:        # rộng như món mẫu bạn đang mặc thì không chê
        ok = max(ok, personal["bounds"][zone][1])
    if pref_applies(category, zone):
        ok += PREF_SHIFT.get(pref, 0)
    return ok, ok + gap, short


def _reason(zone, ease, body, ok, short, name):
    if zone in ("inseam", "outseam"):
        return f"Ống dài dư {_cm(ease)} cm, vải dễ đùn ở cổ chân"
    if zone == "shoulder":
        return f"Vai áo rộng hơn vai bạn {_cm(ease)} cm, kiểu {name} chỉ đẹp đến khoảng {_cm(ok)} cm"
    if zone == "torso":
        return f"Thân áo dài dư {_cm(ease)} cm, kiểu {name} chỉ đẹp đến khoảng {_cm(ok)} cm"
    return (f"{ZONE_LABEL[zone]} dư {_cm(ease)} cm ({ease / body[zone] * 100:.0f}% cơ thể), "
            f"kiểu {name} chỉ đẹp đến khoảng {_cm(ok)} cm" + (", đã tính chiều cao của bạn" if short else ""))


def judge(detail, body, category, style=None, pref="vua", personal=None):
    """
    detail: chi tiết từng vùng của một size (fit.evaluate). Vùng có "fix" được chấm theo số đo SAU khi sửa.
    Trả về {"level": dep | bo | thieu | hoi | xau | na, "points": điểm trừ khi xếp hạng, "reasons": [câu giải thích]};
    None nếu loại đồ không chấm (giày dép).
    """
    style = style or default_style(category)
    rule = form_rule(category, style)
    if not rule:
        return None
    top = category in TOP_CATS
    name = STYLES[CATEGORIES[category]["group"]][style]["label"]
    width = [z for z in (("chest", "waist", "shoulder") if top else ("hip", "thigh")) if z in detail]
    length = next((z for z in (("torso",) if top else ("inseam", "outseam")) if z in detail
                   and ("torso" if top else "len") in rule), None)
    over, reasons = {}, []           # over: 0 = còn đẹp, 1 = luộm thuộm
    for z in width + ([length] if length else []):
        ease = detail[z]["ease"] - (detail[z].get("fix") or 0)
        ok, bad, short = _limits(z, rule, body, category, style, pref, personal)
        over[z] = max(0.0, (ease - ok) / (bad - ok))
        if over[z] > 0:
            reasons.append(_reason(z, ease, body, ok, short, name))

    # Các vùng bề ngang thường cùng dư khi lên size → lấy vùng nặng nhất; dài quá là lỗi riêng nên cộng thêm
    def total(skip_est):
        v = {z: x for z, x in over.items() if not (skip_est and detail[z]["est"])}
        return max((v.get(z, 0) for z in width), default=0) + v.get(length, 0)

    amount = total(False)
    tight = [z for z in width if detail[z]["status"] in ("chat", "thieu")]
    if amount > 0:
        # số đo ước lượng chỉ đủ để nhắc "hơi thùng", không đủ để chê "luộm thuộm"
        level = "xau" if total(True) >= 1 else "hoi"
    elif tight:
        level = "bo" if any(detail[z]["status"] == "chat" for z in tight) else "thieu"
        reasons = [f"{ZONE_LABEL[z]} còn thiếu {_cm(detail[z]['lo'] - detail[z]['ease'])} cm so với kiểu {name}"
                   for z in tight]
    elif not any(ZONE_KIND[z] == "circ" for z in width):
        level = "na"
        reasons = [f"Cần số đo {'ngực hoặc eo của áo' if top else 'mông hoặc đùi của quần'} để chấm form"]
    else:
        level = "dep"
    return {"level": level, "points": round(FORM_COST * amount ** 2, 2), "reasons": reasons}
