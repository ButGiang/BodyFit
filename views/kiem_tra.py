import pandas as pd
import streamlit as st

from core import state
from core.body import body_shape, estimate_missing
from core.config import (CATEGORIES, CHART_TYPE_LABEL, DEFAULT_CLOTHES_SIZES, DEFAULT_SIZES,
                         GROUP_LABEL, SHOE_CATS, STYLES, ZONE_KIND, ZONE_LABEL, default_style,
                         styles_for)
from core.color_ui import color_select
from core.fit import df_to_chart, df_to_hw, looks_like_garment, mm_cells, personal_bounds, rows_to_wide
from core.images import clean_url, img_tag, looks_like_page, make_thumb
from core.style import card, fmt, page_header, render, step
from core.ui import result_view

page_header("Kiểm tra đồ", "Nhập hoặc scan bảng size, BodyFit cho biết size nào vừa với bạn nhất.")

body = state.latest_body()
weight = state.latest_weight()
if not body and not weight:
    st.warning("Bạn chưa có số đo cơ thể. Hãy nhập ở trang Số đo trước.")
    st.page_link("views/so_do.py", label="Đi tới Số đo", icon=":material/straighten:")
    st.stop()

ss = st.session_state
HW_COLS = ["size", "h_min", "h_max", "w_min", "w_max"]

