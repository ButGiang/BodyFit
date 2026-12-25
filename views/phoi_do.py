import random

import streamlit as st

from core import state
from core.color_ui import color_chip, color_select, palette_chips, set_color, swatch
from core.colors import (DEFAULT_CAT, DEFAULT_COLOR, LAYER_CATS, LAYER_LABEL, LAYERS, OCCASIONS, SKIN,
                         SKIN_QUIZ, flatlay_svg, info, random_outfits, rank_items, score_label,
                         score_outfit, skin_from_quiz, suggest_colors)
from core.config import CATEGORIES
from core.images import img_tag, item_src
from core.style import card, card_title, empty_state, esc, fmt, page_header, render

page_header("Phối đồ", "Chọn màu từng lớp, xem bộ đồ và điểm hài hoà màu sắc. Gợi ý và phối ngẫu nhiên từ tủ đồ.")

ss = st.session_state
skin = state.setting("skin_tone") or None
items = state.items()


def _s(v):
    return v if isinstance(v, str) and v else None


THUMBS = state.images()


def wardrobe():
    """{lớp: [món đã gắn màu]}"""
    pool, no_color = {l: [] for l in LAYERS}, 0
    for r in items.itertuples():
        c1 = _s(getattr(r, "color1", None))
        if not c1:
            no_color += 1
            continue
        d = {"id": int(r.id), "cat": r.category, "c1": c1, "c2": _s(getattr(r, "color2", None)),
             "style": _s(r.style), "img": item_src(int(r.id), getattr(r, "image_url", None), THUMBS),
             "label": " · ".join(x for x in (_s(r.brand), _s(r.name)) if x) or f"Món #{r.id}"}
        for l in LAYERS:
            if r.category in LAYER_CATS[l]:
                pool[l].append(d)
    return pool, no_color


POOL, NO_COLOR = wardrobe()
BY_ID = {d["id"]: d for lst in POOL.values() for d in lst}
MODES = {"mix": "Phối đồ", "suggest": "Gợi ý & ngẫu nhiên", "saved": "Bộ đã lưu", "skin": "Tông da"}
SRC = {"item": "Từ tủ đồ", "color": "Chọn màu", "none": "Không mặc"}
ICON = {"good": "✅", "warn": "⚠️", "info": "💡"}


def load_outfit(layers):
    """Mở một bộ đồ trong trình phối (áp vào ô chọn ở lần chạy sau)."""
    ss["pd_pending"] = layers
    ss["pd_mode_next"] = "mix"


# ---------- áp bộ đồ đang chờ (trước khi tạo widget) ----------
pending = ss.pop("pd_pending", None)
if pending is not None:
    for l in LAYERS:
        it = pending.get(l)
        if not it or not it.get("c1"):
            ss[f"pd_{l}_src"] = "none"
        elif it.get("id") in {d["id"] for d in POOL[l]}:
            ss[f"pd_{l}_src"], ss[f"pd_{l}_item"] = "item", it["id"]
        else:
            ss[f"pd_{l}_src"] = "color"
            ss[f"pd_{l}_cat"] = it.get("cat") if it.get("cat") in LAYER_CATS[l] else DEFAULT_CAT[l]
            set_color(f"pd_{l}_c1", it["c1"])
            set_color(f"pd_{l}_c2", it.get("c2"))
if "pd_mode_next" in ss:
    ss["pd_mode"] = ss.pop("pd_mode_next")
ss.setdefault("pd_mode", "mix")

mode = st.segmented_control("Chế độ", list(MODES), format_func=MODES.get, key="pd_mode",
                            label_visibility="collapsed") or "mix"
if NO_COLOR and mode != "skin":
    st.caption(f"{NO_COLOR} món trong tủ đồ chưa có màu nên chưa dùng được để phối. "
               "Gắn màu ở trang Tủ đồ (có thể lấy màu từ ảnh).")


