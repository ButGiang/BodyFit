"""Khối hiển thị kết quả độ vừa (dùng chung cho trang Kiểm tra đồ và Tủ đồ)."""
import pandas as pd
import streamlit as st

from .config import (CATEGORIES, HW_LABEL, HW_MAX, HW_MIN, HW_UNIT, KEY_ZONE, FORM_LABEL, PREF_LABEL,
                     SHOE_CATS, SHOE_OFFSET_SCALE, STATUS_ICON, ZONE_LABEL, ALTER, alter_rule)
from .fit import (alterations, evaluate, label_of, ref_warnings, result_label, size_label, size_order,
                  size_verdict, status_word)
from .style import esc, fmt, render

HW_STATUS = {"vua": "Trong khoảng", "chat": "Vượt khoảng", "rong": "Dưới khoảng"}
FORM_TONE = {"dep": "vua", "bo": "rong", "thieu": "thieu", "hoi": "rong", "xau": "chat", "na": "na"}     # mã màu dùng lại của độ vừa


def size_status(r):
    v, txt = size_label(r)
    if r.get("partial"):
        txt += " · thiếu số đo"
    return v, txt


def _track(lo, hi, value, status):
    a, b = min(lo, value) - 2, max(hi, value) + 2
    pct = lambda x: (x - a) / (b - a) * 100
    return (f'<div class="bf-track"><div class="bf-range" style="left:{pct(lo):.1f}%;'
            f'width:{max(pct(hi) - pct(lo), 1.5):.1f}%"></div>'
            f'<div class="bf-marker {status}" style="left:{pct(value):.1f}%"></div></div>')


def form_box(p):
    body = "".join(f"<br>{esc(x)}." for x in p["reasons"])
    tone = " warn" if p["level"] in ("hoi", "xau") else ""
    return (f'<div class="bf-note{tone}"><b>Form dáng: </b>'
            f'<b class="s-{FORM_TONE[p["level"]]}">{FORM_LABEL[p["level"]]}</b>{body}</div>')


def zone_bar(zone, d, chart_type="garment"):
    lo, hi, e, s = d["lo"], d["hi"], d["ease"], d["status"]
    est = ' <span class="bf-tag est">ước lượng</span>' if d.get("est") else ""
    est += ' <span class="bf-tag ref">mẫu chuẩn</span>' if d.get("ref") else ""
    rng_label = "Theo mẫu chuẩn" if d.get("ref") else "Độ dư hợp lý"
    item_label = "Món đồ"
    if chart_type == "body":          # bảng ghi số đo của người mặc, không phải của món đồ
        rng_label, item_label = "Lệch cho phép", "Size này cho người"
    body_txt = f"≈ {fmt(d['body'])}" if d.get("est") else fmt(d["body"])
    fix_txt = ""
    if d.get("fix"):
        note = f" ({esc(d['fix_note'])})" if d.get("fix_note") else ""
        fix_txt = (f'<span class="s-sua"><b>✂️ {esc(ALTER[zone].capitalize())} khoảng {fmt(d["fix"])} cm</b>'
                   f'{note}</span>')
    elif s == "rong" and d.get("fix_max") is not None:
        fix_txt = f'<span>Dư quá mức sửa được (tối đa {fmt(d["fix_max"])} cm)</span>'

    return f"""<div class="bf-zone">
      <div class="bf-zone-head"><span>{esc(ZONE_LABEL[zone])}{est}</span>
        <span class="bf-tag {s}">{status_word(zone, s)} · {e:+.1f} cm</span></div>
      {_track(lo, hi, e, s)}
      <div class="bf-zone-foot"><span>Cơ thể: <b>{body_txt} cm</b></span>
        <span>{item_label}: <b>{fmt(d['garment'])} cm</b></span>
        <span>{rng_label}: {lo:+.1f} → {hi:+.1f} cm</span>{fix_txt}</div></div>"""


def hw_text(lo, hi):
    if lo <= HW_MIN:
        return f"đến {fmt(hi)}"
    return f"từ {fmt(lo)}" if hi >= HW_MAX else f"{fmt(lo)} – {fmt(hi)}"


def hw_bar(metric, d):
    lo, hi, v, s = d["lo"], d["hi"], d["body"], d["status"]
    u = HW_UNIT[metric]
    return f"""<div class="bf-zone">
      <div class="bf-zone-head"><span>{HW_LABEL[metric]}</span>
        <span class="bf-tag {s}">{HW_STATUS[s]}</span></div>
      {_track(lo, hi, v, s)}
      <div class="bf-zone-foot"><span>Bạn: <b>{fmt(v)} {u}</b></span>
        <span>Size phù hợp: {hw_text(lo, hi)} {u}</span></div></div>"""


