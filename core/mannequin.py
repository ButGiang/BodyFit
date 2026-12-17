"""Ma-nơ-canh 3D tham số theo số đo + lớp quần áo theo kiểu dáng (Plotly Mesh3d).

Cơ thể dựng từ các mặt cắt (siêu elip) có chu vi đúng bằng số đo của bạn, nối mượt bằng
spline Catmull-Rom. Quần áo là lớp bọc ngoài, mỗi mặt cắt nới thêm độ dư của kiểu dáng /
bảng size. Hàm thuần numpy (trừ build_figure) → test được.
"""
import math

import numpy as np

from .config import CATEGORIES, STYLES
from .fit import bounds

RING = 48          # số điểm trên mỗi mặt cắt
SUB = 5            # số mặt cắt nội suy giữa 2 mặt cắt chính
SKIN = "#D9D3CC"
ARM_ANGLE = math.radians(7)
_PERIM = {}

# cột của mảng mặt cắt
POS, CX, CY, A, B, NEXP, EASE, FIT = range(8)


# ---------- hình học cơ bản ----------
def _unit_ring(k, n):
    t = np.linspace(0, 2 * np.pi, RING, endpoint=False)
    c, s = np.cos(t), np.sin(t)
    return np.sign(c) * np.abs(c) ** (2 / n), k * np.sign(s) * np.abs(s) ** (2 / n)


def perim(k, n=2.0):
    """Chu vi siêu elip có bán trục a = 1, b = k."""
    key = (round(k, 3), round(n, 2))
    if key not in _PERIM:
        x, y = _unit_ring(k, n)
        _PERIM[key] = float(np.sum(np.hypot(np.diff(np.append(x, x[0])), np.diff(np.append(y, y[0])))))
    return _PERIM[key]


def axes_from_circ(circ, k, n=2.0):
    a = circ / perim(k, n)
    return a, a * k


def sec(pos, circ=None, k=0.8, n=2.0, cx=0.0, cy=0.0, a=None, b=None, name=""):
    """Một mặt cắt chính. Cho chu vi (circ, tỉ lệ k) hoặc bán trục (a, b)."""
    if a is None:
        a, b = axes_from_circ(circ, k, n)
    return {"pos": pos, "cx": cx, "cy": cy, "a": a, "b": b, "n": n, "name": name}


def _arr(secs, ease=None, fit=None):
    ease, fit = ease or {}, fit or {}
    return np.array([[s["pos"], s["cx"], s["cy"], s["a"], s["b"], s["n"],
                      ease.get(s["name"], 0.0), fit.get(s["name"], 0.0)] for s in secs], float)


def densify(P, m=SUB):
    """Nội suy Catmull-Rom (vị trí nội suy tuyến tính để không bị gập)."""
    P = np.asarray(P, float)
    if len(P) < 2:
        return P
    out = []
    for i in range(len(P) - 1):
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
        for t in np.linspace(0, 1, m, endpoint=False):
            q = 0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                       + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)
            q[POS] = p1[POS] + (p2[POS] - p1[POS]) * t
            out.append(q)
    out.append(P[-1])
    out = np.array(out)
    out[:, A] = np.maximum(out[:, A], 0.2)
    out[:, B] = np.maximum(out[:, B], 0.2)
    out[:, FIT] = np.clip(out[:, FIT], -1, 1)
    return out


def interp_at(secs, pos):
    """Mặt cắt nội suy tuyến tính tại vị trí pos (secs sắp xếp tăng dần theo pos)."""
    pos = min(max(pos, secs[0]["pos"]), secs[-1]["pos"])
    for s0, s1 in zip(secs, secs[1:]):
        if s0["pos"] <= pos <= s1["pos"]:
            t = (pos - s0["pos"]) / ((s1["pos"] - s0["pos"]) or 1)
            out = {k: s0[k] + (s1[k] - s0[k]) * t for k in ("cx", "cy", "a", "b", "n")}
            return {**out, "pos": pos, "name": "_cut"}
    return dict(secs[-1], pos=pos, name="_cut")


