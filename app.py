from pathlib import Path

import pandas as pd
import streamlit as st

from core import state
from core.login import login_form
from core.style import apply_theme, render

ASSETS = Path(__file__).parent / "assets"

st.set_page_config(page_title="BodyFit", page_icon=str(ASSETS / "icon.png"), layout="wide")
apply_theme()
st.logo(str(ASSETS / "logo.png"), icon_image=str(ASSETS / "icon.png"), size="large")

ss = st.session_state
mode = state.login_mode()
if mode == "misconfigured":
    st.error("App đang dùng cơ sở dữ liệu online nhưng chưa cấu hình đăng nhập, nên tạm khoá để bảo vệ dữ liệu. "
             "Thêm biến môi trường **APP_USER** và **APP_PASSWORD_HASH** (tạo bằng `scripts/hash_password.py`) "
             "rồi khởi động lại.", icon=":material/lock:")
    st.stop()
PAGES = {
    "Tổng quan": [
        st.Page("views/tong_quan.py", title="Bảng điều khiển", icon=":material/dashboard:", default=True),
    ],
    "Công cụ": [
        st.Page("views/so_do.py", title="Số đo cơ thể", icon=":material/straighten:"),
        st.Page("views/kiem_tra.py", title="Kiểm tra đồ", icon=":material/checkroom:"),
        st.Page("views/tu_do.py", title="Tủ đồ", icon=":material/inventory_2:"),
        st.Page("views/phoi_do.py", title="Phối đồ", icon=":material/palette:"),
    ],
    "Hệ thống": [
        st.Page("views/du_lieu.py", title="Dữ liệu & cài đặt", icon=":material/settings:"),
    ],
}

if mode == "on" and not ss.get("auth_user"):
    # Vẫn đăng ký đủ các trang (ẩn menu) để URL như /so_do không bị báo "Page not found";
    # đăng nhập xong sẽ mở đúng trang đó.
    st.navigation(PAGES, position="hidden")
    login_form()
    st.stop()

try:
    state.conn()
except Exception as e:          # không kết nối được CSDL: báo rõ thay vì quay vòng
    st.error("Không kết nối được tới cơ sở dữ liệu.", icon=":material/cloud_off:")
    st.code(f"{type(e).__name__}: {e}"[:600])
    st.markdown(
        "- Kiểm tra `DATABASE_URL` (copy lại bằng **Copy snippet** trên Neon, có mật khẩu thật).\n"
        "- Mạng công ty thường **chặn cổng 5432** của PostgreSQL. Thử mạng khác (4G, ở nhà) "
        "hoặc deploy thẳng lên Render.\n"
        "- Muốn dùng tạm dữ liệu trên máy: xoá dòng `DATABASE_URL` trong `.streamlit/secrets.toml` "
        "rồi chạy lại.")
    if st.button("Thử kết nối lại", icon=":material/refresh:"):
        st.rerun()
    st.stop()

pg = st.navigation(PAGES)

with st.sidebar:
    ses = state.sessions()
    last = pd.to_datetime(ses["measured_at"].iloc[0]).strftime("%d/%m/%Y") if not ses.empty else "chưa có"
    render(f"""<div class="bf-side">Lần đo gần nhất: <b>{last}</b><br>
               Số lần đo: <b>{len(ses)}</b> · Tủ đồ: <b>{len(state.items())}</b> món<br>
               {"Dữ liệu trên máy chủ (PostgreSQL)." if state.is_remote() else "Dữ liệu lưu trên máy của bạn."}</div>""")
    if mode == "on":
        st.write("")
        st.caption(f"Đăng nhập: **{ss['auth_user']}**")
        if st.button("Đăng xuất", icon=":material/logout:", key="logout"):
            ss.pop("auth_user", None)
            st.rerun()

pg.run()
