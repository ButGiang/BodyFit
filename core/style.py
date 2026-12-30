"""Giao diện: theme CSS + các khối HTML dùng chung."""
from html import escape

import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700;800&display=swap');
:root{
  --bf-primary:#4F46E5; --bf-ink:#111827; --bf-muted:#6B7280; --bf-line:#E6E8F0; --bf-card:#FFFFFF;
  --bf-green:#059669; --bf-amber:#D97706; --bf-red:#DC2626;
  --bf-shadow:0 1px 2px rgba(16,24,40,.04),0 6px 20px rgba(16,24,40,.05);
}
html, body, [data-testid="stAppViewContainer"], [data-testid="stSidebar"], p, label, input, textarea,
button, li, td, th, h1, h2, h3, h4, h5, [data-testid="stMarkdownContainer"]{
  font-family:'Be Vietnam Pro',-apple-system,'Segoe UI',Roboto,sans-serif;
}
[data-testid="stHeader"]{background:transparent;}
.block-container, [data-testid="stMainBlockContainer"]{padding-top:2rem;padding-bottom:4rem;max-width:1180px;}

/* Sidebar */
[data-testid="stSidebar"]{background:#FFFFFF;border-right:1px solid var(--bf-line);}
[data-testid="stSidebarNav"] a{border-radius:10px;padding:.45rem .75rem;margin:2px 0;}
[data-testid="stSidebarNav"] a[aria-current="page"]{background:#EEF2FF;}
[data-testid="stSidebarNav"] a[aria-current="page"] span{color:var(--bf-primary);font-weight:600;}
[data-testid="stNavSectionHeader"]{text-transform:uppercase;font-size:.7rem;letter-spacing:.08em;color:var(--bf-muted);}

/* Hàng thẻ cao bằng nhau (container key bắt đầu bằng eqrow) */
[class*="st-key-eqrow"] [data-testid="stHorizontalBlock"]{align-items:stretch;}
[class*="st-key-eqrow"] [data-testid="stColumn"] > div,
[class*="st-key-eqrow"] [data-testid="stColumn"] > div > [data-testid="stVerticalBlock"],
[class*="st-key-eqrow"] [data-testid="stColumn"] > [data-testid="stVerticalBlock"]{height:100%;}
[class*="st-key-eqrow"] [data-testid="stColumn"] [class*="st-key-card"]{height:100%;box-sizing:border-box;}
@media (max-width:640px){[class*="st-key-eqrow"] [data-testid="stColumn"] [class*="st-key-card"]{height:auto;}}

/* Thẻ (container có key bắt đầu bằng card) */
[class*="st-key-card"]{background:var(--bf-card);border:1px solid var(--bf-line);border-radius:18px;
  padding:1.25rem 1.35rem;box-shadow:var(--bf-shadow);}
[data-testid="stForm"]{background:var(--bf-card);border:1px solid var(--bf-line);border-radius:18px;
  padding:1.4rem 1.5rem;box-shadow:var(--bf-shadow);}

/* Nút */
.stButton button, .stDownloadButton button, [data-testid="stFormSubmitButton"] button, .stLinkButton a{
  border-radius:10px;font-weight:600;}
button[kind="primary"], button[kind="primaryFormSubmit"],
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"]{
  background:linear-gradient(135deg,#6366F1,#4F46E5);border:none;box-shadow:0 4px 12px rgba(79,70,229,.25);}
button[kind="primary"]:hover, [data-testid="stBaseButton-primary"]:hover{filter:brightness(1.06);}
[data-testid="stPageLink"] a{border:1px solid var(--bf-line);background:#fff;border-radius:10px;padding:.35rem .9rem;}

/* Ô nhập, bảng, expander, tab */
[data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="select"] > div, [data-baseweb="textarea"]{border-radius:10px !important;}
[data-testid="stDataFrame"]{border-radius:12px;overflow:hidden;}
[data-testid="stExpander"] details{border-radius:14px;border:1px solid var(--bf-line);background:#fff;}
[data-testid="stTabs"] [data-baseweb="tab-list"]{gap:.25rem;}
[data-testid="stTabs"] button[data-baseweb="tab"]{padding:.5rem .9rem;font-weight:600;}
[data-testid="stAlert"]{border-radius:12px;}
/* Ẩn gợi ý mặc định 'Press Enter to submit form' của ô nhập trong form */
[data-testid="InputInstructions"]{display:none !important;}

/* Tiêu đề trang */
.bf-hero{margin:0 0 1.6rem;}
.bf-eyebrow{font-size:.74rem;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:var(--bf-primary);}
.bf-title{font-size:2rem;font-weight:800;color:var(--bf-ink);letter-spacing:-.02em;line-height:1.2;margin:.25rem 0;}
.bf-sub{color:var(--bf-muted);font-size:1rem;}

/* KPI */
.bf-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:1rem;margin-bottom:1.2rem;}
.bf-kpi{background:#fff;border:1px solid var(--bf-line);border-radius:18px;padding:1.1rem 1.2rem;box-shadow:var(--bf-shadow);}
.bf-kpi-icon{width:40px;height:40px;border-radius:12px;display:flex;align-items:center;justify-content:center;margin-bottom:.8rem;}
.bf-kpi-label{font-size:.82rem;color:var(--bf-muted);font-weight:500;}
.bf-kpi-value{font-size:1.75rem;font-weight:800;color:var(--bf-ink);letter-spacing:-.02em;line-height:1.25;}
.bf-kpi-value small{font-size:.9rem;font-weight:600;color:var(--bf-muted);margin-left:.25rem;}
.bf-kpi-sub{font-size:.8rem;color:var(--bf-muted);margin-top:.15rem;}

/* Thẻ nội dung */
.bf-card-title{font-weight:700;font-size:1.05rem;color:var(--bf-ink);}
.bf-card-sub{font-size:.85rem;color:var(--bf-muted);margin:.15rem 0 .6rem;}
.bf-group{font-size:.7rem;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--bf-muted);margin:1rem 0 .5rem;}
.bf-chips{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:.6rem;}
.bf-chip{background:#F8F9FC;border:1px solid var(--bf-line);border-radius:12px;padding:.6rem .8rem;}
.bf-chip-l{display:block;font-size:.76rem;color:var(--bf-muted);}
.bf-chip-v{font-size:1.1rem;font-weight:700;color:var(--bf-ink);}
.bf-chip-v small{font-weight:500;color:var(--bf-muted);font-size:.76rem;margin-left:.15rem;}
.bf-row{display:flex;justify-content:space-between;padding:.55rem 0;border-bottom:1px dashed var(--bf-line);font-size:.9rem;}
.bf-row:last-child{border-bottom:none;}
.bf-row span{color:var(--bf-muted);} .bf-row b{color:var(--bf-ink);}

/* BMI */
.bf-gauge{position:relative;height:10px;border-radius:99px;margin:1.4rem 0 .45rem;
  background:linear-gradient(90deg,#60A5FA 0 17.5%,#34D399 17.5% 40%,#FBBF24 40% 50%,#F87171 50% 100%);}
.bf-gauge-dot{position:absolute;top:50%;width:18px;height:18px;border-radius:50%;background:#fff;
  border:4px solid var(--bf-ink);transform:translate(-50%,-50%);box-shadow:0 2px 6px rgba(0,0,0,.2);}
.bf-gauge-scale{position:relative;height:1.1rem;font-size:.7rem;color:var(--bf-muted);}
.bf-gauge-scale span{position:absolute;top:0;transform:translateX(-50%);white-space:nowrap;}
.bf-gauge-scale span:first-child{transform:none;}
.bf-gauge-scale span:last-child{transform:translateX(-100%);}
.bf-big{font-size:2.2rem;font-weight:800;color:var(--bf-ink);letter-spacing:-.02em;}
.bf-pill{display:inline-block;font-size:.75rem;font-weight:700;padding:.2rem .6rem;border-radius:99px;background:#EEF2FF;color:var(--bf-primary);margin-left:.4rem;vertical-align:middle;}

/* Bước */
.bf-step{display:flex;gap:.8rem;align-items:center;margin-bottom:1rem;}
.bf-step-num{width:32px;height:32px;flex:none;border-radius:10px;background:#EEF2FF;color:var(--bf-primary);font-weight:800;display:flex;align-items:center;justify-content:center;}
.bf-step-title{font-weight:700;color:var(--bf-ink);font-size:1.02rem;}
.bf-step-sub{font-size:.82rem;color:var(--bf-muted);}

/* Kết quả */
.bf-result{display:flex;gap:1.2rem;align-items:center;padding:1.2rem;border-radius:16px;margin:.4rem 0 1rem;
  background:linear-gradient(135deg,#EEF2FF,#F5F3FF);border:1px solid #E0E7FF;}
.bf-result.warn{background:linear-gradient(135deg,#FFFBEB,#FEF3C7);border-color:#FDE68A;}
.bf-result.bad{background:linear-gradient(135deg,#FEF2F2,#FEE2E2);border-color:#FECACA;}
.bf-size{min-width:84px;height:84px;padding:0 .7rem;border-radius:22px;color:#fff;font-size:2rem;font-weight:800;
  display:flex;align-items:center;justify-content:center;background:linear-gradient(135deg,#6366F1,#4F46E5);
  box-shadow:0 10px 24px rgba(79,70,229,.3);}
.bf-result.warn .bf-size{background:linear-gradient(135deg,#F59E0B,#D97706);box-shadow:0 10px 24px rgba(217,119,6,.3);}
.bf-result.bad .bf-size{background:linear-gradient(135deg,#EF4444,#DC2626);box-shadow:0 10px 24px rgba(220,38,38,.3);}
.bf-result-eyebrow{font-size:.72rem;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:var(--bf-muted);}
.bf-result-title{font-size:1.4rem;font-weight:800;color:var(--bf-ink);}
.bf-result-sub{color:var(--bf-muted);font-size:.86rem;}
.bf-tiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(92px,1fr));gap:.6rem;margin:.3rem 0 1.1rem;}
.bf-tile{border:1px solid var(--bf-line);border-radius:12px;padding:.55rem;text-align:center;background:#fff;}
.bf-tile.best{border:2px solid var(--bf-primary);box-shadow:0 0 0 4px rgba(79,70,229,.1);}
.bf-tile-size{font-weight:800;font-size:1.15rem;color:var(--bf-ink);}
.bf-tile-st{font-size:.74rem;font-weight:600;}
.s-vua{color:var(--bf-green);} .s-chat{color:var(--bf-red);} .s-rong{color:var(--bf-amber);} .s-na{color:var(--bf-muted);}
.bf-zone{padding:.75rem 0;border-bottom:1px dashed var(--bf-line);}
.bf-zone:last-child{border-bottom:none;}
.bf-zone-head{display:flex;justify-content:space-between;align-items:center;font-weight:600;color:var(--bf-ink);font-size:.92rem;}
.bf-tag{font-size:.74rem;font-weight:700;padding:.15rem .6rem;border-radius:99px;white-space:nowrap;}
.bf-tag.sua{background:#F5F3FF;color:#6D28D9;} .bf-marker.sua{background:#7C3AED;} .s-sua{color:#6D28D9;}
.bf-tag.thieu{background:#F0F9FF;color:#0369A1;} .bf-marker.thieu{background:#0284C7;} .s-thieu{color:#0369A1;}
.bf-tag.vua{background:#ECFDF5;color:#047857;} .bf-tag.chat{background:#FEF2F2;color:#B91C1C;} .bf-tag.rong{background:#FFFBEB;color:#B45309;}
.bf-tag.cat{background:#EEF2FF;color:var(--bf-primary);}
.bf-taglist{display:flex;flex-wrap:wrap;gap:.35rem;margin-top:.35rem;}


/* Màu sắc, phối đồ */
.bf-sw{display:inline-block;border-radius:8px;border:1px solid rgba(17,24,39,.15);vertical-align:middle;
  margin-right:.3rem;flex:none;}
.bf-sw.empty{background:repeating-linear-gradient(45deg,#F3F4F6 0 4px,#fff 4px 8px);}
.bf-flat{display:flex;justify-content:center;background:linear-gradient(180deg,#F8F9FC,#EEF0F7);
  border-radius:16px;padding:1rem .5rem;margin-bottom:.8rem;}
.bf-ratio{display:flex;height:14px;border-radius:99px;overflow:hidden;border:1px solid var(--bf-line);margin:.3rem 0 .4rem;}
.bf-ratio span{display:block;height:100%;}
.bf-tip{font-size:.86rem;padding:.45rem .7rem;border-radius:10px;margin:.3rem 0;line-height:1.5;}
.bf-tip.good{background:#ECFDF5;color:#065F46;} .bf-tip.warn{background:#FFFBEB;color:#92400E;}
.bf-tip.info{background:#F1F5FF;color:#3730A3;}
.bf-pal{display:flex;flex-wrap:wrap;gap:.4rem;margin:.3rem 0 .6rem;}
.bf-chipc{display:inline-flex;align-items:center;gap:.15rem;font-size:.78rem;padding:.22rem .6rem .22rem .3rem;
  border-radius:99px;background:#fff;border:1px solid var(--bf-line);color:#374151;}
.bf-chipc b{color:var(--bf-ink);font-weight:700;margin-left:.25rem;}
.bf-dots{display:inline-flex;gap:.1rem;vertical-align:middle;margin-left:.35rem;}
.bf-item-img{height:170px;border-radius:12px;background:#fff;border:1px solid var(--bf-line);overflow:hidden;
  display:flex;align-items:center;justify-content:center;margin:0 0 .7rem;}
.bf-item-img img{width:100%;height:100%;object-fit:contain;}
.bf-item-img.empty{background:linear-gradient(180deg,#F8F9FC,#EEF0F7);}
.bf-detail-img{border-radius:14px;background:#fff;border:1px solid var(--bf-line);padding:.4rem;margin:0 0 .8rem;
  display:flex;justify-content:center;}
.bf-detail-img img{max-width:100%;max-height:300px;object-fit:contain;border-radius:10px;}
.bf-thumb{width:34px;height:34px;object-fit:cover;border-radius:8px;vertical-align:middle;margin-right:.45rem;
  border:1px solid var(--bf-line);background:#fff;}
/* Thẻ món trong Tủ đồ: bấm vào cả thẻ để xem chi tiết (nút trong suốt phủ kín thẻ) */
[class*="st-key-card_item_"],[class*="st-key-card_itemsel_"]{position:relative;cursor:pointer;
  transition:transform .15s,box-shadow .15s,border-color .15s;}
[class*="st-key-card_item_"]:hover{transform:translateY(-2px);border-color:#C7D2FE;
  box-shadow:0 10px 26px rgba(79,70,229,.12);}
[class*="st-key-card_itemsel_"]{border:2px solid var(--bf-primary);box-shadow:0 0 0 4px rgba(79,70,229,.10);}
[class*="st-key-open_"],[class*="st-key-open_"] *{position:static !important;}
[class*="st-key-open_"]{margin:0 !important;height:0 !important;min-height:0 !important;}
[class*="st-key-open_"] button{position:absolute !important;inset:0;width:100%;height:100%;z-index:5;
  opacity:0;cursor:pointer;border:none;background:transparent;}
.bf-tag.sel{background:var(--bf-primary);color:#fff;margin-left:.3rem;}
.bf-hint{font-size:.74rem;color:var(--bf-muted);margin:.25rem 0 0;}
.bf-tag.ref{background:#ECFDF5;color:#047857;font-weight:600;margin-left:.3rem;}
.bf-tag.est{background:#F3F4F6;color:var(--bf-muted);font-weight:600;margin-left:.3rem;}
.bf-chip.est{border-style:dashed;background:#fff;}
.bf-chip.est .bf-chip-v{color:var(--bf-muted);}

/* Ghi chú: dáng người, cảnh báo lệch size */
.bf-note{border-radius:14px;padding:.85rem 1rem;margin:.2rem 0 1rem;font-size:.88rem;line-height:1.55;
  background:#F5F7FF;border:1px solid #E0E7FF;color:#374151;}
.bf-note b{color:var(--bf-ink);}
.bf-note.warn{background:#FFFBEB;border-color:#FDE68A;}
.bf-track{position:relative;height:8px;background:#F1F3F9;border-radius:99px;margin:.65rem 0 .45rem;}
.bf-range{position:absolute;top:0;bottom:0;background:#BBF0D6;border-radius:99px;}
.bf-marker{position:absolute;top:50%;width:16px;height:16px;border-radius:50%;transform:translate(-50%,-50%);
  border:3px solid #fff;box-shadow:0 0 0 1px rgba(0,0,0,.1),0 2px 4px rgba(0,0,0,.15);}
.bf-marker.vua{background:var(--bf-green);} .bf-marker.chat{background:var(--bf-red);} .bf-marker.rong{background:var(--bf-amber);}
.bf-zone-foot{display:flex;gap:1.1rem;flex-wrap:wrap;font-size:.76rem;color:var(--bf-muted);}

/* Tủ đồ */
.bf-item-name{font-weight:700;color:var(--bf-ink);font-size:1rem;margin:.55rem 0 .1rem;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}
.bf-item-meta{font-size:.8rem;color:var(--bf-muted);margin-bottom:.6rem;}

/* Trạng thái trống, sidebar */
.bf-empty{text-align:center;padding:1.8rem 1rem .8rem;}
.bf-empty-icon{width:76px;height:76px;margin:0 auto 1rem;border-radius:22px;background:#EEF2FF;display:flex;align-items:center;justify-content:center;}
.bf-empty-title{font-size:1.25rem;font-weight:800;color:var(--bf-ink);}
.bf-empty-text{color:var(--bf-muted);max-width:460px;margin:.35rem auto 0;}
.bf-side{font-size:.78rem;color:var(--bf-muted);padding:.8rem .9rem;border-radius:12px;background:#F8F9FC;border:1px solid var(--bf-line);line-height:1.6;}
.bf-side b{color:var(--bf-ink);}

@media (max-width:640px){
  .bf-title{font-size:1.6rem;}
  .bf-size{min-width:64px;height:64px;font-size:1.5rem;border-radius:18px;}
  .bf-result{gap:.9rem;padding:1rem;}
}
</style>
"""

# Biểu tượng nét (kiểu Lucide), vẽ bằng SVG để không phụ thuộc emoji
ICONS = {
    "ruler": '<path d="M21.3 15.3a2.4 2.4 0 0 1 0 3.4l-2.6 2.6a2.4 2.4 0 0 1-3.4 0L2.7 8.7a2.41 2.41 0 0 1 0-3.4l2.6-2.6a2.41 2.41 0 0 1 3.4 0Z"/><path d="m14.5 12.5 2-2"/><path d="m11.5 9.5 2-2"/><path d="m8.5 6.5 2-2"/><path d="m17.5 15.5 2-2"/>',
    "weight": '<circle cx="12" cy="5" r="3"/><path d="M6.5 8a2 2 0 0 0-1.905 1.46L2.1 18.5A2 2 0 0 0 4 21h16a2 2 0 0 0 1.925-2.54L19.4 9.5A2 2 0 0 0 17.48 8Z"/>',
    "activity": '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>',
    "shirt": '<path d="M20.38 3.46 16 2a4 4 0 0 1-8 0L3.62 3.46a2 2 0 0 0-1.34 2.23l.58 3.47a1 1 0 0 0 .99.84H6v10c0 1.1.9 2 2 2h8a2 2 0 0 0 2-2V10h2.15a1 1 0 0 0 .99-.84l.58-3.47a2 2 0 0 0-1.34-2.23z"/>',
    "calendar": '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
    "box": '<path d="M21 8 12 3 3 8v8l9 5 9-5Z"/><path d="m3 8 9 5 9-5M12 13v8"/>',
}
TONES = {
    "indigo": ("#4F46E5", "#EEF2FF"), "emerald": ("#059669", "#ECFDF5"),
    "amber": ("#D97706", "#FFFBEB"), "rose": ("#E11D48", "#FFF1F2"), "sky": ("#0284C7", "#F0F9FF"),
}


def icon(name, color="#4F46E5", size=20):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24" '
            f'fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
            f'{ICONS[name]}</svg>')


def apply_theme():
    st.markdown(CSS, unsafe_allow_html=True)


def render(s):
    """Hiện HTML. Gộp dòng + bỏ thụt lề để markdown không hiểu nhầm thành khối code."""
    st.markdown(" ".join(line.strip() for line in s.splitlines() if line.strip()),
                unsafe_allow_html=True)


def esc(x):
    return escape("" if x is None else str(x))


def page_header(title, subtitle="", eyebrow="BodyFit"):
    render(f"""<div class="bf-hero"><div class="bf-eyebrow">{esc(eyebrow)}</div>
               <div class="bf-title">{esc(title)}</div><div class="bf-sub">{esc(subtitle)}</div></div>""")


def card(key):
    """Container được tạo kiểu thành thẻ trắng bo góc."""
    return st.container(key=f"card_{key}")


def card_title(title, sub=""):
    render(f'<div class="bf-card-title">{esc(title)}</div>'
           + (f'<div class="bf-card-sub">{esc(sub)}</div>' if sub else ""))


def step(num, title, sub=""):
    render(f"""<div class="bf-step"><div class="bf-step-num">{num}</div>
               <div><div class="bf-step-title">{esc(title)}</div><div class="bf-step-sub">{esc(sub)}</div></div></div>""")


def group_label(text):
    render(f'<div class="bf-group">{esc(text)}</div>')


def kpi(label, value, unit="", sub="", icon_name="ruler", tone="indigo"):
    color, soft = TONES[tone]
    u = f"<small>{esc(unit)}</small>" if unit else ""
    return (f'<div class="bf-kpi"><div class="bf-kpi-icon" style="background:{soft}">{icon(icon_name, color)}</div>'
            f'<div class="bf-kpi-label">{esc(label)}</div><div class="bf-kpi-value">{esc(value)}{u}</div>'
            f'<div class="bf-kpi-sub">{esc(sub)}</div></div>')


def kpi_grid(cards):
    render('<div class="bf-grid">' + "".join(cards) + "</div>")


def empty_state(title, text, icon_name="ruler"):
    render(f"""<div class="bf-empty"><div class="bf-empty-icon">{icon(icon_name, "#4F46E5", 34)}</div>
               <div class="bf-empty-title">{esc(title)}</div><div class="bf-empty-text">{esc(text)}</div></div>""")


def fmt(v, digits=1):
    """Số gọn: 92.0 → 92, 25.5 → 25.5"""
    return f"{v:.{digits}f}".rstrip("0").rstrip(".") if v is not None else "—"