# ---------- Bước 1: món đồ ----------
with card("step1"):
    step(1, "Món đồ", "Chọn loại đồ và ghi hãng để app tự hiệu chỉnh theo phản hồi trước đây.")
    grp = st.segmented_control("Nhóm", list(GROUP_LABEL), default="top", key="kt_grp",
                               format_func=GROUP_LABEL.get) or "top"
    cats = [k for k, v in CATEGORIES.items() if v["group"] == grp]
    cat = st.pills("Loại đồ", cats, default=cats[0], key=f"kt_cat_{grp}",
                   format_func=lambda k: CATEGORIES[k]["label"]) or cats[0]
    zones = list(CATEGORIES[cat]["ease"])
    K = lambda name: f"{name}_{cat}"         # key widget riêng cho từng loại đồ
    sizes0 = DEFAULT_SIZES.get(cat, DEFAULT_CLOTHES_SIZES)

    ss.setdefault(K("df"), pd.DataFrame({"size": sizes0, **{z: pd.Series([float("nan")] * len(sizes0))
                                                            for z in zones}}))
    ss.setdefault(K("hwdf"), pd.DataFrame({"size": sizes0, **{c: pd.Series([float("nan")] * len(sizes0))
                                                              for c in HW_COLS[1:]}}))
    ss.setdefault(K("ver"), 0)
    ss.setdefault(K("type"), "body" if cat in SHOE_CATS else "garment")

    # Áp kết quả scan TRƯỚC khi tạo widget (Streamlit không cho sửa state của widget đã tạo)
    pending = ss.pop(K("pending"), None)
    if pending:
        ss[K("unit")] = pending["unit"]
        ss[K("flat")] = pending["flat"]
        ss[K("type")] = pending["chart_type"]
        if pending["brand"] and not ss.get(K("brand")):
            ss[K("brand")] = pending["brand"]
        if pending.get("fit") in styles_for(cat):
            ss[K("style")] = pending["fit"]

    c1, c2 = st.columns(2)
    brand = c1.text_input("Hãng", key=K("brand"))
    name = c2.text_input("Tên sản phẩm", key=K("name"))
    url = st.text_input("Link sản phẩm (tuỳ chọn)", key=K("url"), placeholder="https://…")

    with st.expander("Ảnh sản phẩm (tuỳ chọn)", icon=":material/image:"):
        img_url_in = st.text_input("Link ảnh", key=K("imgurl"), placeholder="https://…/anh.jpg",
                                   help="Chuột phải vào ảnh sản phẩm → 'Sao chép địa chỉ hình ảnh'. "
                                        "Không tốn dung lượng, nhưng ảnh có thể mất nếu shop xoá.")
        img_file = st.file_uploader("Hoặc tải ảnh lên", type=["png", "jpg", "jpeg", "webp"],
                                    key=K("imgup"), help="Ảnh được nén còn khoảng 20–60 KB trước khi lưu.")
        img_url = clean_url(img_url_in)
        if img_url_in.strip() and not img_url:
            st.error("Link ảnh phải bắt đầu bằng http:// hoặc https://")
        elif img_url and looks_like_page(img_url) and not img_file:
            st.caption("Link này có vẻ là trang sản phẩm chứ không phải link ảnh. Nếu ảnh không hiện, "
                       "hãy chuột phải vào ảnh → 'Sao chép địa chỉ hình ảnh'.")
        if img_file is not None:
            st.image(img_file, width=200)
        elif img_url:
            render(f'<div class="bf-detail-img">{img_tag(img_url, "", name or "")}</div>')

    style = None
    options = styles_for(cat)
    if options:
        ss.setdefault(K("style"), default_style(cat))
        sty_grp = STYLES[CATEGORIES[cat]["group"]]
        style = st.selectbox("Kiểu dáng", options, key=K("style"),
                             format_func=lambda s: sty_grp[s]["label"],
                             help="Kiểu dáng thay đổi khoảng độ dư được coi là vừa. Ví dụ áo oversize "
                                  "rộng hơn người 14–22 cm ở ngực vẫn là đúng dáng.")
        st.caption(sty_grp[style]["desc"])

    with st.expander("Màu sắc", icon=":material/palette:"):
        color1 = color_select("Màu chính", K("c1"), allow_none=True)
        color2 = color_select("Màu phụ (viền, đế, cổ áo…)", K("c2"), allow_none=True) if color1 else None
        st.caption("Màu được lưu cùng món đồ khi bấm Lưu vào tủ đồ. Có thể gắn hoặc sửa sau ở trang Tủ đồ, "
                   "kể cả lấy màu từ ảnh.")

    use_est = st.toggle("Ước lượng các vùng chưa đo từ tỉ lệ cơ thể", value=True, key="kt_est",
                        help="Dựa trên chiều cao, cân nặng và các vùng đã đo (tỉ lệ nam giới). "
                             "Vùng ước lượng chỉ tính nửa trọng số khi chấm điểm.")
    full, est = estimate_missing(body, weight) if use_est else (dict(body), {})
    est = {z: v for z, v in est.items() if z in zones}
    full = {z: v for z, v in full.items() if z in body or z in est or z == "height"}
    if est:
        st.caption("Ước lượng: " + " · ".join(f"{ZONE_LABEL[z]} ≈ {fmt(v)} cm" for z, v in est.items())
                   + ". Đo thật sẽ chính xác hơn.")
    personal = personal_bounds(state.refs(), full, cat, style, estimated=est)
    if personal["bounds"]:
        names = ", ".join(f"{r['label']} (size {r['size']})" for r in personal["refs"])
        use_ref = st.toggle(f"So với mẫu chuẩn của bạn ({len(personal['refs'])} món)", value=True, key=K("useref"),
                            help="Thay khoảng độ dư chung bằng độ dư của món bạn đang mặc vừa, cùng loại đồ và "
                                 "cùng kiểu dáng (lệch ±2 cm ở số đo vòng, ±1,5 cm ở số đo dài vẫn là vừa).")
        st.caption("Mẫu chuẩn: " + names)
        if not use_ref:
            personal = None
    else:
        personal = None

    missing = [ZONE_LABEL[z] for z in zones if not full.get(z)]
    if missing:
        st.caption("Chưa có số đo: " + ", ".join(missing) + ". Các vùng này sẽ được bỏ qua.")

st.write("")