def clip(secs, lo, hi):
    """Giữ đoạn [lo, hi] của chuỗi mặt cắt, thêm mặt cắt ở hai đầu."""
    inner = [dict(s) for s in secs if lo < s["pos"] < hi]
    return [interp_at(secs, lo), *inner, interp_at(secs, hi)]


def vertical(z):
    return np.array([0.0, 0.0, z]), np.array([1.0, 0, 0]), np.array([0, 1.0, 0])


def along(origin, d, u, v):
    origin, d, u, v = map(np.asarray, (origin, d, u, v))
    return lambda s: (origin + s * d, u, v)


class Mesh:
    def __init__(self):
        self.v, self.f, self.c = [], [], []
        self.n = 0

    def add(self, verts, faces, inten):
        self.v.append(verts)
        self.f.append(faces + self.n)
        self.c.append(inten)
        self.n += len(verts)

    def arrays(self):
        if not self.v:
            return None
        return np.vstack(self.v), np.vstack(self.f), np.concatenate(self.c)


def tube(mesh, rows, frame, scale=None, cap_start=False, cap_end=False, shift=(0, 0, 0)):
    """Dựng ống từ các mặt cắt đã nội suy. scale: hệ số phóng từng mặt cắt (quần áo)."""
    verts, inten, axis = [], [], []
    for i, r in enumerate(rows):
        base, u, v = frame(r[POS])
        x, y = _unit_ring(r[B] / r[A], r[NEXP])
        f = 1.0 if scale is None else scale[i]
        a = r[A] * f
        pts = base + (r[CX] + a * x)[:, None] * u + (r[CY] + a * y)[:, None] * v
        verts.append(pts)
        inten.append(np.full(RING, r[FIT]))
        axis.append(base + r[CX] * u + r[CY] * v)
    V = np.vstack(verts) + np.asarray(shift)
    faces = []
    j = np.arange(RING)
    j2 = (j + 1) % RING
    for i in range(len(rows) - 1):
        a0, a1 = i * RING + j, i * RING + j2
        b0, b1 = (i + 1) * RING + j, (i + 1) * RING + j2
        faces += [np.stack([a0, a1, b1], 1), np.stack([a0, b1, b0], 1)]
    F = np.vstack(faces)
    # giữ pháp tuyến hướng ra ngoài
    _, u, v = frame(rows[0][POS])
    if np.dot(np.cross(u, v), axis[-1] - axis[0]) < 0:
        F = F[:, [0, 2, 1]]
    C = np.concatenate(inten)
    extra_v, extra_f, extra_c = [], [], []
    for flag, idx in ((cap_start, 0), (cap_end, len(rows) - 1)):
        if not flag:
            continue
        ci = len(V) + len(extra_v)
        extra_v.append(axis[idx] + np.asarray(shift))
        extra_c.append(rows[idx][FIT])
        ring = idx * RING + j
        tri = np.stack([np.full(RING, ci), (idx * RING + j2), ring], 1)
        extra_f.append(tri if (idx == 0) == (F[0, 1] == 1) else tri[:, [0, 2, 1]])
    if extra_v:
        V = np.vstack([V, np.array(extra_v)])
        F = np.vstack([F, *extra_f])
        C = np.concatenate([C, np.array(extra_c)])
    mesh.add(V, F, C)


def ellipsoid(mesh, center, d, u, v, ra, rb, rc, shift=(0, 0, 0), steps=14):
    """Elipsoid dọc trục d (bán trục rc), mặt cắt theo u (ra) và v (rb)."""
    ts = np.linspace(-1, 1, steps)
    rows = []
    for t in ts:
        f = max(math.sqrt(max(1 - t * t, 0)), 0.04)
        rows.append([t * rc, 0, 0, ra * f, rb * f, 2.0, 0, 0])
    tube(mesh, np.array(rows), along(center, d, u, v), cap_start=True, cap_end=True, shift=shift)


