"""Hình phẳng (flat-lay) của bộ đồ: áo trong, áo khoác, quần, giày/dép, tô đúng màu (SVG).

Có đổ bóng, chuyển sắc theo nếp vải, đường may, túi, cúc, cổ áo, bo tay/gấu… thay đổi theo
loại đồ (áo thun, polo, sơ mi, ba lỗ, len, hoodie, áo khoác, blazer; jean, kaki, âu, jogger, short;
giày, dép) và kiểu dáng (slim, oversize, ống côn, ống suông…).
"""
import itertools

from .colors import LAYERS, info, shade
from .config import CATEGORIES

CX = 120
_ids = itertools.count(1)

# ---------- kích thước theo kiểu dáng ----------
# áo: (vai, thân, dài, trễ nách)
TOP_DIMS = {"muscle": (40, 34, 172, 0), "slim": (41, 37, 174, 0), "regular": (42, 40, 176, 0),
            "relaxed": (45, 44, 178, 2), "oversize": (50, 49, 186, 6), "boxy": (48, 48, 164, 3)}
# quần: (hông, gối ngoài, gối trong, gấu ngoài, gấu trong)
PANT_DIMS = {"skinny": (41, 34, 8, 30, 13), "slim": (42, 37, 6, 34, 10), "tapered": (43, 39, 5, 33, 12),
             "straight": (43, 41, 4, 41, 5), "regular": (44, 43, 3, 43, 4), "bootcut": (42, 37, 6, 45, 2),
             "flare": (42, 36, 7, 52, 0), "wide": (47, 49, 1, 52, 1), "baggy": (50, 50, 1, 46, 3),
             "jogger": (44, 40, 5, 33, 12)}
SHORT_DIMS = {"slim": (42, 42, 6), "regular": (44, 46, 4), "wide": (47, 50, 2), "baggy": (50, 52, 2)}
DEFAULT_PANT = {"quan_jean": "straight", "quan": "regular", "quan_au": "straight", "jogger": "jogger",
                "quan_short": "regular"}
# Tỉ lệ thật: quần dài (cạp → gấu ≈ 100 cm) dài gần gấp 1,5 lần áo (vai → gấu ≈ 70 cm)
WAIST_Y, CROTCH_Y, KNEE_Y, HEM_Y, SHORT_HEM_Y = 170, 240, 300, 392, 266
SHOE_Y = 398


# ---------- tiện ích vẽ ----------
def _pt(p, m=1):
    return f"{CX + m * p[0]:.1f},{p[1]:.1f}"


def _d(cmds, m=1):
    out = []
    for c in cmds:
        if c[0] == "Z":
            out.append("Z")
        else:
            out.append(c[0] + " ".join(_pt(p, m) for p in c[1:]))
    return " ".join(out)


def _sym(segs):
    """Nửa phải (dx, y) từ điểm giữa phía trên xuống điểm giữa phía dưới → đường kín đối xứng."""
    d, prev, pairs = [f"M{_pt(segs[0][1])}"], segs[0][1], []
    for s in segs[1:]:
        pairs.append((prev, s))
        prev = s[-1]
        d.append(f"L{_pt(s[1])}" if s[0] == "L" else f"C{_pt(s[1])} {_pt(s[2])} {_pt(s[3])}")
    for p0, s in reversed(pairs):
        d.append(f"L{_pt(p0, -1)}" if s[0] == "L" else f"C{_pt(s[2], -1)} {_pt(s[1], -1)} {_pt(p0, -1)}")
    return " ".join(d) + " Z"


def _edge(c):
    return shade(c, 0.62) if info(c)["L"] > 30 else shade(c, 1.7)


def _light(c):
    return info(c)["L"] > 72


