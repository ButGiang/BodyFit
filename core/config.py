"""Cấu hình: vùng đo, loại đồ, kiểu dáng, độ dư (ease). Chỉnh số ở đây, không cần sửa logic.
Thông số theo dáng nam."""
from datetime import datetime, timedelta, timezone

VN_TZ = timezone(timedelta(hours=7))     # máy chủ (Render) chạy giờ UTC → luôn tính ngày theo giờ VN


def today():
    return datetime.now(VN_TZ).date()


# ---------- Vùng đo ----------
# key, nhãn, nhóm, kiểu ('circ' = số đo vòng, 'len' = số đo dài), hướng dẫn đo
ZONES = [
    ("height", "Chiều cao", "Chung", "len", "Đứng thẳng, không mang giày, đo từ gót đến đỉnh đầu."),
    ("neck", "Vòng cổ", "Thân trên", "circ", "Đo quanh chân cổ, chừa 1 ngón tay."),
    ("shoulder", "Rộng vai", "Thân trên", "len", "Đo thẳng, căng thước qua lưng giữa hai mỏm xương ở đầu vai. Không ôm theo cơ vai."),
    ("chest", "Vòng ngực", "Thân trên", "circ", "Đo ngang chỗ nở nhất của ngực, thước song song mặt đất, thở bình thường."),
    ("waist", "Vòng eo", "Thân trên", "circ", "Đo ngang rốn hoặc chỗ cạp quần bạn hay mặc, bụng thả lỏng, không hóp."),
    ("sleeve", "Dài tay", "Thân trên", "len", "Từ đầu vai đến cổ tay, tay thả lỏng."),
    ("bicep", "Vòng bắp tay", "Thân trên", "circ", "Đo quanh chỗ to nhất của bắp tay, tay thả lỏng."),
    ("torso", "Dài thân", "Thân trên", "len", "Từ chân cổ sau đến ngang hông (chỗ bạn muốn gấu áo chạm tới)."),
    ("hip", "Vòng mông", "Thân dưới", "circ", "Đo quanh chỗ nở nhất của mông, đứng khép chân."),
    ("thigh", "Vòng đùi", "Thân dưới", "circ", "Đo quanh chỗ to nhất của đùi, sát háng."),
    ("knee", "Vòng gối", "Thân dưới", "circ", "Đo quanh giữa đầu gối, chân đứng thẳng."),
    ("calf", "Vòng bắp chân", "Thân dưới", "circ", "Đo quanh chỗ to nhất của bắp chân."),
    ("inseam", "Dài chân trong", "Thân dưới", "len", "Từ đáy háng (chỗ đũng quần) xuống sàn rồi trừ 2–3 cm, tức chỗ gấu quần dài chạm mu giày. Mẹo: kẹp một cuốn sách đẩy sát lên háng, đo từ mép trên sách."),
    ("outseam", "Dài chân ngoài", "Thân dưới", "len", "Từ chỗ cạp quần ở bên hông xuống sàn rồi trừ 2–3 cm (cùng điểm cuối với dài chân trong)."),
    ("foot_len", "Dài bàn chân", "Bàn chân", "len", "Đặt chân lên giấy, đánh dấu gót và ngón dài nhất. Đo cả 2 chân, lấy số lớn, nên đo buổi chiều."),
    ("foot_width", "Ngang bàn chân", "Bàn chân", "len", "Đo chỗ rộng nhất của bàn chân."),
]
# Mô tả từng vùng đo (hiện trong tooltip của hình người): (là gì, đo thế nào)
ZONE_DESC = {
    "height": ("Chiều cao toàn thân, từ gót chân đến đỉnh đầu.",
               "Đứng thẳng sát tường, không mang giày, mắt nhìn thẳng."),
    "neck": ("Một vòng quanh chân cổ, chỗ cổ áo sơ mi ôm vào.",
             "Thước vừa khít, chừa 1 ngón tay. Dùng cho cổ áo sơ mi."),
    "shoulder": ("Khoảng cách thẳng giữa hai mỏm xương ở đầu vai, đo phía sau lưng.",
                 "Căng thước, không ôm theo cơ vai. Quyết định đường may vai áo."),
    "chest": ("Một vòng quanh ngực, ngang chỗ nở nhất (ngang núm ngực).",
              "Thước đi qua cơ lưng phía sau, song song mặt đất, thở ra bình thường."),
    "waist": ("Một vòng quanh bụng, ngang rốn hoặc chỗ cạp quần hay mặc.",
              "Bụng thả lỏng, không hóp. Quan trọng nhất khi chọn quần."),
    "sleeve": ("Chiều dài cánh tay, từ mỏm xương vai đến xương cổ tay.",
               "Tay buông xuôi, hơi cong. Dùng cho áo dài tay, sơ mi, áo khoác."),
    "bicep": ("Một vòng quanh bắp tay, chỗ to nhất giữa vai và khuỷu.",
              "Tay thả lỏng, không gồng. Quyết định tay áo thun có bị bó không."),
    "torso": ("Chiều dài thân, từ đốt xương nhô ở gáy xuống chỗ muốn gấu áo chạm tới.",
              "Thường ngang hông hoặc giữa mông. So với chiều dài áo trên bảng size."),
    "hip": ("Một vòng quanh mông, ngang chỗ nở nhất.",
            "Đứng khép chân, thước song song mặt đất. Dùng cho quần."),
    "thigh": ("Một vòng quanh đùi, chỗ to nhất sát háng.",
              "Khoảng 2–3 cm dưới đáy quần, không gồng đùi. Quyết định ống quần có bó không."),
    "knee": ("Một vòng quanh giữa đầu gối.", "Chân đứng thẳng, thả lỏng."),
    "calf": ("Một vòng quanh bắp chân, chỗ to nhất.", "Đứng thẳng, dồn đều trọng lượng lên hai chân."),
    "inseam": ("Chiều dài mặt trong chân, từ đũng quần xuống chỗ gấu quần dài chạm mu giày.",
               "Quyết định độ dài ống quần (có phải lên gấu không)."),
    "outseam": ("Chiều dài mặt ngoài chân, từ cạp quần bên hông xuống chỗ gấu quần chạm mu giày.",
                "Đo bên hông, từ đúng chỗ đã đo vòng eo."),
    "foot_len": ("Chiều dài bàn chân, từ gót đến đầu ngón dài nhất.",
                 "Đứng trên giấy, gót sát tường, đo buổi chiều, lấy chân dài hơn. Quyết định size giày."),
    "foot_width": ("Chiều ngang bàn chân, chỗ rộng nhất (khớp ngón cái – ngón út).",
                   "Đứng trên giấy, đánh dấu hai mép rồi đo. Dùng cho người chân bè."),
}
ZONE_LABEL = {z[0]: z[1] for z in ZONES}
ZONE_KIND = {z[0]: z[3] for z in ZONES}
ZONE_GUIDE = {z[0]: z[4] for z in ZONES}
GROUPS = list(dict.fromkeys(z[2] for z in ZONES))