# ---------- cơ thể ----------
def body_model(b):
    """Tính các mặt cắt chính của cơ thể từ số đo (cm). b phải có 'height'."""
    H = float(b["height"])
    g = lambda k, d: float(b.get(k) or d)
    chest = g("chest", 0.54 * H)
    waist = g("waist", chest - 12)
    hip = g("hip", waist + 14)
    neck = g("neck", 0.41 * chest)
    thigh = g("thigh", 0.58 * hip)
    knee = g("knee", 0.67 * thigh)
    calf = g("calf", 0.66 * thigh)
    bicep = g("bicep", 0.33 * chest)
    sleeve = g("sleeve", 0.355 * H)
    shoulder = g("shoulder", 0.26 * H)
    torso_len = g("torso", 0.365 * H)
    inseam = g("inseam", 0.45 * H)
    foot_len = g("foot_len", 0.152 * H)
    foot_w = g("foot_width", 0.385 * foot_len)
    wrist, ankle = 0.185 * chest, 0.62 * calf

    z_ankle = 0.039 * H
    z_crotch = min(max(inseam + z_ankle, 0.40 * H), 0.52 * H)
    z_knee = z_ankle + (z_crotch - z_ankle) * 0.57
    z_calf = z_knee - 0.075 * H
    z_hip = z_crotch + 0.035 * H
    z_waist, z_chest, z_arm = 0.60 * H, 0.72 * H, 0.745 * H
    z_sh, z_neck, z_necktop = 0.815 * H, 0.84 * H, 0.875 * H

    belly = waist / chest
    k_waist = 0.78 + max(0.0, belly - 0.85) * 0.8
    ca, cb = axes_from_circ(chest, 0.72, 2.4)
    sh_half = shoulder * 0.88 / 2
    ha, hb = axes_from_circ(hip, 0.78, 2.2)

    torso = [
        sec(z_crotch - 0.012 * H, a=ha * 0.62, b=hb * 0.6, n=2.2, cy=-0.004 * H, name="crotch_lo"),
        sec(z_crotch + 0.012 * H, a=ha * 0.97, b=hb * 0.96, n=2.2, cy=-0.005 * H, name="crotch"),
        sec(z_hip, hip, 0.78, 2.2, cy=-0.005 * H, name="hip"),
        sec((z_hip + z_waist) / 2, (hip + waist) / 2, 0.76, 2.2, cy=-0.002 * H, name="lowhip"),
        sec(z_waist, waist, k_waist, 2.2, cy=0.002 * H * max(belly - 0.85, 0) * 10, name="waist"),
        sec((z_waist + z_chest) / 2, (waist + chest) / 2, 0.73, 2.3, name="mid"),
        sec(z_chest, chest, 0.72, 2.4, cy=0.004 * H, name="chest"),
        sec(z_arm, a=ca * 1.02, b=cb * 0.97, n=2.5, cy=0.002 * H, name="armpit"),
        sec(z_sh - 0.012 * H, a=max(sh_half * 0.98, ca * 1.04), b=cb * 0.78, n=2.6, name="shoulder"),
        sec(z_sh + 0.01 * H, a=sh_half * 0.55, b=cb * 0.6, n=2.2, name="trap"),
        sec(z_neck, neck, 0.88, 2.0, name="neck"),
        sec(z_necktop, neck * 0.95, 0.9, 2.0, cy=0.003 * H, name="necktop"),
    ]

    ta, _ = axes_from_circ(thigh, 0.92)
    ka, _ = axes_from_circ(knee, 0.9)
    x_top, x_knee = ta * 0.98, max(ka * 1.15, ta * 0.72)
    x_hip = max(ha - ta * 1.08, ta * 0.7)
    x_ank = x_knee * 0.9
    _, calf_b = axes_from_circ(calf, 0.92)
    legs = [  # từ dưới lên
        sec(0.028 * H, ankle * 1.12, 0.9, cx=x_ank, cy=0.004 * H, name="ankle_lo"),
        sec(z_ankle + 0.01 * H, ankle, 0.9, cx=x_ank, name="ankle"),
        sec(0.12 * H, calf * 0.74, 0.9, cx=x_ank * 0.6 + x_knee * 0.4, cy=-0.1 * calf_b, name="shin"),
        sec(z_calf, calf, 0.92, cx=x_knee * 0.97, cy=-0.15 * calf_b, name="calf"),
        sec(z_knee, knee, 0.9, cx=x_knee, name="knee"),
        sec(z_knee + 0.045 * H, knee * 1.12, 0.9, cx=x_knee * 0.6 + x_top * 0.4, name="aboveknee"),
        sec((z_knee + z_crotch) / 2, thigh * 0.86, 0.92, cx=x_knee * 0.35 + x_top * 0.65, name="midthigh"),
        sec(z_crotch - 0.03 * H, thigh, 0.92, cx=x_top, name="thigh"),
        sec(z_crotch + 0.012 * H, thigh * 1.06, 0.9, cx=(x_top + x_hip) / 2, name="legtop"),
        sec(z_hip + 0.01 * H, thigh * 1.04, 0.85, cx=x_hip, name="legtop2"),
    ]

    br = bicep / (2 * math.pi)
    L = sleeve
    arm = [
        # đầu vai: thấp ngang đường vai, nằm gọn dưới mặt vai của thân
        sec(-0.022 * H, bicep * 0.45, 0.9, name="dome"),
        sec(-0.014 * H, bicep * 0.9, 0.9, name="deltoid_top"),
        sec(-0.004 * H, bicep * 1.1, 0.92, name="deltoid_in"),
        sec(0.05 * L, bicep * 1.15, 0.95, name="deltoid"),
        sec(0.22 * L, bicep, 0.92, name="bicep"),
        sec(0.40 * L, bicep * 0.95, 0.92, name="upper"),
        sec(0.47 * L, bicep * 0.86, 0.95, name="elbow"),
        sec(0.60 * L, bicep * 0.92, 0.85, name="forearm"),
        sec(0.85 * L, wrist * 1.15, 0.75, name="lowarm"),
        sec(L, wrist, 0.7, name="wrist"),
    ]
    x_arm = max(sh_half - 0.9 * br, ca + br * 0.4)
    return {"H": H, "torso": torso, "legs": legs, "arm": arm, "sleeve": L, "torso_len": torso_len,
            "inseam": inseam, "z": {"ankle": z_ankle, "crotch": z_crotch, "knee": z_knee, "hip": z_hip,
                                    "waist": z_waist, "chest": z_chest, "sh": z_sh, "neck": z_neck},
            "x_arm": x_arm, "z_arm": z_sh - 0.03 * H, "foot": (foot_len, foot_w), "x_ank": x_ank}