# ---------- thành phần ----------
def layer_editor(l, prefix="pd", allow_none=True):
    opts = (["item"] if POOL[l] else []) + ["color"] + (["none"] if allow_none else [])
    k = f"{prefix}_{l}_src"
    if ss.get(k) not in opts:
        ss[k] = "none" if (l == "outer" and allow_none) else ("item" if POOL[l] else "color")
    src = st.segmented_control("Nguồn", opts, format_func=SRC.get, key=k, label_visibility="collapsed")
    src = src or opts[-1]
    if src == "none":
        return None
    if src == "item":
        ids = [d["id"] for d in POOL[l]]
        ki = f"{prefix}_{l}_item"
        if ss.get(ki) not in ids:
            ss[ki] = ids[0]
        iid = st.selectbox("Món", ids, key=ki, format_func=lambda i: BY_ID[i]["label"],
                           label_visibility="collapsed")
        d = BY_ID[iid]
        names = " + ".join(info(c)["name"] for c in (d["c1"], d["c2"]) if c)
        pic = img_tag(d["img"], "bf-thumb", d["label"]) if d.get("img") else ""
        render(f'<div class="bf-card-sub">{pic}{swatch(d["c1"], 16)}{swatch(d["c2"], 16)}{esc(names)} · '
               f'{esc(CATEGORIES[d["cat"]]["label"])}</div>')
        return dict(d)
    cats = LAYER_CATS[l]
    kc = f"{prefix}_{l}_cat"
    if ss.get(kc) not in cats:
        ss[kc] = DEFAULT_CAT[l] if DEFAULT_CAT[l] in cats else cats[0]
    cat = st.selectbox("Loại", cats, key=kc, format_func=lambda c: CATEGORIES[c]["label"])
    c1 = color_select("Màu chính", f"{prefix}_{l}_c1", default=DEFAULT_COLOR[l])
    c2 = color_select("Màu phụ (viền, đế, cổ áo…)", f"{prefix}_{l}_c2", allow_none=True)
    return {"cat": cat, "c1": c1, "c2": c2,
            "label": f"{CATEGORIES[cat]['label']} {info(c1)['name'].lower()}"}


def flat(outfit, width=220):
    render(f'<div class="bf-flat">{flatlay_svg(outfit, width)}</div>')


def score_card(res, compact=False):
    lab, kind = score_label(res["score"])
    tone = {"success": "", "warning": "warn", "error": "bad"}[kind]
    render(f"""<div class="bf-result {tone}"><div class="bf-size">{fmt(res['score'])}</div>
               <div><div class="bf-result-eyebrow">Điểm hài hoà / 10</div>
               <div class="bf-result-title">{lab}</div>
               <div class="bf-result-sub">Kiểu phối: {esc(res['scheme'])} · {len(res['groups'])} màu</div>
               </div></div>""")
    if compact:
        return
    bar = "".join(f'<span style="flex:{g["share"]:.3f};background:{g["hex"]}" '
                  f'title="{esc(g["info"]["name"])} {g["share"] * 100:.0f}%"></span>' for g in res["groups"])
    legend = "".join(color_chip(g["hex"], f'<b>{g["share"] * 100:.0f}%</b>') for g in res["groups"])
    render(f'<div class="bf-group">Tỉ lệ màu (mục tiêu 60 – 30 – 10)</div><div class="bf-ratio">{bar}</div>'
           f'<div class="bf-pal">{legend}</div>')
    if res["notes"]:
        render('<div class="bf-group">Nhận xét</div>'
               + "".join(f'<div class="bf-tip {k}">{ICON[k]} {esc(t)}</div>' for k, t in res["notes"]))


def outfit_lines(outfit):
    return "".join(f'<div class="bf-row"><span>{LAYER_LABEL[l]}</span><b>{swatch(outfit[l]["c1"], 12)}'
                   f'{esc(outfit[l].get("label") or info(outfit[l]["c1"])["name"])}</b></div>'
                   for l in LAYERS if outfit.get(l) and outfit[l].get("c1"))


# =====================================================================
if mode == "mix":
    left, right = st.columns([1, 1.15], gap="large")
    outfit = {}
    with left:
        for l in LAYERS:
            with card(f"pd_{l}"):
                card_title(LAYER_LABEL[l])
                it = layer_editor(l)
                if it:
                    outfit[l] = it
            st.write("")
    with right:
        res = score_outfit(outfit, skin)
        with card("pd_view"):
            flat(outfit, 230)
            if res:
                score_card(res)
            else:
                st.info("Chọn ít nhất một món để xem điểm phối màu.")
        if res:
            st.write("")
            with card("pd_save"):
                card_title("Lưu bộ phối")
                with st.form("pd_save_form", clear_on_submit=True):
                    name = st.text_input("Tên bộ", placeholder="vd: Đi làm thứ 2")
                    occ = st.selectbox("Dịp mặc", OCCASIONS)
                    note = st.text_input("Ghi chú", placeholder="tuỳ chọn")
                    if st.form_submit_button("Lưu bộ phối", type="primary", icon=":material/bookmark_add:"):
                        state.save_outfit(name.strip() or f"Bộ {occ.lower()}", occ, note, res["score"], outfit)
                        st.toast("Đã lưu bộ phối", icon=":material/check_circle:")

