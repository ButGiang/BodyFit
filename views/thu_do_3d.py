import streamlit as st

from core import state
from core.body import estimate_missing
from core.config import (CATEGORIES, COLORS, DEFAULT_COLOR, GROUP_LABEL, RESULT_LABEL, STYLES,
                         ZONE_LABEL, default_style, styles_for)
from core.fit import evaluate
from core.mannequin import build_figure, ease_map
from core.style import card, card_title, esc, fmt, page_header, render

page_header("Thử đồ 3D", "Ma-nơ-canh dựng theo số đo của bạn. Chọn loại đồ, kiểu dáng và size để xem dáng mặc.")

body = state.latest_body()
weight = state.latest_weight()
h = body.get("height")
if not h:
    st.warning("Cần có chiều cao ở trang Số đo để dựng ma-nơ-canh.")
    st.page_link("views/so_do.py", label="Đi tới Số đo", icon=":material/straighten:")
    st.stop()

w_eff = weight or 22 * (h / 100) ** 2          # chưa có cân nặng → giả định BMI 22
full, est = estimate_missing(body, w_eff)
if est:
    st.caption("Ma-nơ-canh dùng số ước lượng cho: " + ", ".join(ZONE_LABEL[z] for z in est)
               + ". Đo thật các vùng này để dáng chính xác hơn.")

ss = st.session_state
items = state.items()
SRC = {"style": "Kiểu mẫu", "item": "Từ tủ đồ", "none": "Không mặc"}


def picker(group):
    """Chọn một món (kiểu mẫu hoặc từ tủ đồ). Trả về dict cho ma-nơ-canh, hoặc None."""
    cats = [k for k, v in CATEGORIES.items() if v["group"] == group]
    mine = items[items["category"].isin(cats)] if not items.empty else items
    opts = ["style", "item", "none"] if not mine.empty else ["style", "none"]
    src = st.segmented_control("Nguồn", opts, default="style", key=f"3d_{group}_src",
                               format_func=SRC.get, label_visibility="collapsed") or "style"
    if src == "none":
        return None

    garment, chart_type, stretch, size, title = None, "garment", False, None, None
    if src == "item":
        labels = {int(r.id): (" · ".join(x for x in (r.brand, r.name) if isinstance(x, str) and x)
                              or f"Món #{r.id}") for r in mine.itertuples()}
        iid = st.selectbox("Món đồ", list(labels), format_func=labels.get, key=f"3d_{group}_item")
        it, chart = state.item(iid), state.chart(iid)
        cat, chart_type, stretch = it["category"], it["chart_type"], bool(it["stretch"])
        title = labels[iid]
        style0 = it.get("style") or default_style(cat)
        if chart:
            ranked = [r for r in evaluate(full, chart, cat, stretch=stretch, chart_type=chart_type,
                                          style=style0) if r["n"]]
            best = ranked[0]["size"] if ranked else list(chart)[0]
            size = st.segmented_control("Size", list(chart), default=best, key=f"3d_{group}_size_{iid}") or best
            garment = chart[size]
            st.caption(f"Size nên chọn theo số đo: **{best}**. Bấm size khác để so dáng.")
        else:
            st.caption("Món này chỉ có bảng chiều cao/cân nặng, ma-nơ-canh dùng độ dư mặc định của kiểu dáng.")
    else:
        cat = st.selectbox("Loại", cats, format_func=lambda k: CATEGORIES[k]["label"], key=f"3d_{group}_cat")
        style0 = default_style(cat)

    options = styles_for(cat)
    key_style = f"3d_{group}_style_{cat}_{src}"
    ss.setdefault(key_style, style0 if style0 in options else options[0])
    sty = STYLES[group]
    style = st.selectbox("Kiểu dáng", options, key=key_style, format_func=lambda s: sty[s]["label"])
    st.caption(sty[style]["desc"])
    names = list(COLORS)
    c0 = DEFAULT_COLOR.get(cat, DEFAULT_COLOR[group])
    color = st.selectbox("Màu", names, index=names.index(c0), key=f"3d_{group}_color_{cat}")
    ez = ease_map(cat, style, full, garment, chart_type, stretch)
    label = title or CATEGORIES[cat]["label"]
    return {"cat": cat, "style": style, "ez": ez, "color": COLORS[color], "size": size,
            "label": f"{label}{' · ' + size if size else ''}", "measured": garment is not None}