class _Canvas:
    def __init__(self):
        self.uid = f"fl{next(_ids)}"
        self.defs, self.g, self.n = [], [], 0
        self.defs.append(
            f'<filter id="{self.uid}sh" x="-15%" y="-10%" width="130%" height="125%">'
            f'<feDropShadow dx="0" dy="1.6" stdDeviation="1.7" flood-color="#1F2937" flood-opacity=".22"/></filter>')

    def grad(self, c):
        self.n += 1
        gid = f"{self.uid}g{self.n}"
        self.defs.append(
            f'<linearGradient id="{gid}" x1="0" y1="0" x2="1" y2="0">'
            f'<stop offset="0" stop-color="{shade(c, .88)}"/><stop offset=".3" stop-color="{shade(c, 1.07)}"/>'
            f'<stop offset=".68" stop-color="{c}"/><stop offset="1" stop-color="{shade(c, .82)}"/></linearGradient>')
        return f"url(#{gid})"

    def shape(self, d, c, sw=1.1, shadow=True, gradient=True):
        f = self.grad(c) if gradient else c
        flt = f' filter="url(#{self.uid}sh)"' if shadow else ""
        self.g.append(f'<path d="{d}" fill="{f}" stroke="{_edge(c)}" stroke-width="{sw}" '
                      f'stroke-linejoin="round"{flt}/>')

    def flat(self, d, c, sw=0.9, edge=None):
        self.g.append(f'<path d="{d}" fill="{c}" stroke="{edge or _edge(c)}" stroke-width="{sw}" '
                      f'stroke-linejoin="round"/>')

    def line(self, d, color, w=1.0, op=1.0, dash=None):
        da = f' stroke-dasharray="{dash}"' if dash else ""
        self.g.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-opacity="{op}" '
                      f'stroke-linecap="round" stroke-linejoin="round"{da}/>')

    def stitch(self, d, color, op=.6, w=.7):
        self.line(d, color, w, op, "2.2 1.6")

    def fold(self, d, c, op=.32):
        self.line(d, shade(c, .66), 1.0, op)

    def shine(self, d, op=.22):
        self.line(d, "#FFFFFF", 1.2, op)

    def rib(self, d, c, width):
        """Dải bo gân (cổ, tay, gấu): nền + vân gân bằng nét đứt dày."""
        self.line(d, shade(c, .93), width, 1)
        self.line(d, shade(c, .78), width * .8, .45, ".7 1.5")

    def dot(self, x, y, r, c, edge=None):
        self.g.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{c}" stroke="{edge or _edge(c)}" '
                      f'stroke-width=".6"/>')

    def ghost(self, d):
        self.g.append(f'<path d="{d}" fill="none" stroke="#C7CDDA" stroke-width="1.3" stroke-dasharray="4 3"/>')

    def mask(self, d):
        mid = f"{self.uid}m{len(self.defs)}"
        self.defs.append(f'<mask id="{mid}" maskUnits="userSpaceOnUse" x="0" y="0" width="240" height="400">'
                         f'<rect x="0" y="0" width="240" height="400" fill="#fff"/><path d="{d}" fill="#000"/></mask>')
        return mid


# ---------- áo ----------
def _top_path(sleeve, sx, bx, ln, drop, sleeve_end=160):
    if sleeve == "none":
        segs = [("M", (0, 64)), ("C", (10, 64), (16, 52), (18, 40)), ("L", (28, 40)),
                ("C", (28, 62), (34, 80), (bx, 92))]
    else:
        segs = [("M", (0, 52)), ("C", (8, 52), (14, 47), (16, 40)), ("L", (sx, 46))]
        if sleeve == "body":          # chỉ phần thân (áo mặc bên trong áo khoác)
            segs += [("C", (sx + 2, 60), (bx + 1, 80), (bx, 92))]
        elif sleeve == "short":
            segs += [("L", (sx + 24, 80)), ("L", (sx + 12, 90 + drop)), ("L", (bx, 92 + drop))]
        else:
            se = sleeve_end
            segs += [("C", (sx + 10, 60), (sx + 20, 120), (sx + 22, se)), ("L", (sx + 10, se + 3)),
                     ("C", (sx + 8, se - 30), (bx + 2, 110), (bx, 94 + drop))]
    segs += [("C", (bx + 1, 122), (bx, 150), (bx, ln)), ("L", (0, ln))]
    return _sym(segs)