def arm_frames(m):
    s, c = math.sin(ARM_ANGLE), math.cos(ARM_ANGLE)
    out = []
    for side in (1, -1):
        origin = (side * m["x_arm"], 0, m["z_arm"])
        out.append(along(origin, (side * s, 0, -c), (side * c, 0, side * s), (0, 1, 0)))
    return out


def body_mesh(m, shift=(0, 0, 0)):
    mesh, H = Mesh(), m["H"]
    tube(mesh, densify(_arr(m["torso"])), vertical, cap_start=True, cap_end=True, shift=shift)
    for side in (1, -1):
        legs = _arr(m["legs"])
        legs[:, CX] *= side
        tube(mesh, densify(legs), vertical, cap_start=True, cap_end=True, shift=shift)
        fl, fw = m["foot"]
        ellipsoid(mesh, (side * m["x_ank"], fl * 0.28, 0.024 * H), (0, 1, 0), (1, 0, 0), (0, 0, 1),
                  fw / 2, 0.026 * H, fl / 2, shift)
    for fr in arm_frames(m):
        tube(mesh, densify(_arr(m["arm"])), fr, cap_start=True, cap_end=True, shift=shift)
        base, u, v = fr(m["sleeve"] + 0.038 * H)     # bàn tay chồng lên cổ tay, không hở
        d = fr(1)[0] - fr(0)[0]
        ellipsoid(mesh, base, d, u, v, 0.016 * H, 0.027 * H, 0.055 * H, shift)
    ellipsoid(mesh, (0, 0.008 * H, H - 0.068 * H), (0, 0, 1), (1, 0, 0), (0, 1, 0),
              0.046 * H, 0.058 * H, 0.068 * H, shift)
    return mesh


