"""Tỉ lệ cơ thể: ước lượng số đo còn thiếu và nhận diện dáng người (thông số nam)."""
import math

from .config import LEN_RATIO, SHAPE_DROP, SHAPES


def bmi(height, weight):
    return weight / (height / 100) ** 2 if height and weight else None


def estimate_missing(body, weight=None):
    """
    Trả về (body_đầy_đủ, {vùng: giá_trị_ước_lượng}).
    Chỉ điền vùng chưa đo. Ưu tiên suy từ vùng đã đo, sau đó mới từ chiều cao + BMI.
    """
    b = {k: v for k, v in body.items() if v}
    est = {}
    h = b.get("height")
    if not h:
        return b, est

    def put(zone, value):
        if not b.get(zone) and value:
            b[zone] = est[zone] = round(value, 1)

    # Số đo dài: tỉ lệ theo chiều cao
    for zone, ratio in LEN_RATIO.items():
        put(zone, ratio * h)
    put("foot_width", 0.385 * b["foot_len"])

    # Số đo vòng: cần BMI hoặc một vòng đã đo để suy ra
    bm = bmi(h, weight)
    f = math.sqrt(bm / 22) if bm else None
    if f:
        put("chest", 0.535 * h * f)
        put("waist", 0.455 * h * (bm / 22) ** 0.8)
    if b.get("waist"):
        put("chest", b["waist"] + 12)
    if b.get("chest"):
        put("waist", b["chest"] - 12)
    if b.get("waist"):
        put("hip", max(b["waist"] + 4, 0.56 * h * f) if f else b["waist"] + 14)
    if b.get("hip"):
        put("thigh", 0.58 * b["hip"])
    if b.get("thigh"):
        put("knee", 0.67 * b["thigh"])
        put("calf", 0.66 * b["thigh"])
    if b.get("chest"):
        put("bicep", 0.33 * b["chest"])
        put("neck", 0.41 * b["chest"])
    return b, est


def body_shape(body):
    """Dáng người theo độ chênh ngực − eo. Chỉ dùng số đo thật (không dùng ước lượng)."""
    chest, waist = body.get("chest"), body.get("waist")
    if not (chest and waist):
        return None
    drop = chest - waist
    lo, hi = SHAPE_DROP
    key = "the_thao" if drop > hi else "day_bung" if drop < lo else "can_doi"
    return {"key": key, "drop": round(drop, 1), **SHAPES[key]}
