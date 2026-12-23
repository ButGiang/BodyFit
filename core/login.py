"""Màn hình đăng nhập (gọi từ app.py, không phải một trang riêng)."""
import streamlit as st

from . import state
from .style import card, render


def login_form():
    ss = st.session_state
    _, mid, _ = st.columns([1, 1.15, 1])
    with mid:
        st.write("")
        st.write("")
        with card("login"):
            render('<div class="bf-hero" style="margin-bottom:1rem"><div class="bf-eyebrow">BodyFit</div>'
                   '<div class="bf-title" style="font-size:1.7rem">Đăng nhập</div>'
                   '<div class="bf-sub">Hồ sơ số đo và tủ đồ cá nhân.</div></div>')
            wait = state.login_locked_for()
            with st.form("login_form"):
                user = st.text_input("Tên đăng nhập", autocomplete="username")
                pw = st.text_input("Mật khẩu", type="password", autocomplete="current-password")
                go = st.form_submit_button("Đăng nhập", type="primary", icon=":material/login:", disabled=bool(wait))
            if wait:
                st.error(f"Sai mật khẩu quá nhiều lần. Thử lại sau khoảng {wait // 60 + 1} phút.")
            elif go:
                if state.check_login(user, pw):
                    ss["auth_user"] = user.strip()
                    st.rerun()
                else:
                    st.error("Sai tên đăng nhập hoặc mật khẩu.")
