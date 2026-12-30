import pandas as pd
import streamlit as st

from core import state
from core.body import body_shape, estimate_missing
from core.config import (CATEGORIES, CHART_TYPE_LABEL, RESULT_LABEL, SHOE_CATS, STYLES, ZONE_LABEL,
                         default_style, styles_for)
from core.color_ui import color_chip, color_select, set_color, swatch
from core.colors import dominant_colors, info
from core.fit import (altered_zones, df_to_chart, df_to_hw, evaluate, feedback_prediction, hw_to_rows, looks_like_garment, mm_cells, own_reference,
                      personal_bounds, ref_drift, size_order)
from core.images import clean_url, data_uri, img_tag, item_src, looks_like_page, make_thumb, thumb_bytes
from core.style import card, card_title, empty_state, esc, fmt, icon, page_header, render
from core.ui import hw_text, result_view

page_header("Tủ đồ", "Những món đã kiểm tra. Ghi phản hồi sau khi mặc để lần sau gợi ý chuẩn hơn.")

items = state.items()
if items.empty:
    with card("empty"):
        empty_state("Tủ đồ đang trống", "Kiểm tra một món ở trang Kiểm tra đồ rồi bấm Lưu vào tủ đồ.",
                    "shirt")
        _, c, _ = st.columns([1.4, 1, 1.4])
        with c:
            st.page_link("views/kiem_tra.py", label="Kiểm tra đồ", icon=":material/checkroom:")
    st.stop()

ss = st.session_state
cats = st.pills("Lọc theo loại", list(CATEGORIES), selection_mode="multi",
                format_func=lambda k: CATEGORIES[k]["label"])
view = items[items["category"].isin(cats)] if cats else items
if view.empty:
    st.info("Không có món nào thuộc loại đã chọn.")
    st.stop()

if ss.get("tu_sel") not in set(view["id"].astype(int)):
    ss["tu_sel"] = int(view["id"].iloc[0])
sel = ss["tu_sel"]

FB_VN = {"chat": "chật", "vua": "vừa", "rong": "rộng"}
THUMBS = state.images()
cols = st.columns(3, gap="medium")
for i, r in enumerate(view.itertuples()):
    with cols[i % 3]:
        with card(f"itemsel_{r.id}" if r.id == sel else f"item_{r.id}"):
            fb = "" if pd.isna(r.feedback) else str(r.feedback)
            for k, v in FB_VN.items():
                fb = fb.replace(k, v)
            dots = "".join(swatch(c, 14) for c in (r.color1, r.color2) if isinstance(c, str) and c)
            dots = f'<span class="bf-dots">{dots}</span>' if dots else ""
            if isinstance(getattr(r, "ref_size", None), str) and r.ref_size:
                dots += f'<span class="bf-tag ref">Mẫu chuẩn · {esc(r.ref_size)}</span>'
            src = item_src(int(r.id), getattr(r, "image_url", None), THUMBS)
            pic = (f'<div class="bf-item-img">{img_tag(src, "", r.name or "")}</div>' if src else
                   f'<div class="bf-item-img empty">{icon("shirt", "#C7CDDA", 40)}</div>')
            if r.id == sel:
                dots += '<span class="bf-tag sel">Đang xem</span>'
            render(f"""{pic}<span class="bf-tag cat">{esc(CATEGORIES[r.category]['label'])}</span>{dots}
                       <div class="bf-item-name">{esc(r.name or 'Không tên')}</div>
                       <div class="bf-item-meta">{esc(r.brand or 'Chưa ghi hãng')} · lưu {esc(r.created_at)}<br>
                       Phản hồi: {esc(fb or 'chưa có')}</div>""")
            # nút trong suốt phủ kín thẻ (CSS .st-key-open_*): bấm vào bất kỳ đâu trên thẻ để xem chi tiết
            if st.button(f"Xem chi tiết {r.name or ''}", key=f"open_{r.id}"):
                ss["tu_sel"] = int(r.id)
                st.rerun()

