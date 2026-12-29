"""Khối hiển thị kết quả độ vừa (dùng chung cho trang Kiểm tra đồ và Tủ đồ)."""
import pandas as pd
import streamlit as st

from .config import (CATEGORIES, HW_LABEL, HW_MAX, HW_MIN, HW_UNIT, PANTS_CATS, PREF_LABEL, RESULT_LABEL,
                     SHOE_CATS, SHOE_OFFSET_SCALE, STATUS_ICON, STYLES, TOP_CATS, ZONE_LABEL, ALTER, alter_rule)
from .fit import (alterations, evaluate, label_of, overall_label, ref_warnings, size_conflicts, size_order,
                  size_verdict)
from .style import esc, fmt, render

HW_STATUS = {"vua": "Trong khoảng", "chat": "Vượt khoảng", "rong": "Dưới khoảng"}
VERDICT_TXT = {"na": "Thiếu dữ liệu", "vua": "Vừa", "chat": "Chật", "rong": "Rộng", "sua": "Vừa nếu sửa"}


def size_status(r):
    v = size_verdict(r)
    txt = VERDICT_TXT[v]
    if r.get("partial"):
        txt += " · thiếu số đo"
    return v, txt


def _track(lo, hi, value, status):
    a, b = min(lo, value) - 2, max(hi, value) + 2
    pct = lambda x: (x - a) / (b - a) * 100
    return (f'<div class="bf-track"><div class="bf-range" style="left:{pct(lo):.1f}%;'
            f'width:{max(pct(hi) - pct(lo), 1.5):.1f}%"></div>'
            f'<div class="bf-marker {status}" style="left:{pct(value):.1f}%"></div></div>')


def zone_bar(zone, d):
    lo, hi, e, s = d["lo"], d["hi"], d["ease"], d["status"]
    est = ' <span class="bf-tag est">ước lượng</span>' if d.get("est") else ""
    est += ' <span class="bf-tag ref">mẫu chuẩn</span>' if d.get("ref") else ""
    rng_label = "Theo mẫu chuẩn" if d.get("ref") else "Độ dư hợp lý"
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
        <span class="bf-tag {s}">{RESULT_LABEL[s]} · {e:+.1f} cm</span></div>
      {_track(lo, hi, e, s)}
      <div class="bf-zone-foot"><span>Cơ thể: <b>{body_txt} cm</b></span>
        <span>Món đồ: <b>{fmt(d['garment'])} cm</b></span>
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


def shape_box(shape):
    return (f'<div class="bf-note"><b>Dáng người: {esc(shape["label"])}</b> · ngực − eo = {fmt(shape["drop"])} cm'
            f'<br>Nên chọn <b>{esc(shape["fit"])}</b>. {esc(shape["desc"])}</div>')