def _cuff_line(sx, se):
    return [("M", (sx + 21.4, se - 4)), ("L", (sx + 10.2, se - 1.4))]


def _inner_top(cv, it, under_outer=False):
    c, c2, cat = it["c1"], it.get("c2"), it.get("cat") or "ao"
    spec = CATEGORIES.get(cat, {})
    sleeve = spec.get("sleeve", "short")
    style = "regular" if under_outer else (it.get("style") if it.get("style") in TOP_DIMS else "regular")
    sx, bx, ln, drop = TOP_DIMS[style]
    rib_c = c2 or shade(c, .9)
    st_c = _edge(c)

    if cat == "hoodie":
        _hood(cv, c)
    if under_outer:                   # tay áo nằm trong tay áo khoác: chỉ vẽ phần thân
        sx, bx = 40, 38
        if sleeve != "none":
            sleeve = "body"
    cv.shape(_top_path(sleeve, sx, bx, ln, drop), c)
    # nếp vải: nách, eo, khuỷu
    for m in (1, -1):
        cv.fold(_d([("M", (bx - 2, 98 + drop)), ("Q", (bx - 8, 104 + drop), (bx - 12, 104 + drop))], m), c)
        cv.fold(_d([("M", (bx - 3, 140)), ("Q", (bx - 10, 146), (bx - 16, 145))], m), c, .22)
    cv.shine(_d([("M", (-bx + 10, 70)), ("Q", (-bx + 8, 120), (-bx + 12, ln - 12))]), .16)
    # gấu áo
    if cat in ("hoodie", "ao_len"):
        cv.rib(_d([("M", (-bx + .6, ln - 3.5)), ("L", (bx - .6, ln - 3.5))]), c if not c2 else c2, 7)
    else:
        cv.stitch(_d([("M", (-bx + 2, ln - 3)), ("L", (bx - 2, ln - 3))]), st_c)

    # tay áo
    for m in (1, -1):
        if sleeve == "short":
            hem = _d([("M", (sx + 21.6, 82)), ("L", (sx + 11, 90.6 + drop * .9))], m)
            if spec.get("collar") and c2:
                cv.line(hem, c2, 3.4)
            else:
                cv.stitch(hem, st_c)
            cv.fold(_d([("M", (sx + 6, 60)), ("Q", (sx + 12, 68), (sx + 14, 76))], m), c, .25)
        elif sleeve == "long":
            if cat in ("ao_len", "hoodie"):
                cv.rib(_d(_cuff_line(sx, 160), m), c2 or c, 7)
            else:   # măng sét sơ mi
                cv.line(_d(_cuff_line(sx, 160), m), shade(c, .9) if not c2 else c2, 6)
                cv.line(_d([("M", (sx + 21.6, 152)), ("L", (sx + 10.4, 155))], m), st_c, .7, .5)
                cv.dot(CX + m * (sx + 16), 157.2, 1.1, shade(c, .96) if not _light(c) else "#E5E7EB")
            cv.fold(_d([("M", (sx + 13, 108)), ("Q", (sx + 18, 114), (sx + 19, 120))], m), c, .3)

    # cổ áo
    neck_back = f"M{CX - 16},40 Q{CX},47 {CX + 16},40 Z"
    if sleeve == "none":
        cv.line(_d([("M", (-18, 40)), ("C", (-16, 52), (-10, 64), (0, 64)), ("C", (10, 64), (16, 52), (18, 40))]),
                rib_c, 2.6)
        for m in (1, -1):
            cv.line(_d([("M", (28, 40)), ("C", (28, 62), (34, 80), (bx, 92))], m), rib_c, 2.4)
    elif cat == "polo":
        cv.flat(neck_back, shade(c, .72), .6)
        cv.flat(f"M{CX - 5},44 L{CX + 5},44 L{CX + 5},82 L{CX - 5},82 Z", shade(c, .97), .7)
        cv.stitch(f"M{CX - 3},48 L{CX - 3},80 M{CX + 3},48 L{CX + 3},80", st_c, .45)
        for y in (60, 72):
            cv.dot(CX, y, 1.4, "#F3F4F6" if not _light(c) else shade(c, .85))
        for m in (1, -1):
            cv.flat(_d([("M", (1, 46)), ("L", (17, 37.5)), ("L", (21, 43)), ("L", (7, 60)), ("Z",)], m), rib_c, .8)
    elif cat == "so_mi":
        cv.flat(neck_back, shade(c, .8), .6)
        cv.line(f"M{CX - 4},52 L{CX - 4},{ln} M{CX + 4},52 L{CX + 4},{ln}", st_c, .7, .55)
        for y in range(64, ln - 4, 20):
            cv.dot(CX, y, 1.3, "#F3F4F6" if not _light(c) else shade(c, .82))
        cv.flat(f"M{CX + 14},78 L{CX + 30},78 L{CX + 30},94 Q{CX + 22},97 {CX + 14},94 Z", c, .7)
        cv.stitch(f"M{CX + 14},81 L{CX + 30},81", st_c, .5)
        for m in (1, -1):
            cv.flat(_d([("M", (1, 45)), ("L", (16, 37)), ("L", (16.5, 44)), ("L", (5, 59)), ("Z",)], m),
                    c2 or shade(c, .97), .8)
    elif cat == "hoodie":
        cv.flat(neck_back, shade(c, .6), .6)
        cv.line(_d([("M", (-16, 40)), ("C", (-14, 47), (-8, 52), (0, 52)), ("C", (8, 52), (14, 47), (16, 40))]),
                shade(c, .88), 3)
        _drawstrings(cv, c2 or ("#F3F4F6" if not _light(c) else "#9CA3AF"))
        cv.flat(f"M{CX - 26},{ln - 46} L{CX + 26},{ln - 46} L{CX + 32},{ln - 12} L{CX - 32},{ln - 12} Z",
                shade(c, .96), .8)
        cv.stitch(f"M{CX - 25},{ln - 43} L{CX + 25},{ln - 43}", st_c, .45)
    else:   # áo thun, áo len: cổ tròn bo gân
        cv.flat(neck_back, shade(c, .72), .6)
        cv.rib(_d([("M", (-16, 40)), ("C", (-14, 47), (-8, 52), (0, 52)), ("C", (8, 52), (14, 47), (16, 40))]),
               rib_c if c2 else c, 4.2 if cat == "ao_len" else 3.2)