# ---------- Loại đồ ----------
# ease: độ dư = số đo món đồ − số đo cơ thể (cm): (min, max, trọng số) cho dáng regular.
# group: top / bottom / shoe. sleeve: none / short / long. layer: độ dày lớp (cm) cộng thêm
# vào số đo vòng khi dùng kiểu dáng khác regular. length: full / short (quần).
CATEGORIES = {
    # ----- Áo -----
    "ao": {"label": "Áo thun", "group": "top", "sleeve": "short", "layer": 0, "ease": {
        "chest": (5, 10, 3), "shoulder": (-1, 2, 2), "waist": (4, 13, 1),
        "bicep": (2, 6, 1), "torso": (0, 8, 1)}},
    "polo": {"label": "Áo polo", "group": "top", "sleeve": "short", "collar": True, "layer": 0, "ease": {
        "chest": (5, 10, 3), "shoulder": (-1, 2, 2), "waist": (4, 13, 1),
        "bicep": (2, 6, 1), "torso": (0, 8, 1)}},
    "so_mi": {"label": "Sơ mi", "group": "top", "sleeve": "long", "collar": True, "layer": 0, "ease": {
        "neck": (1, 2.5, 2), "chest": (6, 11, 3), "shoulder": (-1, 1.5, 2),
        "sleeve": (-0.5, 1.5, 2), "waist": (5, 15, 1), "bicep": (3, 8, 1), "torso": (6, 14, 1)}},
    "ao_ba_lo": {"label": "Áo ba lỗ", "group": "top", "sleeve": "none", "layer": 0, "ease": {
        "chest": (3, 8, 3), "waist": (3, 12, 1), "torso": (0, 8, 1)}},
    "ao_len": {"label": "Áo len / nỉ", "group": "top", "sleeve": "long", "layer": 1, "ease": {
        "chest": (6, 11, 3), "shoulder": (-1, 3, 2), "sleeve": (-1, 2, 2), "waist": (5, 14, 1),
        "bicep": (3, 8, 1), "torso": (0, 6, 1)}},
    "hoodie": {"label": "Hoodie", "group": "top", "sleeve": "long", "layer": 4, "ease": {
        "chest": (9, 15, 3), "shoulder": (0, 3, 2), "sleeve": (0, 4, 2), "waist": (8, 18, 1),
        "bicep": (6, 11, 1), "torso": (2, 10, 1)}},
    "ao_khoac": {"label": "Áo khoác", "group": "top", "sleeve": "long", "layer": 6, "ease": {
        "chest": (10, 16, 3), "shoulder": (0, 3, 2), "sleeve": (0, 3, 2), "waist": (9, 19, 1),
        "bicep": (7, 12, 1)}},
    "blazer": {"label": "Blazer / vest", "group": "top", "sleeve": "long", "collar": True, "layer": 3, "ease": {
        "chest": (7, 12, 3), "shoulder": (0, 2, 3), "sleeve": (-1, 1.5, 2), "waist": (6, 14, 2),
        "bicep": (4, 9, 1), "torso": (8, 16, 1)}},
    # ----- Quần -----
    "quan_jean": {"label": "Quần jean", "group": "bottom", "length": "full", "ease": {
        "waist": (-1, 2.5, 3), "hip": (1, 8, 2), "thigh": (3, 8, 1),
        "inseam": (-2, 2, 1), "outseam": (-3, 2, 1)}},
    "quan": {"label": "Quần kaki / chino", "group": "bottom", "length": "full", "ease": {
        "waist": (-1, 3, 3), "hip": (1, 8, 2), "thigh": (3, 8, 1),
        "inseam": (-2, 2, 1), "outseam": (-3, 2, 1)}},
    "quan_au": {"label": "Quần âu", "group": "bottom", "length": "full", "ease": {
        "waist": (0, 3, 3), "hip": (2, 8, 2), "thigh": (3, 8, 1),
        "inseam": (-1, 1.5, 1), "outseam": (-2, 1.5, 1)}},
    "jogger": {"label": "Quần jogger / thể thao", "group": "bottom", "length": "full",
               "default_style": "jogger", "styles": ["jogger", "slim", "tapered", "regular", "wide"],
               "ease": {"waist": (-4, 3, 3), "hip": (3, 10, 2), "thigh": (4, 11, 1), "inseam": (-2, 4, 1),
                        "outseam": (-2, 5, 1)}},
    "quan_short": {"label": "Quần short", "group": "bottom", "length": "short",
                   "styles": ["slim", "regular", "wide", "baggy"],
                   "ease": {"waist": (0, 3, 3), "hip": (2, 8, 2), "thigh": (4, 10, 1)}},
    # ----- Giày dép -----
    "giay": {"label": "Giày", "group": "shoe", "ease": {"foot_len": (0.5, 1.5, 3), "foot_width": (0, 1, 1)}},
    "dep": {"label": "Dép / sandal", "group": "shoe", "ease": {"foot_len": (0.3, 2.0, 3)}},
}
# Vòng ngực cơ thể lớn nhất hợp lý của từng size chữ: bảng "số đo cơ thể" ghi lớn hơn thì nhiều khả năng là số đo áo
BODY_CHEST_MAX = {"XS": 92, "S": 96, "M": 100, "L": 110}
GROUP_LABEL = {"top": "Áo", "bottom": "Quần", "shoe": "Giày dép"}
TOP_CATS = {k for k, v in CATEGORIES.items() if v["group"] == "top"}
PANTS_CATS = {k for k, v in CATEGORIES.items() if v["group"] == "bottom"}
SHOE_CATS = {k for k, v in CATEGORIES.items() if v["group"] == "shoe"}