@st.fragment
def result_view(body, chart, category, chart_type, stretch, offset=0.0, n_feedback=0, key="rv",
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
    label, kind = overall_label(best["score"])
    tone = {"success": "", "warning": "warn", "error": "bad"}[kind]
    sub = f"Điểm lệch {fmt(best['score'], 2)} · so sánh {best['n']} tiêu chí"
    fixes = alterations(best)
    if size_verdict(best) == "sua":       # còn vùng chật / quá rộng thì sửa cũng không vừa → giữ nhãn theo điểm
        label = "Vừa nếu sửa"
        sub = "Cần " + ", ".join(f"{a} khoảng {fmt(cm)} cm" for a, cm in fixes) + " · " + sub
    grp = STYLES.get(CATEGORIES[category]["group"], {})
    if style in grp:
        sub += f" · kiểu {grp[style]['label']}"
    if personal and any(d.get("ref") for d in best["detail"].values()):
        sub += f" · so với {len(personal['refs'])} mẫu chuẩn của bạn"
    n_est = sum(1 for d in best["detail"].values() if d.get("est"))
    if n_est:
        sub += f" · {n_est} vùng dùng số ước lượng"
    if offset:
        eff = offset * SHOE_OFFSET_SCALE if category in SHOE_CATS else offset
        where = "chiều dài chân" if category in SHOE_CATS else "số đo vòng"
        sub += f" · đã hiệu chỉnh theo hãng {eff:+.1f} cm ({where}) từ {n_feedback} phản hồi"
    render(f"""<div class="bf-result {tone}"><div class="bf-size">{esc(best['size'])}</div>
               <div><div class="bf-result-eyebrow">Size nên chọn</div>
               <div class="bf-result-title">{esc(label)}</div>
               <div class="bf-result-sub">{esc(sub)}</div></div></div>""")

    # Ô từng size, giữ thứ tự gốc của bảng size
    tiles = []
    for size in order:
        r = next(x for x in res if x["size"] == size)
        s, txt = size_status(r)
        cls = "bf-tile best" if size == best["size"] else "bf-tile"
        tiles.append(f'<div class="{cls}"><div class="bf-tile-size">{esc(size)}</div>'
                     f'<div class="bf-tile-st s-{s}">{txt}</div></div>')
    render('<div class="bf-tiles">' + "".join(tiles) + "</div>")
    partial = [r["size"] for r in ok if r.get("partial")]
    if partial:
        st.caption(f"Size {', '.join(partial)} thiếu một số số đo so với các size khác nên được xếp sau. "
                   "Điền đủ bảng size để so sánh chính xác.")

    # Cảnh báo lệch size giữa các vùng
    conflict = size_conflicts(ok, order, category, best["size"])
    if conflict:
        groups = " · ".join(f"<b>{esc(s)}</b>: {esc(', '.join(label_of(z) for z in zs))}"
                            for s, zs in conflict["groups"].items())
        tips = "".join(f"<li>{esc(t)}</li>" for t in conflict["advice"])
        render(f'<div class="bf-note warn"><b>Các vùng hợp với size khác nhau</b><br>{groups}'
               f'<ul>{tips}</ul></div>')

    # Dáng người chủ yếu ảnh hưởng áo; với quần chỉ đáng nhắc khi đầy bụng (eo quan trọng hơn)
    warn = ref_warnings(personal, category, style) if chart_type == "garment" else []
    if warn:
        txt = ", ".join(f"{label_of(z)} {d:+.1f} cm" for z, d in warn)
        render(f'<div class="bf-note warn"><b>Mẫu chuẩn lệch nhiều so với mức chung</b><br>{esc(txt)}. '
               'Nếu bạn vẫn mặc món mẫu thấy vừa, có thể số đo cơ thể ở vùng này chưa chính xác. Nên đo lại.</div>')

    if shape and (category in TOP_CATS or (category in PANTS_CATS and shape["key"] == "day_bung")):
        render(shape_box(shape))

    bars = "".join(zone_bar(z, d) for z, d in best["detail"].items())
    bars += "".join(hw_bar(m, d) for m, d in best["hw"].items())
    render(f'<div class="bf-group">Chi tiết size {esc(best["size"])}</div>' + bars)

    with st.expander("So sánh tất cả các size"):
        zones = [z for z in CATEGORIES[category]["ease"] if any(z in r["detail"] for r in res)]
        metrics = [m for m in HW_LABEL if any(m in r["hw"] for r in res)]
        rows = []
        for r in res:
            row = {"Size": r["size"], "Điểm lệch": r["score"] if r["n"] else None}
            for z in zones:
                d = r["detail"].get(z)
                row[ZONE_LABEL[z]] = f"{STATUS_ICON[d['status']]} {d['ease']:+.1f}" if d else "—"
            for m in metrics:
                d = r["hw"].get(m)
                row[HW_LABEL[m]] = (f"{STATUS_ICON[d['status']]} {hw_text(d['lo'], d['hi'])}"
                                    if d else "—")
            rows.append(row)
        st.dataframe(pd.DataFrame(rows), hide_index=True)
        st.caption("Số ± là độ dư (cm) = số đo món đồ − số đo cơ thể. Cột chiều cao/cân nặng là khoảng "
                   "của size. Điểm lệch càng thấp càng vừa.")
