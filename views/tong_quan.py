import pandas as pd
import streamlit as st

from core import state
from core.body import body_shape, estimate_missing
from core.config import GROUPS, HEALTH_MALE, ZONES
from core.figure import body_figure_html, chip_tip
from core.style import (card, card_title, empty_state, fmt, group_label, kpi, kpi_grid,
                        page_header, render)

page_header("Bảng điều khiển", "Hồ sơ cơ thể và tủ đồ của bạn trong một màn hình.")

body = state.latest_body()
w = state.latest_weight()

if not body and w is None:
    with card("empty"):
        empty_state("Chưa có số đo nào",
                    "Nhập số đo lần đầu để BodyFit gợi ý size quần, áo, giày dép phù hợp với bạn.")
        _, c1, c2, _ = st.columns([1, 1.2, 1.2, 1])
        with c1:
            st.page_link("views/so_do.py", label="Nhập số đo đầu tiên", icon=":material/add:")
        with c2:
            if st.button("Dùng dữ liệu mẫu", icon=":material/science:"):
                if state.seed_demo():
                    st.rerun()
                else:
                    st.info("Dữ liệu mẫu đã có trong tủ đồ. Nhập số đo của bạn ở trang Số đo cơ thể.")
    st.stop()

# ---------- KPI ----------
h = body.get("height")
ws = state.weights()
w_sub = "Chưa có lần cân trước"
if len(ws) >= 2:
    w_sub = f"{ws['weight'].iloc[-1] - ws['weight'].iloc[-2]:+.1f} kg so với lần trước"
bmi = w / (h / 100) ** 2 if h and w else None
if bmi is None:
    bmi_cls = "Cần chiều cao và cân nặng"
else:
    bmi_cls = ("Thiếu cân" if bmi < 18.5 else "Bình thường" if bmi < 23
               else "Thừa cân" if bmi < 25 else "Béo phì") + " (chuẩn châu Á)"
items = state.items()

kpi_grid([
    kpi("Chiều cao", fmt(h, 0) if h else "—", "cm" if h else "", "Lần đo mới nhất", "ruler", "indigo"),
    kpi("Cân nặng", fmt(w) if w else "—", "kg" if w else "", w_sub, "weight", "emerald"),
    kpi("BMI", f"{bmi:.1f}" if bmi else "—", "", bmi_cls, "activity", "amber"),
    kpi("Tủ đồ", str(len(items)), "món", "Đồ đã kiểm tra và lưu", "shirt", "sky"),
])

# ---------- Hàng 2: bản đồ số đo | danh sách số đo (cùng chiều cao) ----------
latest = {z: (v, d) for z, v, d in state.latest_table()}
_, est = estimate_missing(body, w)
measured = {k: v for k, (v, _) in latest.items()}

with st.container(key="eqrow_main"):
    left, right = st.columns([1, 1.25], gap="medium")
    with left:
        with card("figure"):
            card_title("Bản đồ số đo", "Rê chuột vào số đo trên hình hoặc ở danh sách bên cạnh để xem vị trí.")
            render(body_figure_html(measured, est))
    with right:
        with card("body"):
            card_title("Số đo cơ thể", "Giá trị mới nhất (cm). Ô viền nét đứt là số ước lượng.")
            html = ""
            for g in GROUPS:
                chips = []
                for k, label, grp, _, _ in ZONES:
                    if grp != g or k == "height":
                        continue
                    if k in latest:
                        chips.append(f'<div class="bf-chip zc-{k}"><span class="bf-chip-l">{label}</span>'
                                     f'<span class="bf-chip-v">{fmt(latest[k][0])}<small>cm</small></span>'
                                     f'{chip_tip(k, measured, est)}</div>')
                    elif k in est:
                        chips.append(f'<div class="bf-chip est zc-{k}"><span class="bf-chip-l">{label} · ước lượng</span>'
                                     f'<span class="bf-chip-v">≈ {fmt(est[k])}<small>cm</small></span>'
                                     f'{chip_tip(k, measured, est)}</div>')
                    else:
                        chips.append(f'<div class="bf-chip est zc-{k}"><span class="bf-chip-l">{label}</span>'
                                     f'<span class="bf-chip-v" style="color:#9CA3AF">Chưa đo</span>'
                                     f'{chip_tip(k, measured, est)}</div>')
                if chips:
                    html += f'<div class="bf-group">{g}</div><div class="bf-chips">{"".join(chips)}</div>'
            render(html)
            st.write("")
            st.page_link("views/so_do.py", label="Cập nhật số đo", icon=":material/edit:")