# ---------- Kiểu dáng ----------
# ease: khoảng độ dư thay cho dáng regular của loại đồ (cm). Vùng không ghi → dùng của loại đồ.
# Dài thân (torso) ghi theo áo thun; sơ mi, blazer… vốn dài hơn nên được cộng thêm phần chênh (fit.style_ease).
STYLES = {
    "top": {
        "muscle": {"label": "Muscle fit (ôm cơ)", "desc": "Ôm sát ngực, vai và bắp tay để tôn cơ. Hợp dáng thể thao.",
                   "ease": {"chest": (2, 5), "shoulder": (-1, 1), "waist": (0, 6), "bicep": (0, 3),
                            "torso": (-2, 4), "sleeve": (-2, 1)}},
        "slim": {"label": "Slim fit (ôm)", "desc": "Ôm theo thân, gọn eo. Hợp người gầy hoặc dáng thể thao.",
                 "ease": {"chest": (3, 7), "shoulder": (-1, 1.5), "waist": (2, 9), "bicep": (1, 4)}},
        "regular": {"label": "Regular fit (vừa)", "desc": "Dáng tiêu chuẩn, thoải mái vừa phải, hợp đa số dáng người.",
                    "ease": {}},
        "relaxed": {"label": "Relaxed fit (thoải mái)", "desc": "Rộng hơn regular ở thân và tay, hợp người đầy bụng.",
                    "ease": {"chest": (9, 14), "shoulder": (1, 4), "waist": (9, 18), "bicep": (4, 9),
                             "torso": (2, 10), "sleeve": (0, 3)}},
        "oversize": {"label": "Oversize (rộng, trễ vai)", "desc": "Thân rộng, vai trễ 4–8 cm, dài hơn. Phong cách đường phố.",
                     "ease": {"chest": (14, 22), "shoulder": (4, 9), "waist": (15, 27), "bicep": (7, 13),
                              "torso": (4, 12), "sleeve": (-4, 6)}},
        "boxy": {"label": "Boxy (rộng, ngắn)", "desc": "Thân vuông, rộng và ngắn, gấu áo ngang hông.",
                 "ease": {"chest": (11, 18), "shoulder": (2, 6), "waist": (12, 22), "bicep": (5, 11), "torso": (-8, 2)}},
    },
    "bottom": {
        "skinny": {"label": "Ống bó (skinny)", "desc": "Ôm sát từ đùi xuống cổ chân. Thường cần vải co giãn.",
                   "ease": {"waist": (0, 2), "hip": (0, 3), "thigh": (0, 3)}},
        "slim": {"label": "Ống ôm (slim)", "desc": "Ôm nhẹ đùi và bắp chân, gấu nhỏ, gọn gàng.",
                 "ease": {"hip": (0, 5), "thigh": (1, 4)}},
        "tapered": {"label": "Ống côn (tapered)", "desc": "Thoải mái ở đùi, nhỏ dần về gấu. Hợp người đùi to.",
                    "ease": {"hip": (0, 6), "thigh": (2, 6)}},
        "straight": {"label": "Ống đứng (straight)", "desc": "Rộng đều từ gối xuống gấu, dáng cổ điển.",
                     "ease": {"hip": (0, 7), "thigh": (3, 7)}},
        "regular": {"label": "Regular (vừa)", "desc": "Dáng tiêu chuẩn, hơi rộng hơn ống đứng.",
                    "ease": {}},
        "bootcut": {"label": "Ống loe nhẹ (bootcut)", "desc": "Ôm đùi, loe nhẹ từ gối để vừa cổ giày boot.",
                    "ease": {"hip": (1, 5), "thigh": (2, 5)}},
        "flare": {"label": "Ống loe (flare)", "desc": "Ôm đùi và gối, loe rõ từ gối xuống gấu.",
                  "ease": {"hip": (1, 5), "thigh": (2, 5)}},
        "wide": {"label": "Ống suông / rộng (wide)", "desc": "Rộng thẳng từ đùi xuống, rủ nhẹ, thoải mái.",
                 "ease": {"hip": (4, 10), "thigh": (8, 14)}},
        "baggy": {"label": "Baggy (thùng thình)", "desc": "Rộng nhiều ở mông và đùi, phong cách đường phố.",
                  "ease": {"hip": (7, 14), "thigh": (11, 19)}},
        "jogger": {"label": "Jogger (bo gấu)", "desc": "Cạp chun, thân thoải mái, bo chun ở cổ chân.",
                   "ease": {"waist": (-4, 3), "hip": (3, 10), "thigh": (4, 11)}},
    },
}


