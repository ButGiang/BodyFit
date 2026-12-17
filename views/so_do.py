from datetime import date

import pandas as pd
import streamlit as st

from core import state
from core.config import GROUPS, ZONE_LABEL, ZONES
from core.style import card, card_title, group_label, page_header

page_header("Số đo cơ thể", "Ghi lại số đo mỗi lần đo để theo dõi thay đổi và gợi ý size chính xác.")
latest = state.latest_body()

tab_new, tab_hist = st.tabs(["Lần đo mới", "Lịch sử & biểu đồ"])

with tab_new:
    st.caption("Ô để 0 sẽ không được lưu. Giá trị điền sẵn là lần đo gần nhất. "
               "Rê chuột vào dấu ? cạnh mỗi ô để xem cách đo.")
    with st.form("new_session"):          # form: chỉ chạy lại khi bấm Lưu
        group_label("Thông tin chung")
        c1, c2, c3 = st.columns(3)
        d = c1.date_input("Ngày đo", value=date.today(), format="DD/MM/YYYY")
        w = c2.number_input("Cân nặng (kg)", 0.0, 300.0,
                            float(state.latest_weight() or 0.0), 0.1, format="%.1f")
        values = {}
        general = [z for z in ZONES if z[2] == "Chung"]
        for k, label, _, _, guide in general:
            values[k] = c3.number_input(f"{label} (cm)", 0.0, 300.0, float(latest.get(k, 0.0)), 0.5,
                                        format="%.1f", help=guide, key=f"in_{k}")
        for g in [g for g in GROUPS if g != "Chung"]:
            group_label(g)
            cols = st.columns(3)
            for i, (k, label, _, _, guide) in enumerate(z for z in ZONES if z[2] == g):
                values[k] = cols[i % 3].number_input(
                    f"{label} (cm)", 0.0, 300.0, float(latest.get(k, 0.0)), 0.5,
                    format="%.1f", help=guide, key=f"in_{k}")
        group_label("Ghi chú")
        note = st.text_input("Ghi chú", placeholder="vd: đo buổi sáng, sau khi tập…",
                             label_visibility="collapsed")
        if st.form_submit_button("Lưu lần đo", type="primary", icon=":material/save:"):
            vals = {k: v for k, v in values.items() if v > 0}
            if not vals and not w:
                st.error("Chưa nhập số đo nào.")
            else:
                state.save_session(d.isoformat(), w or None, vals, note)
                st.toast("Đã lưu lần đo", icon=":material/check_circle:")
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
            card_title("Biểu đồ thay đổi", "Chọn chỉ số muốn theo dõi.")
            opts = ["weight"] + zcols
            names = {"weight": "Cân nặng (kg)", **{z: f"{ZONE_LABEL[z]} (cm)" for z in zcols}}
            pick = st.multiselect("Chỉ số", opts, format_func=names.get, label_visibility="collapsed",
                                  default=[o for o in ("weight", "waist") if o in opts])
            if pick:
                chart_df = (df.sort_values("measured_at").set_index("measured_at")[pick]
                            .rename(columns=names))
                st.line_chart(chart_df, height=280)

        st.write("")
        with card("hist_table"):
            card_title("Tất cả các lần đo")
            show = df[["id", "measured_at", "weight", *zcols, "note"]].rename(
                columns={"id": "#", "measured_at": "Ngày", "weight": "Cân nặng",
                         "note": "Ghi chú", **ZONE_LABEL})
            st.dataframe(show, hide_index=True,
                         column_config={"Ngày": st.column_config.DateColumn(format="DD/MM/YYYY")})

            with st.expander("Xoá một lần đo"):
                sid = st.selectbox("Chọn lần đo", ses["id"],
                                   format_func=lambda i: f"#{i} – " + pd.to_datetime(
                                       ses.loc[ses.id == i, "measured_at"].iloc[0]).strftime("%d/%m/%Y"))
                if st.button("Xoá lần đo này", icon=":material/delete:"):
                    state.delete_session(int(sid))
                    st.rerun()