left, right = st.columns([1, 1.7], gap="large")
with left:
    with card("p_top"):
        card_title("Áo")
        top = picker("top")
    st.write("")
    with card("p_bot"):
        card_title("Quần")
        bottom = picker("bottom")
    st.write("")
    with card("p_view"):
        card_title("Hiển thị")
        view = st.segmented_control("Góc nhìn", ["front", "34", "side", "back"], default="front",
                                    format_func={"front": "Trước", "34": "Chéo", "side": "Nghiêng",
                                                 "back": "Sau"}.get, key="3d_view") or "front"
        show_fit = st.toggle("Tô màu theo độ vừa", key="3d_fit",
                             help="Xanh: vừa · Đỏ: chật · Vàng: rộng. Có ý nghĩa nhất với món từ tủ đồ "
                                  "(có số đo thật); kiểu mẫu luôn hiện vừa.")
        see = st.toggle("Xem xuyên quần áo", key="3d_see")
        compare = st.toggle("So sánh với kiểu dáng khác", key="3d_cmp")
        outfits, labels = [(top, bottom)], ["Đang chọn"]
        if compare:
            c1, c2 = st.columns(2)
            top_b, bot_b = top, bottom
            if top:
                o = styles_for(top["cat"])
                s = c1.selectbox("Kiểu áo B", o, index=min(len(o) - 1, o.index(top["style"]) + 1)
                                 if top["style"] in o else 0, key="3d_top_b",
                                 format_func=lambda s: STYLES["top"][s]["label"])
                top_b = dict(top, style=s, ez=ease_map(top["cat"], s, full))
            if bottom:
                o = styles_for(bottom["cat"])
                s = c2.selectbox("Kiểu quần B", o, index=min(len(o) - 1, o.index(bottom["style"]) + 1)
                                 if bottom["style"] in o else 0, key="3d_bot_b",
                                 format_func=lambda s: STYLES["bottom"][s]["label"])
                bot_b = dict(bottom, style=s, ez=ease_map(bottom["cat"], s, full))
            outfits.append((top_b, bot_b))
            labels = ["A", "B"]
            st.caption("Bộ B dùng độ dư mặc định của kiểu dáng (không theo số đo món đồ).")

with right:
    with card("canvas"):
        fig = build_figure(full, outfits, show_fit=show_fit, see_through=see, view=view,
                           labels=labels if compare else None, height=760)
        st.plotly_chart(fig, use_container_width=True, key="3d_fig",
                        config={"displaylogo": False, "scrollZoom": True,
                                "modeBarButtonsToRemove": ["toImage", "resetCameraLastSave3d"]})
        render('<div class="bf-legend"><span><i style="background:#10B981"></i>Vừa</span>'
               '<span><i style="background:#DC2626"></i>Chật</span>'
               '<span><i style="background:#D97706"></i>Rộng</span>'
               '<span class="bf-legend-tip">Kéo để xoay · cuộn để phóng to</span></div>')

    # Tóm tắt độ vừa
    rows = []
    for g in (top, bottom):
        if not g:
            continue
        tags = []
        for z, (e, f) in g["ez"].items():
            s = "vua" if f == 0 else "chat" if f < 0 else "rong"
            tags.append(f'<span class="bf-tag {s}">{esc(ZONE_LABEL[z])} {e:+.1f}</span>')
        src = "theo số đo món đồ" if g["measured"] else "độ dư mặc định của kiểu dáng"
        grp = CATEGORIES[g["cat"]]["group"]
        rows.append(f'<div class="bf-zone"><div class="bf-zone-head"><span>{esc(g["label"])}'
                    f' · {esc(STYLES[grp][g["style"]]["label"])}</span></div>'
                    f'<div class="bf-card-sub">Độ dư (cm), {src}</div>'
                    f'<div class="bf-taglist">{"".join(tags)}</div></div>')
    if rows:
        st.write("")
        with card("fit3d"):
            card_title("Độ dư từng vùng", "Số đo món đồ trừ số đo cơ thể. Dùng để dựng lớp quần áo.")
            render("".join(rows))

st.caption("Đây là hình minh hoạ độ rộng / hẹp theo số đo, không mô phỏng chất liệu hay nếp vải. "
           "Các vùng chưa đo dùng số ước lượng.")