def styles_for(category):
    """Danh sách kiểu dáng hợp với loại đồ (rỗng với giày dép)."""
    c = CATEGORIES[category]
    grp = c["group"]
    if grp not in STYLES:
        return []
    allowed = c.get("styles") or [s for s in STYLES[grp] if s != "jogger"]
    return [s for s in allowed if s in STYLES[grp]]


def default_style(category):
    s = styles_for(category)
    d = CATEGORIES[category].get("default_style", "regular")
    return d if d in s else (s[0] if s else None)


# ---------- Bảng size ----------
DEFAULT_SIZES = {"giay": ["39", "40", "41", "42", "43"], "dep": ["39", "40", "41", "42", "43"]}
DEFAULT_CLOTHES_SIZES = ["S", "M", "L", "XL"]

# Bảng size kiểu "số đo cơ thể phù hợp": khoảng chấp nhận (min, max) quanh số trên bảng
BODY_TOL = {"circ": (-2.0, 3.0), "len": (-2.0, 2.5), "foot": (-0.2, 0.6)}

PREF_LABEL = {"om": "Ôm", "vua": "Vừa", "rong": "Rộng rãi"}
PREF_SHIFT = {"om": -3, "vua": 0, "rong": 4}   # chỉ áp dụng cho số đo vòng, trừ các vùng ở pref_applies