def _hood(cv, c):
    cv.shape(f"M{CX - 25},48 C{CX - 30},22 {CX - 16},10 {CX},10 C{CX + 16},10 {CX + 30},22 {CX + 25},48 Z", c)
    cv.flat(f"M{CX - 16},44 C{CX - 18},28 {CX - 9},20 {CX},20 C{CX + 9},20 {CX + 18},28 {CX + 16},44 Z",
            shade(c, .62), .6)


def _drawstrings(cv, color):
    for m in (1, -1):
        cv.line(_d([("M", (5, 52)), ("Q", (6.5, 66), (7, 82))], m), color, 1.4)
        cv.line(_d([("M", (7, 80)), ("L", (7.2, 86))], m), shade(color, .75), 2.2)


def _outer(cv, it, has_inner):
    c, c2, cat = it["c1"], it.get("c2"), it.get("cat") or "ao_khoac"
    sx, bx = 46, 45
    ln = 186 if cat == "blazer" else 182
    se = 164
    rib_c = c2 or shade(c, .84)
    st_c = _edge(c)
    if cat == "hoodie":
        _hood(cv, c)
    path = _top_path("long", sx, bx, ln, 0, sleeve_end=se)

    if cat == "blazer":
        opening = f"M{CX - 16},40 L{CX + 16},40 L{CX + 1.5},118 L{CX - 1.5},118 Z"
    else:
        opening = f"M{CX - 9},44 L{CX + 9},44 L{CX + 11},{ln + 2} L{CX - 11},{ln + 2} Z"
    open_front = has_inner or cat == "blazer"
    if open_front:
        mid = cv.mask(opening)
        cv.g.append(f'<g mask="url(#{mid})">')
    cv.shape(path, c)
    for m in (1, -1):     # đường may vai, nếp khuỷu
        cv.line(_d([("M", (16, 41)), ("L", (sx, 46))], m), st_c, .6, .45)
        cv.fold(_d([("M", (sx + 14, 104)), ("Q", (sx + 19, 112), (sx + 20, 122))], m), c, .3)
        cv.fold(_d([("M", (bx - 2, 100)), ("Q", (bx - 9, 106), (bx - 13, 106))], m), c, .28)
    cv.shine(_d([("M", (-bx + 9, 66)), ("Q", (-bx + 7, 120), (-bx + 11, ln - 14))]), .15)

    if cat == "blazer":
        for m in (1, -1):
            cv.flat(_d([("M", (16, 40)), ("L", (22, 43)), ("L", (29, 71)), ("L", (24.5, 72.5)), ("L", (27, 79)),
                        ("L", (1.6, 118)), ("Z",)], m), c2 or shade(c, .92), .8)
            cv.flat(_d([("M", (18, 148)), ("L", (38, 148)), ("L", (38, 154)), ("L", (18, 154)), ("Z",)], m),
                    shade(c, .94), .7)
            for k in range(3):
                cv.dot(CX + m * (sx + 15 + k * 1.8), se - 6 + k * .6, .9, shade(c, .55))
        cv.line(f"M{CX},118 L{CX},{ln - 4}", st_c, .8, .7)
        cv.flat(f"M{CX + 20},92 L{CX + 35},91 L{CX + 35},94.5 L{CX + 20},95.5 Z", shade(c, .86), .6)
        for y in (128, 148):
            cv.dot(CX + 1.5, y, 2.1, shade(c, .5) if _light(c) else shade(c, 1.4))
        for m in (1, -1):
            cv.stitch(_d([("M", (sx + 21.4, se - 2)), ("L", (sx + 10.3, se + .8))], m), st_c, .5)
    else:
        # bo cổ, bo tay, bo gấu (bomber / hoodie khoá kéo)
        cv.rib(f"M{CX - bx + .5},{ln - 3.5} L{CX + bx - .5},{ln - 3.5}", rib_c if c2 or cat != "hoodie" else c, 7)
        for m in (1, -1):
            cv.rib(_d(_cuff_line(sx, se + 1), m), rib_c if c2 or cat != "hoodie" else c, 7)
            cv.line(_d([("M", (24, 132)), ("L", (33, 152))], m), shade(c, .7), 2.6)   # túi xẻ chéo
            cv.line(_d([("M", (24, 132)), ("L", (33, 152))], m), shade(c, 1.15), .6, .6)
            if cat != "hoodie":
                cv.line(_d([("M", (9, 46)), ("C", (12, 40), (16, 37.5), (20, 39))], m), rib_c, 5)
        if cat == "hoodie":
            _drawstrings(cv, c2 or ("#F3F4F6" if not _light(c) else "#9CA3AF"))
        zx = 9.6 if open_front else 0
        for m in ((1, -1) if open_front else (1,)):
            cv.line(_d([("M", (zx, 46)), ("L", (zx + (1.4 if open_front else 0), ln - 7))], m), "#9CA3AF", 2, .95,
                    "1 1.1")
    if open_front:
        cv.g.append("</g>")


