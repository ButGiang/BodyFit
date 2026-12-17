from pathlib import Path

import pandas as pd
import streamlit as st

from core import state
from core.style import apply_theme, render

ASSETS = Path(__file__).parent / "assets"

st.set_page_config(page_title="BodyFit", page_icon=str(ASSETS / "icon.png"), layout="wide")
apply_theme()
st.logo(str(ASSETS / "logo.png"), icon_image=str(ASSETS / "icon.png"), size="large")

pg = st.navigation({
    "Tổng quan": [
        st.Page("views/tong_quan.py", title="Bảng điều khiển", icon=":material/dashboard:", default=True),
    ],
    "Công cụ": [
        st.Page("views/so_do.py", title="Số đo cơ thể", icon=":material/straighten:"),
        st.Page("views/kiem_tra.py", title="Kiểm tra đồ", icon=":material/checkroom:"),
        st.Page("views/thu_do_3d.py", title="Thử đồ 3D", icon=":material/view_in_ar:"),
        st.Page("views/tu_do.py", title="Tủ đồ", icon=":material/inventory_2:"),
        st.Page("views/phoi_do.py", title="Phối đồ", icon=":material/palette:"),
    ],
    "Hệ thống": [
        st.Page("views/du_lieu.py", title="Dữ liệu & cài đặt", icon=":material/settings:"),
    ],
})

with st.sidebar:
    ses = state.sessions()
    last = pd.to_datetime(ses["measured_at"].iloc[0]).strftime("%d/%m/%Y") if not ses.empty else "chưa có"
    render(f"""<div class="bf-side">Lần đo gần nhất: <b>{last}</b><br>
               Số lần đo: <b>{len(ses)}</b> · Tủ đồ: <b>{len(state.items())}</b> món<br>
               Dữ liệu lưu trên máy của bạn.</div>""")

pg.run()