def pref_applies(category, zone):
    """Ôm / rộng rãi là chuyện của thân áo, ống quần. Cổ áo và cạp quần phải khít đúng số đo:
    nhỏ hơn thì không cài được, rộng hơn thì tuột."""
    return ZONE_KIND[zone] == "circ" and zone != "neck" and not (zone == "waist" and category in PANTS_CATS)


STRETCH_RELAX = 4                               # vải co giãn: cho phép chật hơn 4 cm (số đo vòng)
STRETCH_SKIP = {"neck"}                         # cổ áo không co giãn theo thân vải

# Hiệu chỉnh theo hãng (từ phản hồi) chỉ cộng vào số đo vòng; với giày dép thu nhỏ còn 1/4
# và chỉ áp cho chiều dài chân (±4 cm ở số đo vòng ≈ ±1 cm ở chiều dài giày).
SHOE_OFFSET_SCALE = 0.25
# Một size giày chỉ cách nhau ~0,67 cm, một size áo ~4 cm → 1 cm lệch ở giày nặng gấp 6 lần ở quần áo.
SHOE_PENALTY = 6

# Khoảng hợp lý của số đo người lớn (cm, kg) — dùng để bắt lỗi gõ nhầm khi nhập số đo
PLAUSIBLE = {
    "height": (120, 230), "weight": (30, 250), "neck": (25, 60), "shoulder": (30, 65),
    "chest": (60, 170), "waist": (50, 170), "sleeve": (40, 85), "bicep": (18, 60),
    "torso": (40, 95), "hip": (60, 170), "thigh": (30, 95), "knee": (25, 65), "calf": (22, 60),
    "inseam": (50, 105), "outseam": (70, 135), "foot_len": (18, 34), "foot_width": (6, 15),
}
FINE_STEP = {"foot_len", "foot_width"}          # nhập bước 0,1 cm

RESULT_LABEL = {"chat": "Chật", "vua": "Vừa", "rong": "Rộng", "sua": "Cần sửa",
                "thieu": "Chưa đủ rộng"}
STATUS_ICON = {"chat": "🔴", "vua": "✅", "rong": "🟡", "sua": "✂️", "thieu": "🔵"}