it = state.item(sel)
chart = state.chart(sel)
hw = state.hw(sel)
order = size_order(chart, hw)
st.write("")

with card("detail"):
    meta = [CATEGORIES[it["category"]]["label"]]
    grp_styles = STYLES.get(CATEGORIES[it["category"]]["group"], {})
    style = it.get("style") or default_style(it["category"])
    if style in grp_styles:
        meta.append(grp_styles[style]["label"])
    if it["stretch"]:
        meta.append("vải co giãn")
    card_title(" · ".join(x for x in (it["brand"], it["name"]) if x) or "Món đồ", " · ".join(meta))
    if it.get("color1"):
        render('<div class="bf-pal">' + "".join(color_chip(c) for c in (it["color1"], it.get("color2")) if c)
               + "</div>")
    if it["url"]:
        st.link_button("Mở link sản phẩm", it["url"], icon=":material/open_in_new:")

    # ---------- Sửa thông tin & bảng size ----------
    zones_all = list(CATEGORIES[it["category"]]["ease"])
    tab_df = pd.DataFrame([{"size": s, **{z: chart.get(s, {}).get(z) for z in zones_all}} for s in order],
                          columns=["size", *zones_all])
    bad_mm = mm_cells(tab_df, zones_all)
    if bad_mm:
        st.warning("Bảng size đã lưu có số đo bàn chân trông như ghi theo **mm** ("
                   + ", ".join(f"size {s}: {v:g}" for s, _, v in bad_mm)
                   + "). Mở **Sửa thông tin & bảng size** rồi bấm Lưu, app sẽ tự đổi sang cm.",
                   icon=":material/straighten:")
    if it["chart_type"] == "body" and looks_like_garment(chart, it["category"]):
        st.warning(f"Món này lưu là **{CHART_TYPE_LABEL['body']}**, nhưng số trông như số đo của áo.",
                   icon=":material/report:")
        if st.button(f"Đổi sang {CHART_TYPE_LABEL['garment'].lower()}", key=f"togarment_{sel}"):
            state.update_item(sel, it["brand"], it["name"], it["url"], it["stretch"], "garment", chart,
                              hw=hw, style=it.get("style"))
            ss[f"ev_{sel}"] = ss.get(f"ev_{sel}", 0) + 1
            st.rerun()
    ev = ss.setdefault(f"ev_{sel}", 0)
    with st.expander("Sửa thông tin & bảng size", icon=":material/edit:", expanded=bool(bad_mm)):
        with st.form(f"edit_{sel}_{ev}"):
            e1, e2 = st.columns(2)
            nb = e1.text_input("Hãng", it["brand"] or "")
            nn = e2.text_input("Tên sản phẩm", it["name"] or "")
            nu = st.text_input("Link sản phẩm", it["url"] or "")
            opts = styles_for(it["category"])
            nsty = (st.selectbox("Kiểu dáng", opts, index=opts.index(style) if style in opts else 0,
                                 format_func=lambda s: grp_styles[s]["label"]) if opts else None)
            e3, e4 = st.columns(2)
            types = ["garment", "body"]
            nct = e3.radio("Bảng ghi", types, index=types.index(it["chart_type"]), format_func=CHART_TYPE_LABEL.get)
            nstr = e4.checkbox("Vải co giãn", value=bool(it["stretch"]))
            cfg = {"size": st.column_config.TextColumn("Size", required=True)}
            cfg.update({z: st.column_config.NumberColumn(f"{ZONE_LABEL[z]} (cm)", min_value=0.0, step=0.1,
                                                         format="%.1f") for z in zones_all})
            ed = st.data_editor(tab_df, num_rows="dynamic", hide_index=True, column_config=cfg,
                                column_order=["size", *zones_all], key=f"edtab_{sel}_{ev}")
            ed_hw = None
            if it["category"] not in SHOE_CATS or hw:
                st.caption("Theo chiều cao & cân nặng (để trống nếu không có; 'đến 70 kg' thì chỉ điền ô Đến):")
                hw_cols = ["size", "h_min", "h_max", "w_min", "w_max"]
                num = lambda t, s_: st.column_config.NumberColumn(t, min_value=0.0, step=s_, format="%.1f")
                ed_hw = st.data_editor(pd.DataFrame(hw_to_rows(hw), columns=hw_cols), num_rows="dynamic",
                                       hide_index=True, column_order=hw_cols, key=f"edhw_{sel}_{ev}",
                                       column_config={"size": st.column_config.TextColumn("Size", required=True),
                                                      "h_min": num("Cao từ (cm)", 1.0), "h_max": num("Cao đến (cm)", 1.0),
                                                      "w_min": num("Nặng từ (kg)", .5), "w_max": num("Nặng đến (kg)", .5)})
            if st.form_submit_button("Lưu thay đổi", type="primary", icon=":material/save:"):
                new_chart = df_to_chart(ed, zones_all)
                new_hw = df_to_hw(ed_hw) if ed_hw is not None else {}
                if not (nb.strip() or nn.strip()):
                    st.error("Nhập hãng hoặc tên sản phẩm.")
                elif not new_chart and not new_hw:
                    st.error("Bảng size đang trống. Nhập ít nhất một size có số đo.")
                else:
                    state.update_item(sel, nb.strip(), nn.strip(), nu.strip(), nstr, nct, new_chart,
                                      hw=new_hw, style=nsty)
                    ss[f"ev_{sel}"] = ev + 1
                    st.toast("Đã lưu thay đổi", icon=":material/check_circle:")
                    st.rerun()

    left, right = st.columns([1.3, 1], gap="large")
    body = state.latest_body()
    weight = state.latest_weight()
    full, est = None, {}
    if body or weight:
        zones_cat = CATEGORIES[it["category"]]["ease"]
        full, est = estimate_missing(body, weight)
        est = {z: v for z, v in est.items() if z in zones_cat}
        full = {z: v for z, v in full.items() if z in body or z in est or z == "height"}
    off, _ = state.brand_offset(it["brand"] or "", it["category"])
    personal = personal_raw = None         # personal_raw: theo số gốc trên bảng size, để ghi dự đoán khi phản hồi
    fit_chart, fit_hw = chart, hw
    if full:
        own = own_reference(state.refs(), sel, full, chart, est)
        if own:                            # đã mặc thấy vừa: chấm theo chính món này, không cần chỉnh theo hãng
            personal, fit_chart = own
            personal_raw, fit_hw, off = personal, {}, 0.0
        else:
            personal, personal_raw = (personal_bounds(state.refs(), full, it["category"], style, adjust=a,
                                                      estimated=est)
                                      for a in (True, False))
            if not personal["bounds"]:
                personal = personal_raw = None
    with left:
        if full is not None:
            result_view(full, fit_chart, it["category"], it["chart_type"], bool(it["stretch"]), off,
                        key=f"tu_{sel}", hw=fit_hw, weight=weight, estimated=frozenset(est),
                        shape=body_shape(body), style=style, personal=personal)
        else:
            st.info("Nhập số đo ở trang Số đo cơ thể để xem độ vừa.")

        render('<div class="bf-group">Phản hồi sau khi mặc</div>')
        with st.form(f"fb_{sel}", clear_on_submit=True):
            size = st.selectbox("Size đã mua", order)
            result = st.radio("Thực tế mặc", ["chat", "vua", "rong"], index=1, horizontal=True,
                              format_func=RESULT_LABEL.get)
            note = st.text_input("Ghi chú")
            altered = it["category"] not in SHOE_CATS and st.checkbox(
                "Đã bóp hoặc nới trước khi mặc (không tính lên gấu)",
                help="Đồ đã sửa thì app không dùng phản hồi này để hiệu chỉnh theo hãng.")
            if st.form_submit_button("Lưu phản hồi", type="primary"):
                predicted = predicted_circ = None
                if full is not None:   # dự đoán trên bảng size gốc, chưa hiệu chỉnh theo hãng
                    res = evaluate(full, fit_chart, it["category"], "vua", bool(it["stretch"]), it["chart_type"],
                                   0.0, hw=fit_hw, weight=weight, estimated=frozenset(est),
                                   shape=body_shape(body), style=style, personal=personal_raw)
                    mine = next((r for r in res if r["size"] == size), None)
                    predicted, predicted_circ = feedback_prediction(mine, it["category"], result)
                state.add_feedback(sel, size, result, note, predicted=predicted, predicted_circ=predicted_circ,
                                   altered=altered)
                st.rerun()

        fb = state.feedback(sel)
        if not fb.empty:
            st.dataframe(fb.assign(result=fb["result"].map(RESULT_LABEL),
                                   predicted=fb["predicted"].map(RESULT_LABEL).fillna("—"),
                                   altered=fb["altered"].map(lambda v: "Có" if v else "")).rename(columns={
                "created_at": "Ngày", "size": "Size", "predicted": "App dự đoán", "result": "Thực tế",
                "altered": "Đã bóp / nới",
                "note": "Ghi chú"})
                .drop(columns="id"), hide_index=True)
            with st.expander("Xoá phản hồi", icon=":material/delete:"):
                labels = {int(r.id): f"{r.created_at} · size {r.size} · {RESULT_LABEL[r.result].lower()}"
                                     + (f" · {r.note}" if isinstance(r.note, str) and r.note else "") for r in fb.itertuples()}
                fid = st.selectbox("Phản hồi", list(labels), format_func=labels.get, key=f"fbdel_{sel}")
                if st.button("Xoá phản hồi", key=f"fbdelbtn_{sel}"):
                    state.delete_feedback(fid)
                    st.rerun()


        # ---------- Mẫu chuẩn ----------
        render('<div class="bf-group">Mẫu chuẩn</div>')
        cur = it.get("ref_size")
        if it["chart_type"] != "garment" or not chart:
            st.caption("Chỉ dùng được với món có bảng số đo thực của sản phẩm.")
        elif cur and cur in chart:
            sty_lbl = grp_styles.get(style, {}).get("label", "")
            st.success(f"Đang là mẫu chuẩn (size {cur}). Món {CATEGORIES[it['category']]['label'].lower()}"
                       f"{' · ' + sty_lbl if sty_lbl else ''} khác sẽ được so với món này.", icon=":material/verified:")
            me = next(r for r in state.refs() if r["id"] == sel)
            if full:
                render('<div class="bf-taglist">' + "".join(
                    f'<span class="bf-tag {"sua" if z in me["altered"] else "cat"}">{esc(ZONE_LABEL[z])} '
                    f'{v - full[z]:+.1f} cm{" · đã sửa" if z in me["altered"] else ""}</span>'
                    for z, v in me["values"].items() if full.get(z)) + "</div>")
                st.caption("Độ dư của món mẫu = số đo món − số đo cơ thể hiện tại.")
            drift = ref_drift(me, body)
            if drift:
                st.warning("Số đo của bạn đã đổi từ lúc xác nhận món này vừa: "
                           + ", ".join(f"{ZONE_LABEL[z].lower()} {fmt(a)} → {fmt(b)} cm" for z, a, b in drift)
                           + ". Nếu giờ mặc vẫn vừa thì bấm nút dưới để cập nhật.")
                if st.button("Vẫn mặc vừa", key=f"okref_{sel}", icon=":material/check:"):
                    state.confirm_ref(sel)
                    st.rerun()
            with st.expander("Số đo sau khi sửa đồ", icon=":material/content_cut:", expanded=bool(me["altered"])):
                with st.form(f"alt_{sel}_{cur}", border=False):
                    cells = st.columns(2)
                    new = {z: cells[i % 2].number_input(f"{ZONE_LABEL[z]} (cm)", min_value=0.0, step=0.5,
                                                        value=float(v), format="%.1f", key=f"alt_{sel}_{cur}_{z}")
                           for i, (z, v) in enumerate(me["values"].items())}
                    if st.form_submit_button("Lưu số đo sau khi sửa", icon=":material/save:"):
                        state.set_ref_altered(sel, altered_zones(chart[cur], new, me["values"]))
                        for z in new:                      # nạp lại ô nhập theo số vừa lưu
                            ss.pop(f"alt_{sel}_{cur}_{z}", None)
                        st.rerun()
            if st.button("Bỏ mẫu chuẩn", key=f"unref_{sel}", icon=":material/remove_done:"):
                state.set_ref(sel, None)
                st.rerun()
        else:
            st.caption("Món này bạn đang mặc thấy vừa? Đặt làm mẫu chuẩn để app so các món cùng loại, cùng kiểu dáng "
                       "với nó thay vì dùng mức chung.")
            fbv = state.feedback(sel)
            vua = [s for s, r in zip(fbv["size"], fbv["result"]) if r == "vua" and s in chart] if not fbv.empty else []
            opts = list(chart)
            ma, mb = st.columns([1, 1.3], vertical_alignment="bottom")
            rs = ma.selectbox("Size mặc vừa", opts, index=opts.index(vua[0]) if vua else 0, key=f"refsz_{sel}")
            if mb.button("Đặt làm mẫu chuẩn", key=f"setref_{sel}", icon=":material/verified:"):
                state.set_ref(sel, rs)
                st.rerun()

    with right:
        saved_thumb = THUMBS.get(sel)
        src = item_src(sel, it.get("image_url"), THUMBS)
        if src:
            render(f'<div class="bf-detail-img">{img_tag(src, "", it.get("name") or "")}</div>')
        zones = [z for z in CATEGORIES[it["category"]]["ease"] if any(z in v for v in chart.values())]
        if chart:
            render('<div class="bf-group">Bảng size (cm)</div>')
            st.dataframe(pd.DataFrame([{"Size": s, **{ZONE_LABEL[z]: v.get(z) for z in zones}}
                                       for s, v in chart.items()]), hide_index=True)
        if hw:
            render('<div class="bf-group">Theo chiều cao & cân nặng</div>')
            rng = lambda r, m: hw_text(*r[m]) if m in r else "—"
            st.dataframe(pd.DataFrame([{"Size": s, "Chiều cao (cm)": rng(r, "height"),
                                        "Cân nặng (kg)": rng(r, "weight")} for s, r in hw.items()]),
                         hide_index=True)

        # ---------- Ảnh sản phẩm ----------
        with st.expander("Đổi ảnh sản phẩm" if src else "Thêm ảnh sản phẩm", icon=":material/image:",
                         expanded=not src):
            iv = ss.setdefault(f"iv_{sel}", 0)
            with st.form(f"img_{sel}_{iv}"):
                nurl = st.text_input("Link ảnh", it.get("image_url") or "", placeholder="https://…/anh.jpg",
                                     help="Chuột phải vào ảnh sản phẩm → 'Sao chép địa chỉ hình ảnh'.")
                nup = st.file_uploader("Hoặc tải ảnh lên",
                                       type=["png", "jpg", "jpeg", "webp"])
                fa, fb_ = st.columns(2)
                save_img = fa.form_submit_button("Lưu ảnh", icon=":material/image:")
                del_img = fb_.form_submit_button("Xoá ảnh", icon=":material/hide_image:",
                                                 disabled=not (saved_thumb or it.get("image_url")))
            if save_img:
                u = clean_url(nurl)
                if nurl.strip() and not u:
                    st.error("Link ảnh phải bắt đầu bằng http:// hoặc https://")
                else:
                    try:
                        if nup is not None:
                            state.set_item_image(sel, make_thumb(nup.getvalue()))
                        state.set_image_url(sel, u)
                    except Exception as e:
                        st.error(f"Không đọc được ảnh: {e}")
                    else:
                        if u and looks_like_page(u) and nup is None and not saved_thumb:
                            st.toast("Đã lưu link. Nếu ảnh không hiện, hãy dùng link của chính tấm ảnh.")
                        ss[f"iv_{sel}"] = iv + 1
                        st.rerun()
            if del_img:
                state.set_item_image(sel, None)
                state.set_image_url(sel, None)
                ss[f"iv_{sel}"] = iv + 1
                st.rerun()

        # ---------- Màu sắc ----------
        render('<div class="bf-group">Màu sắc</div>')
        kc1, kc2 = f"tu_c1_{sel}", f"tu_c2_{sel}"
        pend = ss.pop(f"tu_cpend_{sel}", None)       # màu lấy từ ảnh, áp trước khi tạo ô chọn
        if pend:
            set_color(pend[0], pend[1])
        c1 = color_select("Màu chính", kc1, default=it.get("color1"), allow_none=True)
        c2 = color_select("Màu phụ (viền, đế, cổ áo…)", kc2, default=it.get("color2"), allow_none=True)
        with st.expander("Lấy màu từ ảnh sản phẩm", icon=":material/colorize:"):
            up = st.file_uploader("Ảnh sản phẩm", type=["png", "jpg", "jpeg", "webp"], key=f"tu_img_{sel}",
                                  label_visibility="collapsed")
            img_src = up.getvalue() if up is not None else thumb_bytes(saved_thumb)
            if up is None and saved_thumb:
                st.caption("Đang dùng ảnh sản phẩm đã lưu. Tải ảnh khác lên nếu muốn.")
            if img_src is not None:
                if up is not None:
                    st.image(up, width=180)
                try:
                    found = dominant_colors(img_src, 3)
                except Exception as e:
                    found = []
                    st.error(f"Không đọc được ảnh: {e}")
                if not found:
                    st.caption("Không tìm được màu nào ngoài màu nền. Thử ảnh chụp gần sản phẩm hơn.")
                for j, d in enumerate(found):
                    a, b, cc = st.columns([3, 1.2, 1.2], vertical_alignment="center")
                    a.markdown(color_chip(d["hex"], f'<b>{d["share"] * 100:.0f}%</b>'), unsafe_allow_html=True)
                    if b.button("Màu chính", key=f"tu_pick1_{sel}_{j}"):
                        ss[f"tu_cpend_{sel}"] = (kc1, d["hex"])
                        st.rerun()
                    if cc.button("Màu phụ", key=f"tu_pick2_{sel}_{j}"):
                        ss[f"tu_cpend_{sel}"] = (kc2, d["hex"])
                        st.rerun()
                st.caption("App bỏ qua màu nền ở viền ảnh. Ảnh chụp sản phẩm trên nền trơn cho kết quả tốt nhất.")
        if (c1 or None) != (it.get("color1") or None) or (c2 or None) != (it.get("color2") or None):
            if st.button("Lưu màu", type="primary", key=f"tu_savec_{sel}", icon=":material/palette:"):
                state.set_item_colors(sel, c1, c2 if c1 else None)
                st.toast("Đã lưu màu")
                st.rerun()

        with st.expander("Xoá món này"):
            sure = st.checkbox("Tôi chắc chắn muốn xoá", key=f"sure_{sel}")
            if st.button("Xoá", disabled=not sure, key=f"del_{sel}", icon=":material/delete:"):
                state.delete_item(sel)
                ss.pop("tu_sel", None)
                st.rerun()