# ---------- quần ----------
def _pants_path(cat, style):
    if CATEGORIES.get(cat, {}).get("length") == "short":
        hip, ho, hi = SHORT_DIMS.get(style, SHORT_DIMS["regular"])
        segs = [("M", (0, WAIST_Y)), ("L", (39, WAIST_Y)), ("C", (41, 182), (hip, 196), (hip, 208)),
                ("C", (hip, 228), (ho, 244), (ho, SHORT_HEM_Y)), ("L", (hi, SHORT_HEM_Y)),
                ("C", (hi, 256), (3, 246), (0, CROTCH_Y))]
        return _sym(segs), (hip, ho, ho, hi, hi), SHORT_HEM_Y
    dims = PANT_DIMS[style if style in PANT_DIMS else DEFAULT_PANT.get(cat, "regular")]
    hip, ko, ki, ho, hi = dims
    segs = [("M", (0, WAIST_Y)), ("L", (39, WAIST_Y)), ("C", (41, 182), (hip, 196), (hip, 208)),
            ("C", (hip, 246), (ko, 272), (ko, KNEE_Y)), ("L", (ho, HEM_Y)), ("L", (hi, HEM_Y)), ("L", (ki, KNEE_Y)),
            ("C", (ki - 1, 270), (3, 250), (0, CROTCH_Y))]
    return _sym(segs), dims, HEM_Y