# ---------- quần áo ----------
def fit_value(e, lo, hi):
    """−1 (chật) … 0 (vừa) … +1 (rộng)."""
    v = (e - lo) / 4 if e < lo else (e - hi) / 6 if e > hi else 0.0
    return max(-1.0, min(1.0, v))


def ease_map(category, style, body, garment=None, chart_type="garment", stretch=False, pref="vua"):
    """{vùng: (độ dư dựng hình, giá trị vừa)} cho các vùng của loại đồ.
    Không có bảng size → dùng giữa khoảng của kiểu dáng (luôn 'vừa')."""
    out = {}
    for z in CATEGORIES[category]["ease"]:
        lo, hi, _ = bounds(category, z, pref, stretch, "garment", style)
        mid = (lo + hi) / 2
        if garment and z in garment and body.get(z):
            diff = garment[z] - body[z]
            if chart_type == "body":
                blo, bhi, _ = bounds(category, z, pref, stretch, "body", style)
                out[z] = (mid + diff, fit_value(diff, blo, bhi))
            else:
                out[z] = (diff, fit_value(diff, lo, hi))
        else:
            out[z] = (mid, 0.0)
    return out


def _scale(rows, min_gap=1.5):
    """Hệ số phóng từng mặt cắt để chu vi = chu vi cơ thể + độ dư (tối thiểu min_gap cm)."""
    out = []
    for r in rows:
        c = perim(r[B] / r[A], r[NEXP]) * r[A]
        out.append(max(c + r[EASE], c + min_gap) / c)
    return np.array(out)


def top_mesh(m, category, style, ez, mesh, shift=(0, 0, 0), under=None):
    cat, H = CATEGORIES[category], m["H"]
    shp = STYLES["top"].get(style, STYLES["top"]["regular"])["shape"]
    E = lambda z, d: ez.get(z, (d, 0.0))
    layer = cat.get("layer", 0)
    chest_e, chest_f = E("chest", 10 + layer)
    waist_e, waist_f = E("waist", chest_e + 4)
    sh_e, sh_f = E("shoulder", 0.5)
    tor_e, tor_f = E("torso", shp["len"])
    bic_e, bic_f = E("bicep", 6 + layer)
    slv_e, slv_f = E("sleeve", 0.5)
    hip_e, drop = shp["hip"] + layer, shp["drop"]
    collar = cat.get("collar", False)

    zt = m["z"]
    hem = zt["neck"] - (m["torso_len"] + tor_e)
    hem = min(max(hem, zt["crotch"] + 0.015 * H), zt["waist"] - 0.02 * H)
    top = zt["neck"] + (0.022 * H if collar else 0.004 * H)
    ease = {"crotch_lo": hip_e, "crotch": hip_e, "hip": hip_e, "lowhip": (hip_e + waist_e) / 2,
            "waist": waist_e, "mid": (waist_e + chest_e) / 2, "chest": chest_e,
            "armpit": chest_e + drop * 2, "shoulder": 2 * sh_e + 3 + drop * 3, "trap": 2 + drop,
            "neck": 2.5 if collar else 5, "necktop": 2.5}
    fit = {"waist": waist_f, "mid": (waist_f + chest_f) / 2, "chest": chest_f, "armpit": chest_f,
           "shoulder": sh_f, "hip": tor_f, "lowhip": waist_f}
    secs = clip(m["torso"], hem, top)
    secs[0]["name"] = "hem"
    # gấu áo rủ thẳng xuống, không bó vào theo đáy quần
    hip_sec = next(s for s in m["torso"] if s["name"] == "hip")
    for s in secs:
        if s["pos"] < hip_sec["pos"]:
            s["a"], s["b"], s["cy"] = max(s["a"], hip_sec["a"]), max(s["b"], hip_sec["b"]), hip_sec["cy"]
    ease["hem"], fit["hem"] = hip_e, tor_f
    if under:          # áo mặc ngoài quần: luôn rộng hơn phần cạp/mông quần
        for name in ("hem", "crotch", "hip", "lowhip"):
            ease[name] = max(ease[name], under + 3)
    secs[-1]["name"] = "collar"
    ease["collar"] = 2.5 if collar else 5
    rows = densify(_arr(secs, ease, fit))
    tube(mesh, rows, vertical, scale=_scale(rows, 1.2 + layer * 0.15), shift=shift)

    sleeve = cat.get("sleeve", "short")
    if sleeve == "none":
        return
    L = m["sleeve"] + slv_e if sleeve == "long" else 0.32 * m["sleeve"] + drop
    L = max(L, 0.1 * m["sleeve"])
    cuff = shp["cuff"] + layer if sleeve == "long" else bic_e + 4
    ease = {"dome": 2, "deltoid_top": bic_e * 0.5 + 2 + drop, "deltoid_in": bic_e * 0.8 + 2 + drop * 1.2,
            "deltoid": bic_e + 2 + drop * 1.2, "bicep": bic_e,
            "upper": bic_e * 0.95, "elbow": bic_e * 0.95 + 1, "forearm": bic_e * 0.8 + 2,
            "lowarm": (bic_e * 0.8 + cuff) / 2 + 1, "wrist": cuff}
    fit = {"deltoid": sh_f, "bicep": bic_f, "upper": bic_f}
    secs = clip(m["arm"], m["arm"][0]["pos"], L)
    secs[-1]["name"] = "cuff"
    ease["cuff"] = cuff if sleeve == "long" else bic_e + 4
    fit["cuff"] = slv_f if sleeve == "long" else bic_f
    rows = densify(_arr(secs, ease, fit))
    for fr in arm_frames(m):
        tube(mesh, rows, fr, scale=_scale(rows, 1.2 + layer * 0.15), cap_start=True, shift=shift)