# ---------- Chấp nhận sửa đồ ----------
# Sửa đồ chỉ làm NGẮN lại hoặc BÓP NHỎ lại, và phải giữ được dáng / chi tiết thiết kế của món đồ.
# Giới hạn = (việc cần làm, số cm tối đa, lưu ý). None = không nên sửa vùng đó.
# Thứ tự ưu tiên: theo kiểu dáng → theo loại đồ → mặc định. Vai, cổ, chiều dài giày không sửa được.
ALTER_ACTION = {
    "inseam": "lên gấu", "outseam": "lên gấu", "sleeve": "cắt ngắn tay áo", "torso": "cắt ngắn thân áo",
    "waist": "bóp eo", "hip": "bóp mông", "thigh": "bóp ống đùi", "chest": "bóp thân áo", "bicep": "bóp tay áo",
}
ALTER = ALTER_ACTION          # tên cũ, giữ cho tương thích
ALTER_DEFAULT = {             # quần thường, áo thun
    "inseam": 10, "outseam": 10, "sleeve": 4, "torso": 5,
    "waist": 4, "hip": 3, "thigh": 4, "chest": 6, "bicep": 3,
}
ALTER_BY_CATEGORY = {
    "so_mi": {"torso": (4, "giữ gấu lượn"), "sleeve": (4, "sửa từ măng sét, dời thép tay"),
              "chest": (6, "bóp sườn hoặc chiết ly sau")},
    "polo": {"torso": (3, "giữ xẻ tà hai bên"), "chest": (4, None), "bicep": (2, "giữ bo tay")},
    "ao_ba_lo": {"torso": (5, None), "chest": (4, None)},
    "ao_len": {"torso": None, "sleeve": None, "chest": None, "waist": None, "bicep": None},   # vải dệt kim, bo gân
    "hoodie": {"torso": None, "sleeve": (3, "tháo bo tay, cắt rồi may lại"), "chest": None, "waist": None,
               "bicep": None},
    "ao_khoac": {"torso": None, "sleeve": (3, "sửa từ bo / gấu tay"), "chest": None, "waist": None, "bicep": None},
    "blazer": {"torso": None, "sleeve": (3, "sửa từ cửa tay, giữ khuy"), "chest": (4, "bóp sườn / sống lưng"),
               "waist": (4, "bóp sống lưng"), "bicep": (2, None)},
    "quan_jean": {"waist": (3, "bóp ở chỗ đáp sau, giữ đỉa"), "hip": (2, None),
                  "inseam": (10, "giữ đường chỉ gấu gốc nếu được"), "outseam": (10, None)},
    "quan_au": {"waist": (4, "bóp đường may sau"), "hip": (3, None), "inseam": (8, None), "outseam": (8, None)},
    "jogger": {"waist": None, "hip": None, "inseam": (6, "tháo bo gấu, cắt rồi may lại bo"),
               "outseam": (6, "tháo bo gấu, cắt rồi may lại bo")},
    "quan_short": {"inseam": (4, None), "outseam": (4, None)},
}
ALTER_BY_STYLE = {
    # áo
    "muscle": {"chest": (2, "giữ dáng ôm cơ"), "torso": (3, None)},
    "slim": {"chest": (4, None)},
    "oversize": {"chest": (4, "bóp nhiều sẽ mất dáng rộng"), "torso": (4, None), "sleeve": None},
    "boxy": {"torso": (2, "áo boxy vốn ngắn"), "chest": (3, "bóp nhiều sẽ mất dáng vuông")},
    "relaxed": {"chest": (4, None)},
    # quần
    "skinny": {"inseam": (6, None), "outseam": (6, None), "thigh": (2, None)},
    "slim": {"inseam": (8, None), "outseam": (8, None), "thigh": (3, None)},
    "tapered": {"inseam": (5, "lên gấu nhiều thì ống nở ra, mất dáng côn"),
                "outseam": (5, "lên gấu nhiều thì ống nở ra, mất dáng côn")},
    "bootcut": {"inseam": (4, "giữ độ loe nhẹ"), "outseam": (4, "giữ độ loe nhẹ")},
    "flare": {"inseam": (3, "lên gấu nhiều sẽ mất phần loe"), "outseam": (3, "lên gấu nhiều sẽ mất phần loe")},
    "wide": {"thigh": (3, "bóp nhiều sẽ mất dáng suông")},
    "baggy": {"thigh": (3, "bóp nhiều sẽ mất dáng baggy"), "hip": (2, None)},
    "jogger": {"waist": None, "hip": None},
}
ALTER_COST = 0.2      # điểm lệch cho mỗi cm buộc phải sửa: vẫn ưu tiên size không cần sửa