def _pants(cv, it):
    c, c2, cat = it["c1"], it.get("c2"), it.get("cat") or "quan"
    style = it.get("style") or DEFAULT_PANT.get(cat, "regular")
    if cat == "jogger" and style not in PANT_DIMS:
        style = "jogger"
    path, (hip, ko, ki, ho, hi), hem_y = _pants_path(cat, style)
    short = hem_y == SHORT_HEM_Y
    jean = cat == "quan_jean"
    jog = cat == "jogger" or style == "jogger"
    st_c = c2 if (jean and c2) else ("#D49A4A" if jean else _edge(c))
    st_op = .9 if jean else .55

    cv.shape(path, c)
    # nếp vải và ánh sáng
    for m in (1, -1):
        if not short:
            cv.fold(_d([("M", (ko - 4, KNEE_Y + 2)), ("Q", (ko - 10, KNEE_Y + 6), (ko - 14, KNEE_Y + 5))], m), c, .3)
            cv.fold(_d([("M", (ki + 2, KNEE_Y - 6)), ("Q", (ki + 7, KNEE_Y - 2), (ki + 10, KNEE_Y - 3))], m), c, .22)
            cv.shine(_d([("M", ((hip + ki) / 2 + 2, 214)), ("L", ((ho + hi) / 2 + 2, hem_y - 14))], m), .13)
        if jean:
            for k in range(3):
                y0 = 224 + k * 4
                cv.shine(_d([("M", (6, y0)), ("Q", (14, y0 - 3), (24 - k * 2, y0 - 2))], m), .3)
    # cạp quần
    if jog:
        cv.flat(f"M{CX - 39},{WAIST_Y} L{CX + 39},{WAIST_Y} L{CX + 39.6},{WAIST_Y + 13} L{CX - 39.6},{WAIST_Y + 13} Z",
                shade(c, .93), .8)
        cv.line(f"M{CX - 38},{WAIST_Y + 6.5} L{CX + 38},{WAIST_Y + 6.5}", shade(c, .72), 11, .35, ".6 2.4")
        _drawstrings_pants(cv, c2 or ("#F3F4F6" if not _light(c) else "#6B7280"))
    else:
        cv.flat(f"M{CX - 39},{WAIST_Y} L{CX + 39},{WAIST_Y} L{CX + 39.5},{WAIST_Y + 10} L{CX - 39.5},{WAIST_Y + 10} Z",
                shade(c, .95), .8)
        cv.stitch(f"M{CX - 38},{WAIST_Y + 8} L{CX + 38},{WAIST_Y + 8}", st_c, st_op)
        for dx in (-33, -13, 13, 33):
            cv.flat(f"M{CX + dx - 1.7},{WAIST_Y - 1.2} L{CX + dx + 1.7},{WAIST_Y - 1.2} "
                    f"L{CX + dx + 1.7},{WAIST_Y + 12} L{CX + dx - 1.7},{WAIST_Y + 12} Z", shade(c, .9), .6)
        cv.dot(CX, WAIST_Y + 5, 2.3, "#B08D57" if jean else shade(c, .7))
        # khoá quần: đường may chữ J
        cv.line(f"M{CX},{WAIST_Y + 10} L{CX},{CROTCH_Y - 2}", _edge(c), .9, .7)
        cv.stitch(f"M{CX + 7},{WAIST_Y + 11} L{CX + 7},{WAIST_Y + 42} Q{CX + 7},{WAIST_Y + 52} {CX},{WAIST_Y + 56}",
                  st_c, st_op)
    # túi
    for m in (1, -1):
        if jean:
            pk = _d([("M", (20, WAIST_Y + 10)), ("C", (22, WAIST_Y + 24), (31, WAIST_Y + 31), (hip - .5, WAIST_Y + 33))],
                    m)
            cv.line(pk, _edge(c), .9, .7)
            cv.stitch(_d([("M", (17.5, WAIST_Y + 10)), ("C", (19.5, WAIST_Y + 27), (30, WAIST_Y + 35),
                                                        (hip - .5, WAIST_Y + 36.5))], m), st_c, st_op)
        elif jog:
            cv.line(_d([("M", (hip - 6, WAIST_Y + 18)), ("L", (hip - .5, WAIST_Y + 40))], m), _edge(c), 1, .6)
        else:
            cv.line(_d([("M", (24, WAIST_Y + 10)), ("L", (hip - .5, WAIST_Y + 34))], m), _edge(c), .9, .65)
            cv.stitch(_d([("M", (22, WAIST_Y + 10)), ("L", (hip - .5, WAIST_Y + 37))], m), st_c, st_op * .8)
    if jean:   # túi nhỏ
        cv.stitch(f"M{CX - 30},{WAIST_Y + 12} L{CX - 30},{WAIST_Y + 21} L{CX - 21},{WAIST_Y + 20}", st_c, st_op)
    if cat == "quan_au" and not short:   # ly quần
        for m in (1, -1):
            cv.line(_d([("M", (21, WAIST_Y + 12)), ("L", ((ho + hi) / 2, hem_y - 2))], m), shade(c, 1.18), .8, .5)
            cv.line(_d([("M", (21.6, WAIST_Y + 12)), ("L", ((ho + hi) / 2 + .6, hem_y - 2))], m), shade(c, .7), .6, .4)
    # gấu quần
    for m in (1, -1):
        if jog and not short:
            cv.rib(_d([("M", (hi + .6, hem_y - 4.5)), ("L", (ho - .6, hem_y - 4.5))], m), c, 9)
            for k in range(3):
                y0 = hem_y - 16 - k * 5
                cv.fold(_d([("M", (hi + 2, y0)), ("Q", ((ho + hi) / 2, y0 + 3), (ho - 2, y0))], m), c, .3)
        else:
            cv.stitch(_d([("M", (hi + 1, hem_y - 3.5)), ("L", (ho - 1, hem_y - 3.5))], m), st_c, st_op)