# =====================================================================
elif mode == "suggest":
    with card("sg_anchor"):
        card_title("Món muốn mặc", "Chọn một món, app gợi ý màu và đồ trong tủ cho các lớp còn lại.")
        ss.setdefault("sg_layer", "bottom")
        a_layer = st.segmented_control("Lớp", LAYERS, format_func=LAYER_LABEL.get, key="sg_layer") or "bottom"
        anchor = layer_editor(a_layer, prefix="sg", allow_none=False)
        with_outer = st.toggle("Gợi ý cả áo khoác", key="sg_outer", value=a_layer == "outer",
                               disabled=a_layer == "outer")

    order = [l for l in ("inner", "bottom", "outer", "shoe")
             if l != a_layer and (l != "outer" or with_outer)]
    best = {a_layer: anchor}
    st.write("")
    cols = st.columns(len(order), gap="medium")
    for col, l in zip(cols, order):
        sug = suggest_colors(best, l, skin, k=6)
        match = [m for m in rank_items(best, l, POOL[l], skin) if m["score"] >= 6][:4]
        with col:
            with card(f"sg_{l}"):
                card_title(LAYER_LABEL[l], "Màu hợp nhất (điểm cả bộ)")
                render('<div class="bf-pal">' + "".join(color_chip(s["hex"], f'<b>{fmt(s["score"])}</b>')
                                                        for s in sug) + "</div>")
                render('<div class="bf-group">Trong tủ đồ của bạn</div>')
                if match:
                    render("".join(f'<div class="bf-row"><span>{swatch(m["item"]["c1"], 12)}'
                                   f'{esc(m["item"]["label"])}</span><b>{fmt(m["score"])}</b></div>'
                                   for m in match))
                else:
                    render('<div class="bf-card-sub">Chưa có món nào hợp (điểm ≥ 6).</div>')
        # chọn cho bộ gợi ý: ưu tiên đồ có sẵn nếu điểm gần bằng màu tốt nhất
        if match and match[0]["score"] >= sug[0]["score"] - 0.5:
            best[l] = match[0]["item"]
        else:
            best[l] = {"cat": DEFAULT_CAT[l], "c1": sug[0]["hex"],
                       "label": f"Gợi ý: {LAYER_LABEL[l].lower()} {sug[0]['name'].lower()}"}

    st.write("")
    with card("sg_best"):
        card_title("Bộ gợi ý", "Món bạn chọn kèm lựa chọn tốt nhất cho từng lớp.")
        a, b = st.columns([1, 1.3], gap="large")
        with a:
            flat(best, 190)
        with b:
            res = score_outfit(best, skin)
            score_card(res, compact=True)
            render(outfit_lines(best))
            st.write("")
            if st.button("Mở trong trình phối để chỉnh", type="primary", icon=":material/tune:", key="sg_open"):
                load_outfit(best)
                st.rerun()

    st.write("")
    with card("sg_random"):
        card_title("Phối ngẫu nhiên từ tủ đồ", "Chọn ngẫu nhiên trong các bộ có điểm cao. Lớp còn thiếu sẽ dùng màu gợi ý.")
        has = sum(len(v) for v in POOL.values())
        if not has:
            render('<div class="bf-card-sub">Gắn màu cho đồ trong Tủ đồ để dùng tính năng này.</div>')
        elif st.button("Phối ngẫu nhiên", icon=":material/casino:", key="sg_rand_btn"):
            ss["sg_rand"] = random_outfits(POOL, skin, n=3, rng=random.Random())
        outs = ss.get("sg_rand") or []
        if outs:
            rc = st.columns(len(outs), gap="medium")
            for i, (c, o) in enumerate(zip(rc, outs)):
                with c:
                    flat(o, 150)
                    r = score_outfit(o, skin)
                    lab, _ = score_label(r["score"])
                    render(f'<div class="bf-card-title">{fmt(r["score"])}/10 · {lab}</div>{outfit_lines(o)}')
                    if st.button("Dùng bộ này", key=f"sg_use_{i}", icon=":material/check:"):
                        load_outfit(o)
                        st.rerun()

