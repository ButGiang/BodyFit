"""Thành phần chọn màu dùng chung (Streamlit)."""
import streamlit as st

from .colors import PALETTE, info, nearest
from .style import esc, render

NAMES = {"none": "— Không có —", "custom": "Màu khác (tự chọn)…", **{k: v[0] for k, v in PALETTE.items()}}


def swatch(hexv, size=16, title=""):
    if not hexv:
        return ""
    t = esc(title or info(hexv)["name"])
    return (f'<span class="bf-sw" title="{t}" style="background:{hexv};width:{size}px;'
            f'height:{size}px"></span>')


def color_chip(hexv, extra=""):
    return f'<span class="bf-chipc">{swatch(hexv, 16)}{esc(info(hexv)["name"])}{extra}</span>'


def set_color(key, hexv):
    """Đặt sẵn giá trị cho ô chọn màu `key`. Gọi TRƯỚC khi ô được tạo trong lần chạy."""
    ss = st.session_state
    if not hexv:
        ss[f"{key}_sel"] = "none"
        return
    k, de = nearest(hexv)
    if de < 3:
        ss[f"{key}_sel"] = k
    else:
        ss[f"{key}_sel"] = "custom"
        ss[f"{key}_hex"] = hexv.upper()


def color_select(label, key, default=None, allow_none=False, help=None):
    """Chọn màu từ bảng màu hoặc tự chọn mã màu. Trả về mã màu (#RRGGBB) hoặc None."""
    ss = st.session_state
    opts = (["none"] if allow_none else []) + list(PALETTE) + ["custom"]
    if f"{key}_sel" not in ss:
        if default:
            set_color(key, default)
        else:
            ss[f"{key}_sel"] = "none" if allow_none else "den"
    if ss[f"{key}_sel"] not in opts:
        ss[f"{key}_sel"] = opts[0]
    c1, c2 = st.columns([6, 1], vertical_alignment="bottom")
    sel = c1.selectbox(label, opts, key=f"{key}_sel", format_func=NAMES.get, help=help)
    hexv = None
    if sel == "custom":
        ss.setdefault(f"{key}_hex", "#888888")
        hexv = st.color_picker("Mã màu", key=f"{key}_hex")
    elif sel != "none":
        hexv = PALETTE[sel][1]
    with c2:
        render(swatch(hexv, 38) if hexv else '<span class="bf-sw empty" style="width:38px;height:38px"></span>')
    return hexv


def palette_chips(keys):
    return '<div class="bf-pal">' + "".join(color_chip(PALETTE[k][1]) for k in keys) + "</div>"