# ---------- Bước 2: bảng size ----------
with card("step2"):
    step(2, "Bảng size", "Nhập tay hoặc chụp ảnh bảng size để AI đọc. Có thể sửa lại sau khi scan.")

    with st.expander("Scan bảng size từ ảnh bằng AI", icon=":material/photo_camera:"):
        key_ok = bool(state.api_key())
        if not key_ok:
            st.warning("Chưa có khoá Gemini. Xem hướng dẫn ở trang **Dữ liệu & cài đặt**.")
        src = st.segmented_control("Nguồn ảnh", ["upload", "camera"], default="upload", key=K("src"),
                                   format_func={"upload": "Tải ảnh lên", "camera": "Camera"}.get) or "upload"
        img = (st.file_uploader("Ảnh bảng size", type=["png", "jpg", "jpeg", "webp"], key=K("up"),
                                help="Trên điện thoại, nút này cũng cho chọn 'Chụp ảnh'.")
               if src == "upload" else st.camera_input("Chụp bảng size", key=K("cam")))
        if img is not None:
            st.image(img, width=420)
            if st.button("Đọc bảng size", type="primary", disabled=not key_ok, key=K("scan"),
                         icon=":material/auto_awesome:"):
                try:
                    res = state.scan(img.getvalue(), tuple(zones))
                except Exception as e:
                    st.error(f"Không đọc được ảnh: {e}")
                else:
                    if not res["rows"] and not res.get("hw"):
                        st.warning("Không tìm thấy cột nào khớp với loại đồ này. "
                                   "Thử ảnh rõ hơn hoặc chọn đúng loại đồ.")
                    else:
                        wide = rows_to_wide(res["rows"], zones)
                        if wide:
                            ss[K("df")] = pd.DataFrame(wide, columns=["size", *zones])
                        if res.get("hw"):
                            ss[K("hwdf")] = pd.DataFrame(res["hw"], columns=HW_COLS)
                        ss[K("ver")] += 1
                        ss[K("pending")] = res
                        st.rerun()

    tab_m, tab_hw = st.tabs(["Số đo sản phẩm / cơ thể", "Theo chiều cao & cân nặng"])

    with tab_m:
        o1, o2, o3 = st.columns(3)
        chart_type = o1.radio("Bảng ghi", ["garment", "body"], format_func=CHART_TYPE_LABEL.get,
                              key=K("type"),
                              help="Sản phẩm: số đo của chính món đồ (vd 'ngực áo 100 cm'). "
                                   "Cơ thể: bảng ghi người có số đo bao nhiêu thì mặc vừa.")
        unit = o2.radio("Đơn vị", ["cm", "inch"], horizontal=True, key=K("unit"))
        stretch = o2.checkbox("Vải co giãn", key=K("stretch"))
        has_circ = any(ZONE_KIND[z] == "circ" for z in zones)
        flat = o3.checkbox("Số đo nửa vòng (đo phẳng)", key=K("flat"),
                           disabled=not (has_circ and chart_type == "garment"),
                           help="Nhiều shop ghi 'ngang ngực 50 cm' tức là nửa vòng. Chọn để tự nhân 2.")
        insole = o3.checkbox("Ghi chiều dài lót giày", key=K("insole"), disabled=cat not in SHOE_CATS,
                             help="Nếu bảng ghi chiều dài lót giày (insole), app trừ 1 cm để ra chiều dài chân.")
        flat = flat and has_circ and chart_type == "garment"
        insole = insole and cat in SHOE_CATS

        col_cfg = {"size": st.column_config.TextColumn("Size", required=True)}
        col_cfg.update({z: st.column_config.NumberColumn(f"{ZONE_LABEL[z]} ({unit})", min_value=0.0,
                                                         step=0.1, format="%.1f") for z in zones})
        edited = st.data_editor(ss[K("df")], key=f"{K('ed')}_{ss[K('ver')]}", num_rows="dynamic",
                                hide_index=True, column_config=col_cfg, column_order=["size", *zones])
        render('<div class="bf-hint">Cột nào bảng size không có thì để trống.</div>')

    with tab_hw:
        st.caption("Chỉ ghi 'đến 70 kg' thì điền ô Đến, để trống ô Từ. App chỉ dùng bảng này khi thiếu số đo.")
        num = lambda t, s: st.column_config.NumberColumn(t, min_value=0.0, step=s, format="%.1f")
        hw_edit = st.data_editor(
            ss[K("hwdf")], key=f"{K('hwed')}_{ss[K('ver')]}", num_rows="dynamic", hide_index=True,
            column_order=HW_COLS,
            column_config={"size": st.column_config.TextColumn("Size", required=True),
                           "h_min": num("Cao từ (cm)", 1.0), "h_max": num("Cao đến (cm)", 1.0),
                           "w_min": num("Nặng từ (kg)", 0.5), "w_max": num("Nặng đến (kg)", 0.5)})
        if not (body.get("height") and weight):
            st.caption("⚠️ Cần có chiều cao và cân nặng ở trang Số đo để dùng bảng này.")

chart = df_to_chart(edited, zones, unit, flat, insole)
mm = mm_cells(edited, zones)
if mm:
    cells = ", ".join(f"size {s}: {v:g} → {v / 10:g} cm" for s, z, v in mm)
    st.warning(f"Có ô số đo bàn chân trông như ghi theo **mm**, app đã tự đổi sang cm ({cells}). "
               "Kiểm tra lại, hoặc sửa thẳng trong bảng cho thống nhất.", icon=":material/straighten:")
