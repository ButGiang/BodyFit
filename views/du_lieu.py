import streamlit as st

from core import state
from core.config import today
from core.style import card, card_title, page_header, render

page_header("Dữ liệu & cài đặt", "Sao lưu, khôi phục và cấu hình tính năng scan bằng AI.")

def _img_txt():
    s = state.image_stats()
    return f"{s['uploaded']} ảnh tải lên ({s['bytes'] / 1024:.0f} KB) · {s['links']} link"


left, right = st.columns(2, gap="medium")

with left:
    with card("backup"):
        card_title("Sao lưu", "Tải toàn bộ dữ liệu về một file .json. Nên sao lưu định kỳ.")
        st.download_button("Tải file sao lưu", data=state.backup_bytes(), type="primary",
                           file_name=f"bodyfit_{today():%Y%m%d}.json",
                           mime="application/json", icon=":material/download:")
    st.write("")
    with card("restore"):
        card_title("Khôi phục", "Ghi đè toàn bộ dữ liệu hiện tại bằng file sao lưu .json. Để chuyển dữ liệu "
                                "từ máy lên máy chủ: tải file sao lưu ở bản trên máy rồi khôi phục tại đây. "
                                "Cũng nhận file .db của bản cũ.")
        up = st.file_uploader("File sao lưu", type=["json", "db"], label_visibility="collapsed")
        if up is not None:
            st.warning("Khôi phục sẽ ghi đè toàn bộ dữ liệu hiện tại.")
            sure = st.checkbox("Tôi đã hiểu, ghi đè dữ liệu hiện tại", key="dl_sure")
            if st.button("Khôi phục", icon=":material/restore:", disabled=not sure):
                try:
                    state.restore(up.getvalue())
                except Exception as e:
                    st.error(f"Không khôi phục được: {e}")
                else:
                    st.toast("Đã khôi phục dữ liệu", icon=":material/check_circle:")
                    st.rerun()

with right:
    with card("ai"):
        card_title("Scan bảng size bằng AI", "Dùng Google Gemini để đọc ảnh bảng size.")
        if state.api_key():
            st.success("Đã có khoá Gemini. Tính năng scan đang bật.", icon=":material/check_circle:")
        else:
            st.info("Chưa có khoá Gemini.", icon=":material/info:")
            render("""<div class="bf-card-sub">1. Lấy khoá miễn phí tại aistudio.google.com/apikey<br>
                      2. Trên máy: thêm <code>GEMINI_KEY = "..."</code> vào <code>.streamlit/secrets.toml</code>; trên Render: thêm biến môi trường <code>GEMINI_KEY</code><br>
                      3. Khởi động lại app</div>""")
    st.write("")
    with card("info"):
        card_title("Thông tin")
        render(f"""<div class="bf-row"><span>Nơi lưu dữ liệu</span><b>{state.storage_label()}</b></div>
                   <div class="bf-row"><span>Số lần đo</span><b>{len(state.sessions())}</b></div>
                   <div class="bf-row"><span>Món trong tủ đồ</span><b>{len(state.items())}</b></div>
                   <div class="bf-row"><span>Ảnh sản phẩm</span><b>{_img_txt()}</b></div>""")
        st.write("")
        if st.button("Thêm dữ liệu mẫu", icon=":material/science:"):
            if state.seed_demo():
                st.toast("Đã thêm dữ liệu mẫu")
                st.rerun()
            else:
                st.info("Dữ liệu mẫu đã có sẵn, không thêm trùng.")