def _drawstrings_pants(cv, color):
    for m in (1, -1):
        cv.line(_d([("M", (3, WAIST_Y + 8)), ("Q", (5, WAIST_Y + 18), (4, WAIST_Y + 30))], m), color, 1.4)
        cv.line(_d([("M", (4, WAIST_Y + 28)), ("L", (4, WAIST_Y + 34))], m), shade(color, .7), 2.2)


# ---------- giày dép ----------
SNEAKER = "M2,24 L2,10 Q2,3 9,3 L16,5 Q22,10 29,11 Q41,12 46,18.5 Q48.5,22 47.5,24 Z"
SNEAKER_SOLE = "M0,23 L48.5,23 Q50.5,23.4 49.6,27 Q48.6,30 44,30 L3,30 Q0,30 0,27 Z"
SANDAL_BED = "M0,26.5 L48,26.5 Q50,26.8 49.2,29.2 Q48.6,30.6 45,30.6 L2.5,30.6 Q0,30.6 0,28.6 Z"


def _shoe(cv, it, m):
    c, c2, cat = it["c1"], it.get("c2"), it.get("cat") or "giay"
    tf = (f'translate({CX + 4},{SHOE_Y})' if m == 1 else f'translate({CX - 4},{SHOE_Y}) scale(-1,1)')
    cv.g.append(f'<g transform="{tf}">')
    if cat == "dep":
        cv.shape(SANDAL_BED, c2 or shade(c, .78), .8, gradient=False)
        cv.line("M3,29.6 L46,29.6", shade(c2 or shade(c, .78), .6), .8, .6)
        cv.line("M12,26.5 Q15,13 24,13 Q31,13 33,26.5", c, 5.5)
        cv.line("M12,26.5 Q15,13 24,13 Q31,13 33,26.5", shade(c, .7), .7, .55)
        cv.line("M2.5,26.5 Q3,19 8,18", c, 3.2)
    else:
        sole = c2 if (c2 and _light(c2)) else ("#F1F1EE" if not _light(c) else shade(c, .86))
        cv.shape(SNEAKER, c, .9)
        cv.flat(SNEAKER_SOLE, sole, .8)
        cv.line("M1.5,29 L45,29", shade(sole, .55), 1.2, .7)
        cv.line("M3,9 Q4,5 9,5 L15.5,7", shade(c, .55) if _light(c) else shade(c, 1.5), 1.4, .8)
        cv.line("M36,12.4 Q43.5,14 46.5,20.5", _edge(c), .8, .6)
        cv.stitch("M4,20.5 L45,20.5", _edge(c), .45)
        if c2 and c2 != sole:
            cv.line("M9,19.5 Q21,17 34,11.5", c2, 2.2)
        lace = "#FFFFFF" if not _light(c) else shade(c, .7)
        for k in range(3):
            x = 18 + k * 4.2
            cv.line(f"M{x},{8 + k * .9} L{x + 3.2},{11.6 + k * .5}", lace, 1.1, .95)
        cv.line("M2,8 L2,16", shade(c, .75), 2, .8)   # quai gót
    cv.g.append("</g>")


