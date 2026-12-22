"""Hình người 2D (mặt trước) hiển thị số đo.

Rê chuột vào nhãn số đo (hoặc vào vùng trên cơ thể) → vùng đó sáng lên, các vùng khác mờ đi.
Dùng SVG + CSS :hover nên chạy được trong st.markdown, không cần JavaScript.
Rê chuột vào ô số đo ở danh sách (class zc-<vùng>) cũng làm sáng vùng trên hình (CSS :has).
"""
from html import escape

from .config import ZONE_DESC, ZONE_KIND, ZONE_LABEL

CX, W, H = 210, 420, 612
IND, AMB, GRY = "#4F46E5", "#D97706", "#9CA3AF"

# Nửa phải đường viền thân + chân (toạ độ x tương đối so với trục giữa), từ cổ xuống đáy quần
BODY_R = [
    ("M", (17, 98)),
    ("L", (17, 116)),
    ("C", (30, 122), (48, 124), (60, 130)),
    ("C", (68, 134), (66, 152), (52, 162)),
    ("L", (50, 178)),
    ("C", (48, 205), (40, 220), (40, 235)),
    ("C", (40, 255), (52, 268), (52, 288)),
    ("C", (52, 310), (50, 330), (46, 360)),
    ("C", (43, 390), (38, 405), (38, 420)),
    ("C", (40, 445), (42, 460), (40, 480)),
    ("C", (37, 510), (33, 535), (32, 555)),
    ("C", (36, 566), (44, 578), (44, 588)),
    ("L", (16, 590)),
    ("C", (15, 575), (15, 565), (16, 555)),
    ("C", (14, 520), (10, 490), (11, 470)),
    ("C", (12, 450), (13, 435), (13, 420)),
    ("C", (11, 390), (6, 350), (3, 318)),
    ("L", (0, 312)),
]
ARM_R = [
    ("M", (54, 132)),
    ("C", (66, 128), (76, 138), (78, 156)),
    ("C", (80, 180), (82, 215), (84, 240)),
    ("C", (86, 265), (90, 295), (92, 320)),
    ("C", (98, 330), (100, 350), (94, 362)),
    ("C", (88, 368), (80, 360), (80, 345)),
    ("L", (80, 322)),
    ("C", (76, 295), (72, 268), (70, 244)),
    ("C", (66, 220), (60, 195), (54, 170)),
]

# vùng: (kiểu hình, dữ liệu, điểm neo đường chỉ dẫn, bên nhãn, y của nhãn)
ZDEF = {
    "height": ("line", [(-108, 30), (-108, 590)], (-108, 36), "L", 36),
    "neck": ("ring", (0, 110, 18, 4.5), (-18, 110), "L", 100),
    "shoulder": ("line", [(-60, 126), (60, 126)], (-60, 126), "L", 152),
    "sleeve": ("line", [(-70, 132), (-84, 180), (-88, 240), (-96, 320)], (-86, 212), "L", 206),
    "waist": ("ring", (0, 236, 41, 6), (-41, 236), "L", 262),
    "outseam": ("line", [(-45, 238), (-56, 288), (-51, 360), (-42, 420), (-36, 555)], (-51, 360), "L", 330),
    "inseam": ("line", [(-6, 320), (-15, 420), (-18, 553)], (-14, 410), "L", 410),
    "foot_width": ("line", [(-44, 598), (-16, 598)], (-30, 598), "L", 580),
    "chest": ("ring", (0, 172, 51, 7), (51, 172), "R", 140),
    "bicep": ("ring", (70.5, 195, 11.5, 4), (82, 195), "R", 196),
    "torso": ("line", [(28, 118), (28, 296)], (28, 250), "R", 250),
    "hip": ("ring", (0, 288, 53, 7), (53, 288), "R", 302),
    "thigh": ("ring", (26.5, 335, 23, 5), (49, 335), "R", 352),
    "knee": ("ring", (25.5, 420, 13, 4), (38, 420), "R", 418),
    "calf": ("ring", (26, 476, 15, 4), (41, 476), "R", 478),
    "foot_len": ("shape", [(16, 555), (32, 555), (44, 588), (16, 590)], (40, 578), "R", 560),
}


def _fp(x, y, m=1):
    return f"{CX + m * x:.1f},{y:.1f}"