st.write("")

# ---------- Hàng 3: dáng người | chỉ số cơ thể | cân nặng hoặc số đo còn thiếu ----------
with st.container(key="eqrow_stats"):
    c1, c2, c3 = st.columns(3, gap="medium")
    with c1:
        with card("shape"):
            card_title("Dáng người")
            shape = body_shape(body)
            if shape:
                render(f"""<div class="bf-big" style="font-size:1.35rem">{shape['label']}</div>
                    <div class="bf-row"><span>Ngực − eo</span><b>{fmt(shape['drop'])} cm</b></div>
                    <div class="bf-row"><span>Kiểu dáng nên chọn</span><b>{shape['fit']}</b></div>
                    <div class="bf-card-sub" style="margin-top:.5rem">{shape['desc']}</div>""")
            else:
                render('<div class="bf-card-sub">Cần đo vòng ngực và vòng eo (số đo thật) để nhận diện '
                       'dáng người và gợi ý kiểu dáng slim / regular / relaxed.</div>')

    with c2:
        with card("bmi"):
            card_title("Chỉ số cơ thể")
            if bmi:
                pos = max(0, min(100, (bmi - 15) / 20 * 100))
                marks = "".join(
                    f'<span style="left:{(v - 15) / 20 * 100:.1f}%">{t}</span>'
                    for v, t in ((15, "15"), (18.5, "18,5"), (23, "23"), (25, "25"), (35, "35")))
                render(f"""<div class="bf-big">{bmi:.1f}<span class="bf-pill">{bmi_cls.split(' (')[0]}</span></div>
                    <div class="bf-gauge"><div class="bf-gauge-dot" style="left:{pos:.1f}%"></div></div>
                    <div class="bf-gauge-scale">{marks}</div>""")
            else:
                render('<div class="bf-card-sub">Nhập chiều cao và cân nặng để tính BMI.</div>')

            def flag(value, limit, text):
                tag = ('<span class="bf-tag vua">Tốt</span>' if value < limit
                       else '<span class="bf-tag chat">Cao</span>')
                return f"{text} {tag}"

            rows = []
            wst = body.get("waist")
            if wst:
                rows.append((f"Vòng eo (ngưỡng {HEALTH_MALE['waist']} cm)", flag(wst, HEALTH_MALE["waist"], f"{fmt(wst)} cm")))
            if wst and body.get("hip"):
                r = wst / body["hip"]
                rows.append((f"Eo / mông (ngưỡng {HEALTH_MALE['whr']:.2f})", flag(r, HEALTH_MALE["whr"], f"{r:.2f}")))
            if wst and h:
                r = wst / h
                rows.append((f"Eo / chiều cao (ngưỡng {HEALTH_MALE['whtr']:.2f})", flag(r, HEALTH_MALE["whtr"], f"{r:.2f}")))
            rows.append(("Số lần đo", str(len(state.sessions()))))
            render("".join(f'<div class="bf-row"><span>{a}</span><b>{b}</b></div>' for a, b in rows))
            st.caption("BMI không tách được cơ và mỡ; với người tập luyện nên xem thêm eo / chiều cao. "
                       "Ngưỡng cho nam: vòng eo theo IDF (châu Á), eo/mông theo WHO.")

    with c3:
        if len(ws) >= 2:
            with card("wchart"):
                card_title("Cân nặng", "Theo thời gian (kg)")
                chart = ws.assign(measured_at=pd.to_datetime(ws["measured_at"])).set_index("measured_at")
                st.area_chart(chart["weight"], height=200, color="#4F46E5")
        else:
            with card("todo"):
                missing = [(k, label) for k, label, *_ in ZONES if k not in latest]
                card_title("Số đo còn thiếu", f"{len(missing)} / {len(ZONES)} vùng chưa đo thật.")
                if missing:
                    render('<div class="bf-taglist">' + "".join(
                        f'<span class="bf-tag {"est" if k in est else "cat"} zc-{k}">{label}</span>'
                        for k, label in missing) + "</div>")
                    st.caption("Vùng chưa đo đang dùng số ước lượng theo tỉ lệ người trung bình. "
                               "Đo thật để gợi ý size chính xác hơn.")
                else:
                    render('<div class="bf-card-sub">Bạn đã đo đủ tất cả các vùng. 👍</div>')
                st.page_link("views/so_do.py", label="Nhập số đo", icon=":material/add:")
