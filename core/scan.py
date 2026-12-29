"""Đọc bảng size từ ảnh bằng Gemini, ép trả về JSON theo khuôn mẫu."""
import io

from PIL import Image, ImageOps
from pydantic import BaseModel

from .config import STYLES, ZONE_LABEL

ALIASES = """Column name hints (Vietnamese / English -> key):
- Ngực, vòng ngực, ngang ngực, rộng ngực, Chest, Bust -> chest
- Eo, vòng eo, cạp, lưng quần, Waist -> waist
- Mông, vòng mông, Hip -> hip
- Vai, rộng vai, Shoulder -> shoulder
- Dài tay, tay áo, Sleeve -> sleeve
- Bắp tay, vòng bắp tay, Bicep, Upper arm -> bicep
- Dài áo, Length (for tops) -> torso
- Đùi, ống đùi, Thigh -> thigh
- Dài quần, Length (for pants), Outseam -> outseam
- Inseam, dài trong -> inseam
- Cổ, Neck -> neck
- Chiều dài chân, dài bàn chân, Foot length, CM, JP, Mondopoint -> foot_len
- Ngang bàn chân, Foot width -> foot_width"""


class Row(BaseModel):
    size: str
    zone: str
    value: float


class HWRow(BaseModel):
    size: str
    h_min: float
    h_max: float
    w_min: float
    w_max: float


class Chart(BaseModel):
    brand: str
    unit: str          # 'cm' | 'inch'
    flat: bool         # số đo vòng ghi nửa vòng (đo phẳng)
    chart_type: str    # 'garment' | 'body'
    fit: str           # kiểu dáng nếu ảnh có ghi (oversize, slim…), '' nếu không
    rows: list[Row]
    hw_rows: list[HWRow]


def build_prompt(zones):
    keys = ", ".join(f"{z} ({ZONE_LABEL[z]})" for z in zones)
    fits = ", ".join(f"{k} ({v['label']})" for g in STYLES.values() for k, v in g.items())
    return f"""You read a clothing or shoe SIZE CHART from the image and return JSON.

Fields:
- brand: brand name if visible, else "".
- unit: "cm" or "inch", as written in the chart.
- flat: true if circumference columns are HALF / flat measurements (e.g. 'ngang ngực', 'rộng ngực',
  'Chest width', or adult chest values around 45-65), otherwise false.
- chart_type: "garment" if values are measurements of the product itself;
  "body" if values describe the BODY that fits the size (e.g. 'số đo cơ thể', 'phù hợp với',
  body chest/waist, or foot length for shoes).
- fit: if the image states the fit / cut of the product, one of these keys: {fits}.
  Examples: 'form rộng', 'oversize' -> oversize; 'ống suông' -> wide; 'ống côn' -> tapered. Else "".
- rows: one object per measurement cell: {{"size": ..., "zone": ..., "value": ...}}.
- hw_rows: if the chart has HEIGHT and/or WEIGHT columns (Chiều cao, Cân nặng, '1m60-1m65', '50-55kg'),
  one object per size: {{"size", "h_min", "h_max", "w_min", "w_max"}}. Height in cm (convert 1m65 or 1.65 m
  to 165), weight in kg (convert lbs to kg). A single value means min = max. Use 0 when unknown.
  Open ranges keep the missing side as 0: 'dưới 70kg' / 'under 70kg' -> w_min 0, w_max 70;
  'trên 70kg' / 'over 70kg' -> w_min 70, w_max 0.
  Return an empty list if the chart has no height/weight columns.

Rules:
- zone MUST be one of these keys: {keys}. Skip any measurement column that does not map to them.
  Height and weight go ONLY to hw_rows, never to rows.
- In rows keep numbers exactly as written: do NOT convert units, do NOT double half measurements.
- For a range like "96-100" or "96~100" in rows return the midpoint (98).
- Size labels as written (S, M, L, XL, 29, 30...). For shoe charts with EU/US/UK columns,
  use the EU size as "size".

{ALIASES}"""


def read_chart(img_bytes: bytes, zones, api_key: str, model: str = "gemini-2.5-flash") -> dict:
    from google import genai      # import muộn: app vẫn chạy khi chưa cài/không dùng scan

    img = ImageOps.exif_transpose(Image.open(io.BytesIO(img_bytes))).convert("RGB")
    img.thumbnail((1600, 1600))   # nhỏ hơn → nhanh hơn, rẻ hơn, vẫn đủ nét để đọc số

    client = genai.Client(api_key=api_key)
    resp = client.models.generate_content(
        model=model,
        contents=[img, build_prompt(zones)],
        config={"response_mime_type": "application/json", "response_schema": Chart},
    )
    chart = resp.parsed if isinstance(resp.parsed, Chart) else Chart.model_validate_json(resp.text)

    rows = [r.model_dump() for r in chart.rows if r.zone in zones and r.value > 0]
    hw = [{k: (v if k == "size" or v > 0 else None) for k, v in r.model_dump().items()}
          for r in chart.hw_rows if r.h_max > 0 or r.w_max > 0 or r.h_min > 0 or r.w_min > 0]
    return {
        "brand": chart.brand.strip(),
        "unit": "inch" if chart.unit.lower().startswith("in") else "cm",
        "flat": bool(chart.flat),
        "chart_type": chart.chart_type if chart.chart_type in ("garment", "body") else "garment",
        "fit": (chart.fit or "").strip().lower(),
        "rows": rows,
        "hw": hw,
    }