hw = df_to_hw(hw_edit)

# Bắt lỗi nhập phổ biến: quên đánh dấu "nửa vòng" hoặc nhầm đơn vị inch
if chart and chart_type == "garment":
    ratios = sorted(v / full[z] for s in chart.values() for z, v in s.items()
                    if ZONE_KIND[z] == "circ" and full.get(z))
    if ratios:
        med = ratios[len(ratios) // 2]
        if med < 0.7 and not flat and unit == "cm":
            st.warning(f"Số đo vòng trên bảng chỉ bằng khoảng {med * 100:.0f}% số đo cơ thể của bạn. "
                       "Có thể bảng ghi **số đo nửa vòng** (ngang ngực, ngang eo) hoặc đơn vị **inch**. "
                       "Kiểm tra lại tuỳ chọn ở bước 2.", icon=":material/report:")
        elif med > 1.6:
            st.warning(f"Số đo vòng trên bảng lớn gấp {med:.1f} lần số đo cơ thể. Có thể đã bật nhầm "
                       "'nửa vòng' hoặc chọn nhầm đơn vị inch.", icon=":material/report:")

if chart_type == "body" and looks_like_garment(chart, cat):
    st.warning("Bảng này trông như số đo của áo. Hãy đổi **Bảng ghi** ở bước 2 thành "
               f"**{CHART_TYPE_LABEL['garment']}**.", icon=":material/report:")

st.write("")

# ---------- Bước 3: kết quả ----------
with card("step3"):
    step(3, "Kết quả", "Thanh xanh là khoảng hợp lý, chấm tròn là vị trí của bạn so với món đồ.")
    if not chart and not hw:
        st.info("Nhập ít nhất một size có số đo hoặc khoảng chiều cao/cân nặng để xem kết quả.")
    else:
        offset, _ = state.brand_offset(brand.strip(), cat) if brand.strip() else (0.0, 0)
        result_view(full, chart, cat, chart_type, stretch, offset, key=K("rv"),
                    hw=hw, weight=weight, estimated=frozenset(est), shape=body_shape(body),
                    style=style, personal=personal)

        as_ref = None
        if chart and chart_type == "garment":
            ra, rb = st.columns([2, 1], vertical_alignment="center")
            if ra.checkbox("Đây là món tôi đang mặc vừa: lưu làm mẫu chuẩn", key=K("asref"),
                           help="Các lần kiểm tra sau với cùng loại đồ và kiểu dáng sẽ so với món này."):
                as_ref = rb.selectbox("Size mặc vừa", list(chart), key=K("refsize"), label_visibility="collapsed")

        sig = repr((cat, brand.strip(), name.strip(), url.strip(), stretch, chart_type, style,
                    sorted(chart.items()), sorted(hw.items()), color1, color2, as_ref, img_url,
                    (img_file.name, img_file.size) if img_file is not None else None))
        if ss.get(K("saved_sig")) == sig:
            st.success("Món này đã được lưu vào tủ đồ. Sửa thông tin hoặc bảng size nếu muốn lưu thêm món khác.")
        elif st.button("Lưu vào tủ đồ", type="primary", key=K("save"), icon=":material/bookmark_add:"):
            if not (brand.strip() or name.strip()):
                st.error("Nhập hãng hoặc tên sản phẩm để dễ tìm lại.")
            else:
                thumb = None
                if img_file is not None:
                    try:
                        thumb = make_thumb(img_file.getvalue())
                    except Exception as e:
                        st.warning(f"Không đọc được ảnh, món đồ vẫn được lưu nhưng không có ảnh: {e}")
                new_id = state.save_item(cat, brand.strip(), name.strip(), url.strip(), stretch, chart_type,
                                         chart, hw=hw, style=style, color1=color1, color2=color2, ref_size=as_ref,
                                         image_url=img_url)
                if thumb:
                    state.set_item_image(new_id, thumb)
                ss[K("saved_sig")] = sig
                st.toast("Đã lưu vào tủ đồ. Sau khi mua và mặc thử, vào Tủ đồ để ghi phản hồi.",
                         icon=":material/check_circle:")
                st.rerun()