def alter_rule(category, style, zone):
    """(việc, cm tối đa, lưu ý) nếu vùng này sửa được mà không phá cấu trúc món đồ, ngược lại None."""
    if zone not in ALTER_ACTION or CATEGORIES.get(category, {}).get("group") == "shoe":
        return None
    rule = (ALTER_DEFAULT[zone], None)
    for table, key in ((ALTER_BY_CATEGORY, category), (ALTER_BY_STYLE, style)):
        over = table.get(key or "", {})
        if zone in over:
            rule = over[zone]
            if rule is None:
                return None
    # giới hạn theo kiểu dáng không được rộng hơn giới hạn theo loại đồ
    cat_rule = ALTER_BY_CATEGORY.get(category, {}).get(zone, (ALTER_DEFAULT[zone], None))
    if cat_rule is None:
        return None
    cm = min(rule[0], cat_rule[0])
    note = rule[1] or cat_rule[1]
    return ALTER_ACTION[zone], cm, note

# Áo thường cắt thân thẳng: vừa ngực thì eo tự dư thêm bằng độ chênh ngực − eo của bạn. Các khoảng eo áo ở trên
# tính cho người chênh 8 cm, chênh nhiều hơn thì mức tối đa được nới thêm đúng phần đó.
WAIST_DROP = 8


def waist_extra(category, body):
    chest, waist = body.get("chest"), body.get("waist")
    if category not in TOP_CATS or not (chest and waist):
        return 0.0
    return max(0.0, round(chest - waist - WAIST_DROP, 1))


# ---------- Form dáng (mặc lên có đẹp không) ----------
# Khác với độ vừa: số đo vòng tính độ dư theo % số đo cơ thể, "len" là số cm ống quần dài hơn chân.
# Mỗi cặp = (đẹp đến mức này, từ mức này là luộm thuộm). Ở giữa là "hơi thùng", càng dư điểm trừ càng tăng nhanh.
# Các ngưỡng là ước lượng ban đầu, chỉnh theo mấy chiếc quần bạn thấy đẹp / xấu.
FORM = {
    "skinny": {"hip": (4, 8), "thigh": (6, 12), "len": (2, 6)},
    "slim": {"hip": (6, 11), "thigh": (8, 15), "len": (2, 6)},
    "tapered": {"hip": (7, 12), "thigh": (11, 19), "len": (2, 6)},
    "straight": {"hip": (8, 13), "thigh": (13, 22), "len": (3, 8)},
    "regular": {"hip": (9, 14), "thigh": (15, 24), "len": (3, 8)},
    "bootcut": {"hip": (6, 11), "thigh": (10, 17), "len": (4, 9)},
    "flare": {"hip": (6, 11), "thigh": (10, 17), "len": (5, 10)},
    "wide": {"hip": (11, 18), "thigh": (26, 38), "len": (4, 10)},
    "baggy": {"hip": (15, 23), "thigh": (35, 50), "len": (5, 12)},
    "jogger": {"hip": (11, 18), "thigh": (20, 31), "len": (4, 9)},
}
# Áo: ngực, eo theo % (cộng thêm "layer" cm của loại áo); vai, dài thân theo cm. Dài thân ghi theo áo thun.
FORM_TOP = {
    "muscle": {"chest": (6, 11), "waist": (8, 17), "shoulder": (1, 3.5), "torso": (4, 8)},
    "slim": {"chest": (8, 14), "waist": (12, 22), "shoulder": (1.5, 4), "torso": (8, 13)},
    "regular": {"chest": (12, 19), "waist": (19, 31), "shoulder": (3, 6), "torso": (8, 13)},
    "relaxed": {"chest": (16, 24), "waist": (23, 35), "shoulder": (4, 7), "torso": (10, 15)},
    "boxy": {"chest": (20, 29), "waist": (28, 41), "shoulder": (6, 9), "torso": (2, 7)},
    "oversize": {"chest": (25, 33), "waist": (34, 47), "shoulder": (9, 13), "torso": (12, 18)},
}
FORM_BY_CATEGORY = {          # loại đồ vốn rộng hơn quần dài thường
    "quan_short": {"regular": {"hip": (9, 15), "thigh": (18, 29)}},
    "jogger": {"regular": FORM["jogger"]},
}
# Người thấp mặc đồ rất rộng dễ bị nuốt dáng: dưới 168 cm, mỗi cm hạ ngưỡng số đo vòng 1,5%, tối đa 20%
FORM_SHORT = {"styles": {"wide", "baggy", "oversize"}, "height": 168, "per_cm": 0.015, "max": 0.20}
# Điểm trừ form khi xếp hạng = FORM_COST × mức². Chỉ dùng để chọn giữa các size mặc được (điểm lệch ≤ GOOD_SCORE)
FORM_COST = 2.0
FORM_LABEL = {"dep": "Đẹp", "bo": "Hơi bó", "thieu": "Chưa đủ rộng", "hoi": "Hơi thùng", "xau": "Luộm thuộm", "na": "Chưa đủ số đo"}


