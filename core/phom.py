"""Chấm phom dáng quần: mặc lên có đẹp không, tách riêng với độ vừa. Hàm thuần, ngưỡng nằm ở config.PHOM."""
from .config import (PHOM_COST, PHOM_SHORT, PREF_SHIFT, STYLES, ZONE_LABEL, default_style,
                     phom_rule, pref_applies)


def _cm(v):
    return f"{v:.1f}".rstrip("0").rstrip(".").replace(".", ",")


def _limits(zone, rule, body, category, style, pref, personal):
    """(đẹp đến, luộm thuộm từ) theo cm độ dư, và có bị hạ vì chiều cao không."""
    ok, bad = (p / 100 * body[zone] for p in rule[zone])
    h, cut = body.get("height"), 0.0
    if style in PHOM_SHORT["styles"] and h and h < PHOM_SHORT["height"]:
        cut = min((PHOM_SHORT["height"] - h) * PHOM_SHORT["per_cm"], PHOM_SHORT["max"])
        ok, bad = ok * (1 - cut), bad * (1 - cut)
    gap = bad - ok
    if personal and zone in personal["bounds"]:        # rộng như món mẫu bạn đang mặc thì không chê
        ok = max(ok, personal["bounds"][zone][1])
    if pref_applies(category, zone):
        ok += PREF_SHIFT.get(pref, 0)
    return ok, ok + gap, cut > 0


def judge(detail, body, category, style=None, pref="vua", personal=None):
    """
    detail: chi tiết từng vùng của một size (fit.evaluate). Vùng có "fix" được chấm theo số đo SAU khi sửa.
    Trả về {"level": dep | bo | hoi | xau | na, "points": điểm trừ khi xếp hạng, "reasons": [câu giải thích]};
    None nếu loại đồ chưa hỗ trợ.
    """
    style = style or default_style(category)
    rule = phom_rule(category, style)
    if not rule:
        return None
    name = STYLES["bottom"][style]["label"]
    after = {z: d["ease"] - (d.get("fix") or 0) for z, d in detail.items()}
    over, reasons = {}, []           # over: 0 = còn đẹp, 1 = luộm thuộm
    for z in ("hip", "thigh"):
        if z not in detail:
            continue
        ok, bad, short = _limits(z, rule, body, category, style, pref, personal)
        over[z] = max(0.0, (after[z] - ok) / (bad - ok))
        if over[z] > 0:
            txt = (f"{ZONE_LABEL[z]} dư {_cm(after[z])} cm ({after[z] / body[z] * 100:.0f}% cơ thể), "
                   f"kiểu {name} chỉ đẹp đến khoảng {_cm(ok)} cm")
            reasons.append(txt + (", đã tính chiều cao của bạn" if short else ""))
    length = next((z for z in ("inseam", "outseam") if z in detail and "len" in rule), None)
    if length:
        ok, bad = rule["len"]
        if personal and length in personal["bounds"]:
            ok, bad = max(ok, personal["bounds"][length][1]), max(ok, personal["bounds"][length][1]) + bad - ok
        over[length] = max(0.0, (after[length] - ok) / (bad - ok))
        if over[length] > 0:
            reasons.append(f"Ống dài dư {_cm(after[length])} cm, vải dễ đùn ở cổ chân")

    # Mông và đùi thường cùng dư khi lên size → lấy vùng nặng hơn; ống dài là lỗi riêng nên cộng thêm
    def total(skip_est):
        v = {z: x for z, x in over.items() if not (skip_est and detail[z]["est"])}
        return max(v.get("hip", 0), v.get("thigh", 0)) + v.get(length, 0)

    amount = total(False)
    tight = [z for z in ("hip", "thigh") if z in detail and detail[z]["status"] == "chat"]
    if amount > 0:
        # số đo ước lượng chỉ đủ để nhắc "hơi thùng", không đủ để chê "luộm thuộm"
        level = "xau" if total(True) >= 1 else "hoi"
    elif tight:
        level = "bo"
        reasons = [f"{ZONE_LABEL[z]} còn thiếu {_cm(detail[z]['lo'] - detail[z]['ease'])} cm so với kiểu {name}"
                   for z in tight]
    elif "hip" not in detail and "thigh" not in detail:
        level, reasons = "na", ["Cần số đo mông hoặc đùi của quần để chấm form"]
    else:
        level = "dep"
    return {"level": level, "points": round(PHOM_COST * amount ** 2, 2), "reasons": reasons}