# ---------- ghép ----------
def _get(layers, l):
    it = layers.get(l)
    return it if it and it.get("c1") else None


def flatlay_svg(layers, width=220):
    """Hình phẳng của bộ đồ (áo khoác, áo trong, quần, giày) tô đúng màu. Trả về chuỗi SVG."""
    inner, outer, bottom, shoe = (_get(layers, l) for l in LAYERS)
    cv = _Canvas()

    if bottom:
        _pants(cv, bottom)
    else:
        cv.ghost(_pants_path("quan", "regular")[0])

    cv.g.append(f'<ellipse cx="{CX}" cy="{SHOE_Y + 31}" rx="64" ry="3.4" fill="#111827" fill-opacity=".08"/>')
    if shoe:
        for m in (1, -1):
            _shoe(cv, shoe, m)
    else:
        for m in (1, -1):
            tf = f'translate({CX + 4},{SHOE_Y})' if m == 1 else f'translate({CX - 4},{SHOE_Y}) scale(-1,1)'
            cv.g.append(f'<g transform="{tf}">')
            cv.ghost(SNEAKER)
            cv.g.append("</g>")

    if inner:
        _inner_top(cv, inner, under_outer=bool(outer))
    if outer:
        _outer(cv, outer, has_inner=bool(inner))
    if not inner and not outer:
        cv.ghost(_top_path("short", *TOP_DIMS["regular"]))

    h = int(width * 434 / 180)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="30 4 180 434" width="{width}" height="{h}" '
            f'role="img"><defs>{"".join(cv.defs)}</defs>{"".join(cv.g)}</svg>')