# =====================================================================
elif mode == "saved":
    outs = state.outfits()
    if outs.empty:
        with card("sv_empty"):
            empty_state("Chưa có bộ phối nào", "Phối một bộ ở chế độ Phối đồ rồi bấm Lưu bộ phối.", "shirt")
        st.stop()
    occs = [o for o in OCCASIONS if o in set(outs["occasion"].dropna())]
    pick = st.pills("Lọc theo dịp", occs, selection_mode="multi", key="sv_occ")
    view = outs[outs["occasion"].isin(pick)] if pick else outs
    cols = st.columns(3, gap="medium")
    for i, r in enumerate(view.itertuples()):
        layers = state.outfit_layers(int(r.id))
        res = score_outfit(layers, skin)
        with cols[i % 3]:
            with card(f"sv_{r.id}"):
                flat(layers, 150)
                render(f'<div class="bf-item-name">{esc(r.name)}</div>'
                       f'<div class="bf-item-meta">{esc(r.occasion or "")} · {fmt(res["score"]) if res else "—"}/10'
                       f' · lưu {esc(r.created_at)}</div>{outfit_lines(layers)}')
                if _s(r.note):
                    st.caption(r.note)
                b1, b2 = st.columns(2)
                if b1.button("Mở", key=f"sv_open_{r.id}", icon=":material/tune:"):
                    load_outfit(layers)
                    st.rerun()
                if b2.button("Xoá", key=f"sv_del_{r.id}", icon=":material/delete:"):
                    state.delete_outfit(int(r.id))
                    st.rerun()
                linked = [(l, d) for l, d in layers.items() if d.get("id")]
                if linked:
                    with st.expander("Xem độ vừa từng món"):
                        for l, d in linked:
                            if st.button(f"{LAYER_LABEL[l]}: {d.get('label') or ''}", key=f"sv_fit_{r.id}_{l}"):
                                ss["tu_sel"] = int(d["id"])
                                st.switch_page("views/tu_do.py")

# =====================================================================
else:
    left, right = st.columns(2, gap="large")
    with left:
        with card("sk_quiz"):
            card_title("Xác định tông da", "Trả lời 3 câu hỏi, hoặc chọn trực tiếp bên dưới. Tông da chỉ dùng "
                                         "khi bạn lưu lại.")
            answers = []
            for qi, (q, opts) in enumerate(SKIN_QUIZ):
                a = st.radio(q, [o[1] for o in opts], index=None, key=f"sk_q{qi}",
                             format_func=dict((v, k) for k, v in opts).get)
                answers.append(a)
            guess = skin_from_quiz(answers) if all(answers) else None
            if guess:
                st.success(f"Kết quả: **{SKIN[guess]['label']}**. {SKIN[guess]['desc']}")
                if st.button("Lưu tông da này", type="primary", key="sk_save_quiz"):
                    state.set_setting("skin_tone", guess)
                    st.rerun()
            st.divider()
            opts = ["", *SKIN]
            manual = st.selectbox("Hoặc chọn trực tiếp", opts, key="sk_manual",
                                  index=opts.index(skin) if skin in opts else 0,
                                  format_func=lambda k: SKIN[k]["label"] if k else "— Không dùng —")
            if (manual or None) != skin and st.button("Lưu lựa chọn", key="sk_save_manual"):
                state.set_setting("skin_tone", manual)
                st.rerun()
    with right:
        with card("sk_now"):
            if skin in SKIN:
                card_title(f"Đang dùng: {SKIN[skin]['label']}", SKIN[skin]["desc"])
                render('<div class="bf-group">Màu nên mặc gần mặt</div>' + palette_chips(SKIN[skin]["good"]))
                if SKIN[skin]["avoid"]:
                    render('<div class="bf-group">Nên hạn chế ở áo</div>' + palette_chips(SKIN[skin]["avoid"]))
                st.caption("Điểm phối đồ sẽ cộng nhận xét theo tông da cho áo trong và áo khoác.")
            else:
                card_title("Chưa dùng tông da")
                render('<div class="bf-card-sub">Điểm phối đồ hiện chỉ dựa trên màu sắc của bộ đồ. '
                       'Lưu tông da để có thêm gợi ý màu áo hợp với bạn.</div>')