def form_rule(category, style):
    """Ngưỡng form của kiểu dáng; None với giày dép."""
    if category in TOP_CATS:
        return FORM_TOP.get(style)
    if category not in PANTS_CATS:
        return None
    return FORM_BY_CATEGORY.get(category, {}).get(style) or FORM.get(style)


# ---------- Kiểu rộng nhưng món đồ chưa đủ rộng ----------
# Áo oversize dư 12 cm vẫn mặc thoải mái, chỉ là chưa ra dáng oversize → không phải "chật". Từ mức tối thiểu của
# dáng regular trở lên chỉ trừ LOOSE_COST điểm mỗi cm thiếu; dưới mức đó mới là chật và phạt gấp đôi như thường.
LOOSE_STYLES = {"relaxed", "boxy", "oversize", "wide", "baggy"}
LOOSE_COST = 0.25

# ---------- Nhãn kết quả ----------
GOOD_SCORE, OK_SCORE = 3, 10      # điểm lệch ≤ 3: khá vừa; ≤ 10: tạm được
# Vùng bắt buộc phải có mới dám kết luận "vừa" (bảng có cân nặng cũng được, vì cân nặng nói lên số đo vòng)
KEY_ZONE = {"top": "chest", "bottom": "waist", "shoe": "foot_len"}

CHART_TYPE_LABEL = {"garment": "Số đo thực của sản phẩm", "body": "Số đo cơ thể phù hợp"}

# ---------- Bảng size theo chiều cao / cân nặng ----------
HW_LABEL = {"height": "Chiều cao", "weight": "Cân nặng"}
HW_UNIT = {"height": "cm", "weight": "kg"}
HW_MIN, HW_MAX = 0.0, 300.0      # đầu để ngỏ của khoảng: "đến 70 kg" = (HW_MIN, 70), "từ 70 kg" = (70, HW_MAX)
# (điểm phạt cho mỗi đơn vị nằm ngoài khoảng, trọng số). Người lớn hơn khoảng = size chật → phạt x2
HW_RULE = {"height": (0.5, 2), "weight": (1.0, 2)}

# ---------- Sức khoẻ (nam): vòng eo (IDF, người châu Á), eo/mông (WHO), eo/chiều cao ----------
HEALTH_MALE = {"waist": 90, "whr": 0.90, "whtr": 0.50}

# ---------- Ước lượng số đo còn thiếu (tỉ lệ cơ thể nam, tham khảo) ----------
EST_WEIGHT = 0.5     # vùng ước lượng chỉ tính nửa trọng số khi chấm điểm
LEN_RATIO = {        # số đo dài = tỉ lệ × chiều cao
    "foot_len": 0.152, "inseam": 0.45, "outseam": 0.585,
    "sleeve": 0.355, "shoulder": 0.26, "torso": 0.365,
}

# ---------- Dáng người (theo độ chênh ngực − eo, cm) ----------
SHAPE_DROP = (8, 15)
SHAPES = {
    "the_thao": {"label": "Thể thao (vai rộng, eo gọn)", "fit": "Slim fit",
                 "desc": "Ngực lớn hơn eo nhiều. Ưu tiên vừa vai và ngực; dáng slim fit giúp eo không bị thùng.",
                 "mult": {"chest": 1.5, "shoulder": 1.5}},
    "can_doi": {"label": "Cân đối", "fit": "Regular fit",
                "desc": "Tỉ lệ ngực và eo cân đối. Hầu hết dáng regular đều hợp.",
                "mult": {}},
    "day_bung": {"label": "Đầy bụng", "fit": "Regular / Relaxed fit",
                 "desc": "Eo gần bằng ngực. Ưu tiên vừa eo; tránh slim fit vì dễ bó bụng.",
                 "mult": {"waist": 2.0}},
}
LENGTH_ZONES = {"sleeve", "torso", "inseam", "outseam"}