def pants_mesh(m, category, style, ez, mesh, shift=(0, 0, 0)):
    cat, H, zt = CATEGORIES[category], m["H"], m["z"]
    shp = STYLES["bottom"].get(style, STYLES["bottom"]["regular"])["shape"]
    E = lambda z, d: ez.get(z, (d, 0.0))
    waist_e, waist_f = E("waist", 1.5)
    hip_e, hip_f = E("hip", 6)
    thigh_e, thigh_f = E("thigh", 7)
    ins_e, ins_f = E("inseam", 0.0)
    knee_e, calf_e, hem_e = shp["knee"], shp["calf"], shp["hem"]
    short = cat.get("length") == "short"

    top = zt["waist"] - 0.03 * H
    if short:
        hem = zt["knee"] + 0.065 * H
        hem_e = thigh_e * 1.2 + 3
    else:
        hem = zt["crotch"] - (m["inseam"] + ins_e)
        hem = max(hem, (zt["ankle"] if style == "jogger" else 0.03 * H))

    # phần thân quần (cạp → đáy)
    secs = clip(m["torso"], m["torso"][0]["pos"], top)
    secs[-1]["name"] = "band"
    ease = {"crotch_lo": hip_e * 0.8, "crotch": hip_e * 0.9, "hip": hip_e,
            "lowhip": (hip_e + waist_e) / 2, "band": waist_e + 1}
    fit = {"crotch": hip_f, "hip": hip_f, "lowhip": (hip_f + waist_f) / 2, "band": waist_f}
    rows = densify(_arr(secs, ease, fit))
    tube(mesh, rows, vertical, scale=_scale(rows), cap_start=True, shift=shift)

    # hai ống quần
    legs = m["legs"]
    secs = clip(legs, hem, legs[-1]["pos"])
    secs[0]["name"] = "hem"
    ease = {"ankle_lo": hem_e, "ankle": hem_e, "shin": (calf_e + hem_e) / 2, "calf": calf_e,
            "knee": knee_e, "aboveknee": (knee_e + thigh_e) / 2, "midthigh": thigh_e * 0.85 + knee_e * 0.15,
            "thigh": thigh_e, "legtop": thigh_e + 2, "hem": hem_e}
    ease["legtop2"] = hip_e * 0.6
    if short:
        ease.update({"knee": hem_e, "aboveknee": hem_e, "midthigh": (thigh_e + hem_e) / 2})
    fit = {"thigh": thigh_f, "midthigh": thigh_f, "legtop": hip_f, "legtop2": hip_f, "hem": ins_f}
    base = _arr(secs, ease, fit)
    for side in (1, -1):
        rows = base.copy()
        rows[:, CX] *= side
        rows = densify(rows)
        tube(mesh, rows, vertical, scale=_scale(rows), shift=shift)