@st.fragment
def result_view(body, chart, category, chart_type, stretch, offset=0.0, key="rv",
                hw=None, weight=None, estimated=(), shape=None, style=None, personal=None):
    """Là fragment: đổi 'kiểu mặc' chỉ chạy lại phần này, không chạy lại cả trang."""
    hw = hw or {}
    pa, pb = st.columns([1, 1], vertical_alignment="bottom")
    with pa:
        pref = st.segmented_control("Bạn thích mặc", list(PREF_LABEL), default="vua",
                                    format_func=PREF_LABEL.get, key=f"{key}_pref",
                                    help="Áp dụng cho thân áo, tay áo, mông và đùi. Cổ áo và cạp quần luôn "
                                         "tính theo mức vừa.") or "vua"
    can_alter = chart_type == "garment" and any(alter_rule(category, style, z) for z in CATEGORIES[category]["ease"])
    alter = pb.toggle("Chấp nhận sửa đồ", key=f"{key}_alter", disabled=not can_alter,
                      help="Món đồ dài hơn hoặc rộng hơn một chút vẫn tính là vừa nếu sửa được mà không "
                           "phá dáng (lên gấu, bóp eo…). Giới hạn tuỳ loại đồ và kiểu dáng; chật hoặc ngắn "
                           "thì không sửa được."
                      ) if can_alter else False
    res = evaluate(body, chart, category, pref, stretch, chart_type, offset,
                   hw=hw, weight=weight, estimated=estimated, shape=shape, style=style, personal=personal,
                   alter=alter)
    ok = [r for r in res if r["n"] > 0]
    if not ok:
        st.warning("Không có vùng đo nào để so sánh. Kiểm tra lại số đo cơ thể, cân nặng "
                   "hoặc các cột của bảng size.")
        return

    best = ok[0]
    order = size_order(chart, hw)
    label, kind = result_label(best)
    tone = {"success": "", "warning": "warn", "error": "bad"}[kind]
    sub = []                    # chỉ ghi việc cần làm hoặc điều làm số hiển thị khác bảng size
    if best["no_key"]:
        key_zone = ZONE_LABEL[KEY_ZONE[CATEGORIES[category]["group"]]].lower()
        sub.append(f"Thiếu {key_zone} (của bạn hoặc của món đồ)")
    if size_verdict(best) == "sua":
        sub.append("Cần " + ", ".join(f"{a} khoảng {fmt(cm)} cm" for a, cm in alterations(best)))
    if offset:
        eff = offset * SHOE_OFFSET_SCALE if category in SHOE_CATS else offset
        sub.append(f"Đã chỉnh theo hãng {eff:+.1f} cm")
    sub_html = f'<div class="bf-result-sub">{esc(" · ".join(sub))}</div>' if sub else ""
    render(f"""<div class="bf-result {tone}"><div class="bf-size">{esc(best['size'])}</div>
               <div><div class="bf-result-eyebrow">Size nên chọn</div>
               <div class="bf-result-title">{esc(label)}</div>{sub_html}</div></div>""")

    # Ô từng size, giữ thứ tự gốc của bảng size
    tiles = []
    for size in order:
        r = next(x for x in res if x["size"] == size)
        s, txt = size_status(r)
        p = r.get("form")
        form = (f'<div class="bf-tile-st s-{FORM_TONE[p["level"]]}">Form: {FORM_LABEL[p["level"]].lower()}</div>'
                if p and p["level"] != "na" else "")
        cls = "bf-tile best" if size == best["size"] else "bf-tile"
        tiles.append(f'<div class="{cls}"><div class="bf-tile-size">{esc(size)}</div>'
                     f'<div class="bf-tile-st s-{s}">{txt}</div>{form}</div>')
    render('<div class="bf-tiles">' + "".join(tiles) + "</div>")
    if best.get("form"):
        render(form_box(best["form"]))

    warn = ref_warnings(personal, category, style) if chart_type == "garment" else []
    if warn:
        txt = ", ".join(f"{label_of(z)} {d:+.1f} cm" for z, d in warn)
        render(f'<div class="bf-note warn"><b>Mẫu chuẩn lệch nhiều so với mức chung</b><br>{esc(txt)}. '
               'Nếu bạn vẫn mặc món mẫu thấy vừa, có thể số đo cơ thể ở vùng này chưa chính xác. Nên đo lại.</div>')

    bars = "".join(zone_bar(z, d, chart_type) for z, d in best["detail"].items())
    bars += "".join(hw_bar(m, d) for m, d in best["hw"].items())
    render(f'<div class="bf-group">Chi tiết size {esc(best["size"])}</div>' + bars)

    with st.expander("So sánh tất cả các size"):
        zones = [z for z in CATEGORIES[category]["ease"] if any(z in r["detail"] for r in res)]
        metrics = [m for m in HW_LABEL if any(m in r["hw"] for r in res)]
        rows = []
        for r in res:
            row = {"Size": r["size"], "Điểm lệch": r["score"] if r["n"] else None}
            if any(x.get("form") for x in res):
                row["Form"] = FORM_LABEL[r["form"]["level"]] if r.get("form") else "—"
            for z in zones:
                d = r["detail"].get(z)
                row[ZONE_LABEL[z]] = f"{STATUS_ICON[d['status']]} {d['ease']:+.1f}" if d else "—"
            for m in metrics:
                d = r["hw"].get(m)
                row[HW_LABEL[m]] = (f"{STATUS_ICON[d['status']]} {hw_text(d['lo'], d['hi'])}"
                                    if d else "—")
            rows.append(row)
        st.dataframe(pd.DataFrame(rows), hide_index=True)