def _fig_path(segs, m=1, close=True):
    d = []
    for s in segs:
        if s[0] in "ML":
            d.append(f"{s[0]}{_fp(*s[1], m)}")
        else:
            d.append(f"C{_fp(*s[1], m)} {_fp(*s[2], m)} {_fp(*s[3], m)}")
    return " ".join(d) + (" Z" if close else "")


def _body_path():
    """Nửa phải + nửa trái đối xứng (đi ngược lại) thành một đường kín."""
    d, prev, segs = [f"M{_fp(*BODY_R[0][1])}"], BODY_R[0][1], []
    for s in BODY_R[1:]:
        segs.append((prev, s))
        prev = s[-1]
        d.append(f"L{_fp(*s[1])}" if s[0] == "L" else f"C{_fp(*s[1])} {_fp(*s[2])} {_fp(*s[3])}")
    for p0, s in reversed(segs):
        d.append(f"L{_fp(*p0, -1)}" if s[0] == "L" else f"C{_fp(*s[2], -1)} {_fp(*s[1], -1)} {_fp(*p0, -1)}")
    return " ".join(d) + " Z"


def _fmt(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


def _mark(kind, data, color, dash, op, sw):
    common = (f'class="hl" stroke="{color}" stroke-width="{sw}" opacity="{op}" '
              f'stroke-linecap="round" stroke-linejoin="round"{dash}')
    if kind == "ring":
        cx, cy, rx, ry = data
        return (f'<ellipse {common} cx="{CX + cx:.1f}" cy="{cy}" rx="{rx}" ry="{ry}" '
                f'fill="{color}" fill-opacity="0.15"/>')
    if kind == "shape":
        pts = " ".join(_fp(x, y) for x, y in data)
        return f'<polygon {common} points="{pts}" fill="{color}" fill-opacity="0.18"/>'
    pts = " ".join(_fp(x, y) for x, y in data)
    out = f'<polyline {common} points="{pts}" fill="none"/>'
    if len(data) == 2:   # vạch hai đầu cho số đo thẳng
        (x1, y1), (x2, y2) = data
        vert = x1 == x2
        for x, y in data:
            a = f'x1="{CX + x - (5 if vert else 0)}" y1="{y - (0 if vert else 5)}" ' \
                f'x2="{CX + x + (5 if vert else 0)}" y2="{y + (0 if vert else 5)}"'
            out += f'<line class="hl" {a} stroke="{color}" stroke-width="{sw}" opacity="{op}"/>'
    return out


def body_figure_html(measured, estimated=None, active=None):
    """measured / estimated: {vùng: cm}. active: vùng hiển thị như đang rê chuột (để xem trước)."""
    estimated = estimated or {}
    font = 'font-family="Be Vietnam Pro, Segoe UI, Roboto, sans-serif"'
    parts = [
        '<defs><linearGradient id="bfBody" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0" stop-color="#E4E7F2"/><stop offset=".5" stop-color="#F4F5FA"/>'
        '<stop offset="1" stop-color="#E4E7F2"/></linearGradient></defs>',
        f'<ellipse cx="{CX}" cy="603" rx="70" ry="5" fill="#E5E7EB"/>',
        f'<path d="{_fig_path(ARM_R)}" fill="url(#bfBody)" stroke="#C9CDDC" stroke-width="1.2"/>',
        f'<path d="{_fig_path(ARM_R, -1)}" fill="url(#bfBody)" stroke="#C9CDDC" stroke-width="1.2"/>',
        f'<path d="{_body_path()}" fill="url(#bfBody)" stroke="#C9CDDC" stroke-width="1.2"/>',
        f'<ellipse cx="{CX}" cy="65" rx="27" ry="35" fill="url(#bfBody)" stroke="#C9CDDC" stroke-width="1.2"/>',
    ]
    for z, (kind, data, (ax, ay), side, ly) in ZDEF.items():
        if z in measured:
            v, txt, color, dash, op, vcol = measured[z], None, IND, "", 0.4, "#111827"
            txt = f"{_fmt(v)} cm"
        elif z in estimated:
            txt, color, dash, op, vcol = f"≈ {_fmt(estimated[z])} cm", AMB, ' stroke-dasharray="4 3"', 0.32, "#B45309"
        else:
            txt, color, dash, op, vcol = "Chưa đo", GRY, ' stroke-dasharray="3 3"', 0.2, GRY
        on = active == z
        g_op = "" if (active is None or on) else ' opacity="0.3"'
        sw = 3 if on else 2
        mark = _mark(kind, data, color, dash, 1 if on else op, sw)
        if side == "L":
            ex, anchor, bx = CX - 114, "end", CX - 214
        else:
            ex, anchor, bx = CX + 114, "start", CX + 114
        tx = ex - 6 if side == "L" else ex + 6
        name = escape(ZONE_LABEL[z])
        parts.append(
            f'<g class="z z-{z}"{g_op}>{mark}'
            f'<line class="ld" x1="{ex}" y1="{ly}" x2="{CX + ax:.1f}" y2="{ay}" '
            f'stroke="{color if on else "#CBD5E1"}" stroke-width="1"/>'
            f'<circle cx="{CX + ax:.1f}" cy="{ay}" r="2.6" fill="{color}"/>'
            f'<rect class="bg" x="{bx}" y="{ly - 19}" width="100" height="38" rx="9" fill="#EEF2FF" '
            f'fill-opacity="{1 if on else 0}" stroke="{color}" stroke-opacity="{0.6 if on else 0}"/>'
            f'<text x="{tx}" y="{ly - 4}" text-anchor="{anchor}" font-size="11.5" fill="#6B7280" {font}>{name}</text>'
            f'<text x="{tx}" y="{ly + 13}" text-anchor="{anchor}" font-size="15" font-weight="700" '
            f'fill="{vcol}" {font}>{escape(txt)}</text></g>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{VB_X} {VB_Y} {VB_W} {VB_H}" role="img" '
           f'aria-label="Bản đồ số đo cơ thể">{"".join(parts)}</svg>')
    legend = ('<div class="bf-fig-legend"><span><i style="background:#4F46E5"></i>Đã đo</span>'
              '<span><i style="background:#D97706"></i>Ước lượng</span>'
              '<span><i style="background:#9CA3AF"></i>Chưa đo</span></div>')
    tips = "".join(_tip(z, measured, estimated) for z in ZDEF)
    return (f'<style>{_css()}</style><div class="bf-fig"><div class="bf-figin">{svg}{tips}</div></div>'
            f'{legend}')


VB_X, VB_Y, VB_W, VB_H = -8, -4, W + 16, H + 8


def _tip(z, measured, estimated):
    """Tooltip HTML (đặt tuyệt đối trên hình theo % toạ độ) cho một vùng."""
    _, _, _, side, ly = ZDEF[z]
    below = ly < 470
    top = (ly + 24 if below else ly - 24) - VB_Y
    pos = f"top:{top / VB_H * 100:.1f}%;" + ("" if below else "transform:translateY(-100%);")
    if side == "L":
        pos += f"left:{(CX - 214 - VB_X) / VB_W * 100:.1f}%;"
    else:
        pos += f"right:{(VB_W - (CX + 214 - VB_X)) / VB_W * 100:.1f}%;"
    return f'<div class="bf-tip2 tip-{z}" style="{pos}">{tip_inner(z, measured, estimated)}</div>'


def tip_inner(z, measured=None, estimated=None):
    """Nội dung tooltip của một vùng đo (dùng cho hình người và ô số đo)."""
    measured, estimated = measured or {}, estimated or {}
    what = ZONE_DESC[z][0]
    kind = "Số đo vòng" if ZONE_KIND[z] == "circ" else "Số đo dài"
    if z in measured:
        val = f"<b>{_fmt(measured[z])} cm</b> · đã đo"
    elif z in estimated:
        val = f"<b>≈ {_fmt(estimated[z])} cm</b> · ước lượng"
    else:
        val = "<b>Chưa đo</b>"
    return (f'<div class="t1">{escape(ZONE_LABEL[z])}<span>{kind}</span></div><div class="t2">{val}</div>'
            f'<div class="t3">{escape(what)}</div>')


def chip_tip(z, measured=None, estimated=None):
    """Tooltip gắn trong ô số đo ở danh sách: hiện ngay trên ô khi rê chuột."""
    return f'<div class="bf-ctip">{tip_inner(z, measured, estimated)}</div>'


def _css():
    glow = "opacity:1;stroke-width:3;filter:drop-shadow(0 0 5px rgba(79,70,229,.55));"
    base = (
        ".bf-fig{display:flex;justify-content:center}"
        ".bf-fig svg{width:100%;max-width:460px;height:auto;overflow:visible}"
        ".bf-figin{position:relative;width:100%;max-width:460px}"
        ".bf-tip2{position:absolute;z-index:20;width:225px;max-width:62%;padding:.6rem .75rem;"
        "border-radius:12px;background:#111827;color:#E5E7EB;font-size:.76rem;line-height:1.45;"
        "box-shadow:0 10px 28px rgba(17,24,39,.28);opacity:0;visibility:hidden;pointer-events:none;"
        "transition:opacity .15s}"
        ".bf-tip2 .t1{font-weight:700;color:#fff;font-size:.86rem;display:flex;justify-content:space-between;gap:.5rem}"
        ".bf-tip2 .t1 span{font-weight:500;color:#A5B4FC;font-size:.7rem;white-space:nowrap}"
        ".bf-tip2 .t2{margin:.15rem 0 .3rem;color:#C7D2FE}.bf-tip2 .t2 b{color:#fff}"
        ".bf-tip2 .t4{margin-top:.3rem;color:#9CA3AF}"
        ".bf-fig svg{display:block}"
        ".bf-fig .z{cursor:pointer;transition:opacity .15s}"
        ".bf-fig .hl,.bf-fig .bg,.bf-fig .ld{transition:all .15s}"
        ".bf-fig .bg{pointer-events:all}"
        f".bf-fig .z:hover .hl{{{glow}}}"
        ".bf-fig .z:hover ellipse.hl,.bf-fig .z:hover polygon.hl{fill-opacity:.35}"
        ".bf-fig .z:hover .bg{fill-opacity:1;stroke-opacity:.6}"
        ".bf-fig .z:hover .ld{stroke:#4F46E5;stroke-width:1.6}"
        ".bf-fig svg:has(.z:hover) .z:not(:hover){opacity:.3}"
        ".bf-fig-legend{display:flex;gap:1rem;justify-content:center;font-size:.78rem;color:var(--bf-muted);"
        "margin-top:.3rem}"
        ".bf-fig-legend i{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:.35rem;"
        "vertical-align:-1px}"
        ".bf-chip{transition:all .15s;position:relative}"
        ".bf-chips{overflow:visible}"
        ".bf-ctip{position:absolute;z-index:30;left:50%;bottom:calc(100% + 8px);transform:translate(-50%,4px);"
        "width:240px;padding:.6rem .75rem;border-radius:12px;background:#111827;color:#E5E7EB;font-size:.76rem;"
        "line-height:1.45;box-shadow:0 10px 28px rgba(17,24,39,.28);opacity:0;visibility:hidden;"
        "pointer-events:none;transition:opacity .15s,transform .15s;text-align:left}"
        ".bf-ctip:after{content:'';position:absolute;top:100%;left:50%;margin-left:-6px;border:6px solid transparent;"
        "border-top-color:#111827}"
        ".bf-chip:hover .bf-ctip{opacity:1;visibility:visible;transform:translate(-50%,0)}"
        ".bf-ctip .t1,.bf-tip2 .t1{font-weight:700;color:#fff;font-size:.86rem;display:flex;"
        "justify-content:space-between;gap:.5rem}"
        ".bf-ctip .t1 span{font-weight:500;color:#A5B4FC;font-size:.7rem;white-space:nowrap}"
        ".bf-ctip .t2{margin:.15rem 0 .3rem;color:#C7D2FE}.bf-ctip .t2 b{color:#fff}"
        ".bf-ctip .t4{margin-top:.3rem;color:#9CA3AF}"
    )
    # Liên kết hai chiều: ô số đo trong danh sách ↔ vùng trên hình
    lit, bg, dim, chip, tip = [], [], [], [], []
    for z in ZDEF:
        lit.append(f".stApp:has(.zc-{z}:hover) .bf-fig .z-{z} .hl")
        bg.append(f".stApp:has(.zc-{z}:hover) .bf-fig .z-{z} .bg")
        dim.append(f".stApp:has(.zc-{z}:hover) .bf-fig .z:not(.z-{z})")
        chip.append(f".stApp:has(.bf-fig .z-{z}:hover) .zc-{z}")
        tip.append(f".bf-fig .z-{z}:hover ~ .tip-{z},.bf-figin:has(.z-{z}:hover) .tip-{z}")
    return (base + ",".join(lit) + "{" + glow + "}" + ",".join(bg) + "{fill-opacity:1;stroke-opacity:.6}"
            + ",".join(dim) + "{opacity:.3}" + ",".join(chip)
            + "{border-color:#818CF8;background:#EEF2FF;box-shadow:0 0 0 3px rgba(79,70,229,.12)}"
            + ",".join(tip) + "{opacity:1;visibility:visible}")