# ---------- dựng hình Plotly ----------
LIGHT = dict(ambient=0.42, diffuse=0.85, specular=0.18, roughness=0.65, fresnel=0.08)
LIGHT_POS = dict(x=120, y=260, z=380)
FIT_SCALE = [[0, "#DC2626"], [0.40, "#F87171"], [0.47, "#10B981"], [0.53, "#10B981"],
             [0.60, "#FBBF24"], [1, "#D97706"]]
VIEWS = {"front": (0, 2.1, 0.12), "side": (2.1, 0, 0.12), "back": (0, -2.1, 0.12), "34": (1.45, 1.45, 0.35)}


def outfit_meshes(m, top=None, bottom=None, shift=(0, 0, 0)):
    """top/bottom = {'cat', 'style', 'ez', 'color'} → list (tên, Mesh, màu)."""
    out = [("body", body_mesh(m, shift), SKIN)]
    under = None
    if bottom:
        mesh = Mesh()
        pants_mesh(m, bottom["cat"], bottom["style"], bottom["ez"], mesh, shift)
        out.append(("bottom", mesh, bottom["color"]))
        ez = bottom["ez"]
        under = max(ez.get("hip", (6, 0))[0], ez.get("waist", (1.5, 0))[0] + 1)
    if top:
        mesh = Mesh()
        top_mesh(m, top["cat"], top["style"], top["ez"], mesh, shift, under)
        out.append(("top", mesh, top["color"]))
    return out


def build_figure(body, outfits, show_fit=False, see_through=False, view="front", labels=None, height=720):
    """outfits: list (top, bottom). Nhiều bộ → xếp cạnh nhau để so sánh."""
    import plotly.graph_objects as go

    m = body_model(body)
    H = m["H"]
    fig, notes = go.Figure(), []
    for idx, (top, bottom) in enumerate(outfits):
        shift = (idx * 0.62 * H, 0, 0)
        for name, mesh, color in outfit_meshes(m, top, bottom, shift):
            arr = mesh.arrays()
            if arr is None:
                continue
            V, F, C = arr
            kw = dict(x=V[:, 0], y=V[:, 1], z=V[:, 2], i=F[:, 0], j=F[:, 1], k=F[:, 2],
                      flatshading=False, lighting=LIGHT, lightposition=LIGHT_POS,
                      hoverinfo="skip", showscale=False, name=name)
            if name != "body" and show_fit:
                kw.update(intensity=C, colorscale=FIT_SCALE, cmin=-1, cmax=1)
            else:
                kw.update(color=color)
            if name != "body" and see_through:
                kw["opacity"] = 0.55
            fig.add_trace(go.Mesh3d(**kw))
        if labels and idx < len(labels):
            notes.append(dict(x=shift[0], y=0, z=H * 1.06, text=f"<b>{labels[idx]}</b>", showarrow=False,
                              font=dict(size=13, color="#111827")))
    axis = dict(visible=False, showbackground=False)
    eye = VIEWS.get(view, VIEWS["front"])
    fig.update_layout(
        height=height, margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor="rgba(0,0,0,0)",
        showlegend=False, uirevision=view,
        scene=dict(xaxis=axis, yaxis=axis, zaxis=axis, aspectmode="data", dragmode="turntable",
                   bgcolor="rgba(0,0,0,0)", annotations=notes,
                   camera=dict(eye=dict(x=eye[0], y=eye[1], z=eye[2]), up=dict(x=0, y=0, z=1),
                               center=dict(x=0, y=0, z=-0.02))))
    return fig
