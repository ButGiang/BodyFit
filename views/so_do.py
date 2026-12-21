from datetime import date

import pandas as pd
import streamlit as st

from core import state
from core.config import FINE_STEP, GROUPS, PLAUSIBLE, ZONE_LABEL, ZONES
from core.style import card, card_title, group_label, page_header

page_header("Số đo cơ thể", "Ghi lại số đo mỗi lần đo để theo dõi thay đổi và gợi ý size chính xác.")
latest = state.latest_body()
last_w = state.latest_weight()

tab_new, tab_hist = st.tabs(["Lần đo mới", "Lịch sử & biểu đồ"])


def zone_input(col, k, label, guide):
    fine = k in FINE_STEP
    return col.number_input(f"{label} (cm)", 0.0, 300.0, float(latest.get(k, 0.0)), 0.1 if fine else 0.5,
                            format="%.1f", help=guide, key=f"in_{k}")


with tab_new:
    st.caption("Ô để 0 sẽ không được lưu. Giá trị điền sẵn là lần đo gần nhất; chỉ những số bạn đổi mới "
               "được ghi vào lần đo này (số không đổi vẫn giữ ở lần đo cũ). Rê chuột vào dấu ? để xem cách đo.")
    with st.form("new_session"):          # form: chỉ chạy lại khi bấm Lưu
        group_label("Thông tin chung")
        c1, c2, c3 = st.columns(3)
        d = c1.date_input("Ngày đo", value=date.today(), max_value=date.today(), format="DD/MM/YYYY")
        w = c2.number_input("Cân nặng (kg)", 0.0, 300.0, float(last_w or 0.0), 0.1, format="%.1f")
        values = {}
        for k, label, _, _, guide in (z for z in ZONES if z[2] == "Chung"):
            values[k] = zone_input(c3, k, label, guide)
        for g in [g for g in GROUPS if g != "Chung"]:
            group_label(g)
            cols = st.columns(3)
            for i, (k, label, _, _, guide) in enumerate(z for z in ZONES if z[2] == g):
                values[k] = zone_input(cols[i % 3], k, label, guide)
        group_label("Ghi chú")
        note = st.text_input("Ghi chú", placeholder="vd: đo buổi sáng, sau khi tập…",
                             label_visibility="collapsed")
        keep_all = st.checkbox("Ghi lại cả các số không thay đổi (đo lại toàn bộ)",
                               help="Bật khi bạn vừa đo lại tất cả và muốn lịch sử ghi đủ các số của ngày hôm nay.")
        if st.form_submit_button("Lưu lần đo", type="primary", icon=":material/save:"):
            vals = {k: v for k, v in values.items() if v > 0}
            bad = [f"{ZONE_LABEL[k]} {v:g} cm" for k, v in vals.items()
                   if not PLAUSIBLE[k][0] <= v <= PLAUSIBLE[k][1]]
            if w and not PLAUSIBLE["weight"][0] <= w <= PLAUSIBLE["weight"][1]:
                bad.append(f"Cân nặng {w:g} kg")
            if vals.get("inseam") and vals.get("outseam") and vals["inseam"] >= vals["outseam"]:
                bad.append("Dài chân trong phải nhỏ hơn dài chân ngoài")
            if not keep_all:
                vals = {k: v for k, v in vals.items() if abs(v - latest.get(k, 0.0)) > 1e-9}
            new_w = w if (w and (keep_all or abs(w - (last_w or 0.0)) > 1e-9)) else None
            if bad:
                st.error("Có số đo nằm ngoài khoảng hợp lý, kiểm tra lại (có thể gõ nhầm): " + "; ".join(bad))
            elif not vals and not new_w:
                st.warning("Không có số nào thay đổi so với lần đo trước. Đổi số hoặc bật "
                           "'Ghi lại cả các số không thay đổi'.")
            else:
                state.save_session(d.isoformat(), new_w, vals, note)
                st.toast(f"Đã lưu {len(vals)} số đo" + (" và cân nặng" if new_w else ""),
                         icon=":material/check_circle:")
                st.rerun()

with tab_hist:
    ses = state.sessions()
    if ses.empty:
        st.info("Chưa có lần đo nào.")
    else:
        long = state.body_long()
        wide = (long.pivot(index="session_id", columns="zone", values="value_cm")
                if not long.empty else pd.DataFrame())
        df = ses.merge(wide, left_on="id", right_index=True, how="left")
        zcols = [z[0] for z in ZONES if z[0] in df.columns]
        df["measured_at"] = pd.to_datetime(df["measured_at"])

        with card("hist_chart"):
            card_title("Biểu đồ thay đổi", "Chọn chỉ số muốn theo dõi. Mỗi điểm là một lần đo có ghi số đó.")
            opts = ["weight"] + zcols
            names = {"weight": "Cân nặng (kg)", **{z: f"{ZONE_LABEL[z]} (cm)" for z in zcols}}
            pick = st.multiselect("Chỉ số", opts, format_func=names.get, label_visibility="collapsed",
                                  default=[o for o in ("weight", "waist") if o in opts])
            if pick:
                # gộp theo ngày (nhiều lần đo cùng ngày lấy lần sau cùng), bỏ ngày không có số → đường liền
                chart_df = (df.sort_values(["measured_at", "id"]).groupby("measured_at")[pick].last()
                            .rename(columns=names))
                st.line_chart(chart_df.interpolate(limit_area="inside"), height=280)

        st.write("")
        with card("hist_table"):
            card_title("Tất cả các lần đo", "Ô trống: lần đo đó không ghi vùng này (giữ số của lần trước).")
            show = df[["id", "measured_at", "weight", *zcols, "note"]].rename(
                columns={"id": "#", "measured_at": "Ngày", "weight": "Cân nặng",
                         "note": "Ghi chú", **ZONE_LABEL})
            st.dataframe(show, hide_index=True,
                         column_config={"Ngày": st.column_config.DateColumn(format="DD/MM/YYYY")})

            with st.expander("Xoá một lần đo"):
                sid = st.selectbox("Chọn lần đo", ses["id"],
                                   format_func=lambda i: f"#{i} – " + pd.to_datetime(
                                       ses.loc[ses.id == i, "measured_at"].iloc[0]).strftime("%d/%m/%Y"))
                sure = st.checkbox("Tôi chắc chắn muốn xoá", key="sd_sure")
                if st.button("Xoá lần đo này", icon=":material/delete:", disabled=not sure):
                    state.delete_session(int(sid))
                    st.rerun()
