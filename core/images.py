"""Ảnh sản phẩm: nén ảnh tải lên thành ảnh nhỏ (WebP ~20–60 KB) và tạo thẻ <img> an toàn.

Lưu ảnh trong CSDL dạng base64 (TEXT) để chạy giống nhau trên SQLite và PostgreSQL, sao lưu JSON
được, và không phụ thuộc ổ đĩa máy chủ (Render xoá file mỗi lần khởi động lại).
"""
import base64
import io
from html import escape

MAX_SIDE = 480          # cạnh dài nhất (px): đủ nét cho thẻ tủ đồ và trang chi tiết
TARGET_BYTES = 60_000   # cố gắng nén dưới mức này


def make_thumb(data: bytes) -> dict:
    """Ảnh gốc (bytes) → {'mime', 'data' (base64), 'width', 'height', 'size'}."""
    from PIL import Image, ImageOps

    img = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
    if img.mode in ("RGBA", "LA", "P"):                  # nền trong suốt → nền trắng
        img = img.convert("RGBA")
        bg = Image.new("RGB", img.size, (255, 255, 255))
        bg.paste(img, mask=img.split()[-1])
        img = bg
    else:
        img = img.convert("RGB")
    img.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
    mime, raw = "image/webp", b""
    for q in (82, 72, 62, 52, 42):
        buf = io.BytesIO()
        try:
            img.save(buf, "WEBP", quality=q, method=4)
        except (OSError, KeyError, ValueError):          # Pillow không có WebP → JPEG
            buf = io.BytesIO()
            img.save(buf, "JPEG", quality=q, optimize=True)
            mime = "image/jpeg"
        raw = buf.getvalue()
        if len(raw) <= TARGET_BYTES:
            break
    return {"mime": mime, "data": base64.b64encode(raw).decode("ascii"),
            "width": img.width, "height": img.height, "size": len(raw)}


def thumb_bytes(t):
    return base64.b64decode(t["data"]) if t else None


def data_uri(t):
    return f"data:{t['mime']};base64,{t['data']}" if t else None


def clean_url(u):
    """Chỉ nhận link http(s) hợp lệ; trả None nếu không dùng được (chặn javascript:, dấu nháy…)."""
    if not isinstance(u, str):          # None / NaN từ pandas
        return None
    u = u.strip()
    if not u.lower().startswith(("http://", "https://")) or len(u) > 2000:
        return None
    if any(ch in u for ch in "\"'<> \t\n"):
        return None
    return u


def looks_like_page(u):
    """Link trang sản phẩm chứ không phải link ảnh (để nhắc người dùng)."""
    low = (u or "").lower().split("?")[0]
    if low.endswith((".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif")):
        return False
    return not any(k in low for k in ("/file/", "/image", "/img", "cdn", "images", "photo"))


def img_tag(src, cls, alt=""):
    """referrerpolicy=no-referrer: nhiều CDN (Shopee, Lazada…) chặn ảnh khi thấy trang khác nhúng."""
    return (f'<img class="{cls}" src="{escape(src, quote=True)}" alt="{escape(alt, quote=True)}" '
            f'loading="lazy" referrerpolicy="no-referrer">')


def item_src(item_id, image_url, thumbs):
    """Ảnh tải lên được ưu tiên; không có thì dùng link."""
    t = thumbs.get(item_id) if thumbs else None
    return data_uri(t) if t else clean_url(image_url)
