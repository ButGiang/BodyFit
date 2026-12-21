from core.body import body_shape, estimate_missing
from core.fit import size_verdict, zone_offset
from core.config import CATEGORIES, STYLES, default_style, styles_for
from core.db import brand_offset, connect, get_chart, get_hw, init, latest_values, save_item, save_session, add_feedback, backup_bytes, restore
from core.fit import df_to_chart, df_to_hw, evaluate, rows_to_wide, size_conflicts


BODY = {"chest": 92, "shoulder": 44, "torso": 62, "waist": 78, "hip": 94, "foot_len": 25.5}
SHIRT = {"S": {"chest": 96, "shoulder": 42}, "M": {"chest": 100, "shoulder": 44},
         "L": {"chest": 104, "shoulder": 46}, "XL": {"chest": 110, "shoulder": 48}}


def test_best_size_is_m():
    res = evaluate(BODY, SHIRT, "ao")
    assert res[0]["size"] == "M" and res[0]["score"] == 0
    assert res[-1]["size"] in ("S", "XL")


def test_tight_penalised_more_than_loose():
    res = {r["size"]: r for r in evaluate(BODY, SHIRT, "ao")}
    assert res["S"]["detail"]["chest"]["status"] == "chat"
    assert res["XL"]["detail"]["chest"]["status"] == "rong"


def test_pref_loose_moves_up():
    res = evaluate(BODY, SHIRT, "ao", pref="rong")
    assert res[0]["size"] in ("L", "XL")


def test_stretch_allows_smaller():
    assert evaluate(BODY, {"S": {"chest": 96}}, "ao", stretch=True)[0]["score"] == 0


def test_body_chart_shoes():
    shoes = {"42": {"foot_len": 26.0}, "41": {"foot_len": 25.5}, "40": {"foot_len": 25.0}}
    assert evaluate(BODY, shoes, "giay", chart_type="body")[0]["size"] == "41"
    assert evaluate(BODY, {"L": SHIRT["L"], "M": SHIRT["M"]}, "ao")[0]["size"] == "M"


def test_missing_zone_ranks_last():
    res = evaluate(BODY, {"A": {"sleeve": 60}, "M": {"chest": 100}}, "ao")
    assert res[0]["size"] == "M" and res[-1]["n"] == 0


def test_hw_only_chart():
    hw = {"29": {"height": (160, 168), "weight": (55, 60)},
          "30": {"height": (165, 172), "weight": (60, 66)},
          "31": {"height": (168, 175), "weight": (66, 72)}}
    res = evaluate({"height": 170}, {}, "quan", hw=hw, weight=65)
    assert res[0]["size"] == "30" and res[0]["score"] == 0
    assert res[0]["hw"]["weight"]["status"] == "vua"


def test_hw_conflict_height_vs_weight():
    hw = {"M": {"height": (163, 170), "weight": (55, 63)},
          "L": {"height": (170, 176), "weight": (63, 70)}}
    res = evaluate({"height": 166}, {}, "ao", hw=hw, weight=68)
    c = size_conflicts(res, ["M", "L"], "ao", res[0]["size"])
    assert c["by_zone"] == {"height": "M", "weight": "L"}
    assert any("cân nặng" in a for a in c["advice"])


def test_estimate_missing():
    full, est = estimate_missing({"height": 170, "chest": 92}, 65)
    assert "chest" not in est and full["chest"] == 92
    assert 25 <= est["foot_len"] <= 27 and 74 <= est["inseam"] <= 79
    assert 70 <= est["waist"] <= 85 and 85 <= est["hip"] <= 100
    assert estimate_missing({"chest": 92}, 65) == ({"chest": 92}, {})


def test_estimated_zone_half_weight():
    chart = {"S": {"chest": 96}}
    full = evaluate(BODY, chart, "ao")[0]["score"]
    half = evaluate(BODY, chart, "ao", estimated={"chest"})[0]["score"]
    assert half == full / 2


def test_body_shape():
    assert body_shape({"chest": 100, "waist": 80})["key"] == "the_thao"
    assert body_shape({"chest": 92, "waist": 80})["key"] == "can_doi"
    assert body_shape({"chest": 98, "waist": 94})["key"] == "day_bung"
    assert body_shape({"chest": 98}) is None


def test_conflict_waist_needs_bigger():
    body = {"chest": 92, "shoulder": 44, "waist": 92}
    shirts = {"M": {"chest": 100, "shoulder": 44, "waist": 96},
              "L": {"chest": 106, "shoulder": 46, "waist": 104}}
    res = evaluate(body, shirts, "ao")
    c = size_conflicts(res, ["M", "L"], "ao", res[0]["size"])
    assert c["by_zone"]["shoulder"] == "M" and c["by_zone"]["waist"] == "L"
    assert "eo cần L" in c["advice"][0]
    assert size_conflicts(evaluate(BODY, {"M": SHIRT["M"]}, "ao"), ["M"], "ao") is None


def test_dress_shirt_neck():
    body = {"neck": 38, "chest": 92, "shoulder": 44}
    shirts = {"38": {"neck": 38, "chest": 102, "shoulder": 44},
              "39": {"neck": 39.5, "chest": 104, "shoulder": 44.5},
              "41": {"neck": 41, "chest": 108, "shoulder": 46}}
    assert evaluate(body, shirts, "so_mi")[0]["size"] == "39"


def test_df_to_chart_inch_flat():
    import pandas as pd
    df = pd.DataFrame({"size": ["M", None], "chest": [20.0, 21.0], "shoulder": [17.0, None]})
    chart = df_to_chart(df, ["chest", "shoulder"], unit="inch", flat=True)
    assert chart == {"M": {"chest": 101.6, "shoulder": 43.2}}


def test_every_category_has_valid_styles():
    for cat, c in CATEGORIES.items():
        s = styles_for(cat)
        if c["group"] == "shoe":
            assert s == [] and default_style(cat) is None
        else:
            assert s and default_style(cat) in s
    assert default_style("jogger") == "jogger"
    assert len(STYLES["top"]) >= 6 and len(STYLES["bottom"]) >= 10


def test_oversize_style_accepts_big_chest():
    big = {"XL": {"chest": 118, "shoulder": 50}}
    reg = evaluate(BODY, big, "ao", style="regular")[0]
    ovs = evaluate(BODY, big, "ao", style="oversize")[0]
    assert reg["detail"]["chest"]["status"] == "rong"
    assert ovs["detail"]["chest"]["status"] == "vua" and ovs["score"] < reg["score"]


def test_skinny_flags_loose_thigh():
    jeans = {"30": {"waist": 79, "hip": 97, "thigh": 64}}
    body = {"waist": 78, "hip": 94, "thigh": 55}
    assert evaluate(body, jeans, "quan_jean", style="skinny")[0]["detail"]["thigh"]["status"] == "rong"
    assert evaluate(body, jeans, "quan_jean", style="wide")[0]["detail"]["thigh"]["status"] == "chat"


def test_df_to_hw():
    import pandas as pd
    df = pd.DataFrame({"size": ["M", "L", None], "h_min": [1.63, 170, 1], "h_max": [1.70, None, 2],
                       "w_min": [63, 70, 1], "w_max": [55, 78, 2]})
    assert df_to_hw(df) == {"M": {"height": (163.0, 170.0), "weight": (55.0, 63.0)},
                            "L": {"height": (170.0, 170.0), "weight": (70.0, 78.0)}}


def test_rows_to_wide():
    rows = [{"size": "M", "zone": "chest", "value": 100}, {"size": "L", "zone": "chest", "value": 104},
            {"size": "M", "zone": "xxx", "value": 1}]
    assert rows_to_wide(rows, ["chest"]) == [{"size": "M", "chest": 100}, {"size": "L", "chest": 104}]


def test_db_roundtrip(tmp_path):
    c = connect(tmp_path / "t.db"); init(c)
    save_session(c, "2026-01-01", 66, {"chest": 90, "waist": 80})
    save_session(c, "2026-02-01", 65, {"chest": 92})
    latest = {z: v for z, v, _ in latest_values(c)}
    assert latest == {"chest": 92, "waist": 80}
    iid = save_item(c, "ao", "Acme", "Tee", "", False, "garment", SHIRT,
                    hw={"M": {"height": (165, 172)}, "XXL": {"weight": (80, 90)}})
    assert list(get_chart(c, iid)) == ["S", "M", "L", "XL"]
    assert get_hw(c, iid) == {"M": {"height": (165, 172)}, "XXL": {"weight": (80, 90)}}
    add_feedback(c, iid, "M", "chat")
    off, n = brand_offset(c, "acme", "ao")
    assert n == 1 and off < 0
    data = backup_bytes(c)
    c2 = connect(tmp_path / "t2.db"); init(c2); restore(c2, data)
    assert list(get_chart(c2, iid)) == ["S", "M", "L", "XL"]


# ---------- màu sắc / phối đồ ----------
from core.colors import (PALETTE, delta_e, dominant_colors, flatlay_svg, info, nearest, random_outfits,
                         score_outfit, skin_from_quiz, suggest_colors)
from core.db import (delete_item, delete_outfit, get_outfit_layers, get_setting, list_items, list_outfits,
                     save_outfit, set_item_colors, set_setting)

P = {k: v[1] for k, v in PALETTE.items()}


def test_color_basics():
    assert nearest(P["den"]) == ("den", 0.0)
    assert info(P["den"])["neutral"] and info(P["navy"])["neutral"]
    assert not info(P["do"])["neutral"]
    assert info("#FF0000")["name"] in ("Đỏ", "Tông đỏ")
    assert delta_e(P["trang"], P["trang"]) == 0


def test_neutral_outfit_scores_high():
    r = score_outfit({"inner": {"c1": P["trang"]}, "outer": {"c1": P["navy"]},
                      "bottom": {"c1": P["kaki"]}, "shoe": {"c1": P["nau"]}})
    assert r["score"] >= 8.5 and r["scheme"] == "Trung tính"


def test_too_many_accents_and_clash():
    r = score_outfit({"inner": {"c1": P["do"]}, "outer": {"c1": P["vang_mu_tat"]},
                      "bottom": {"c1": P["xanh_la"]}, "shoe": {"c1": P["tim"]}})
    assert r["score"] < 6 and any(k == "warn" for k, _ in r["notes"])


def test_same_color_top_bottom_flagged():
    r = score_outfit({"inner": {"c1": P["navy"]}, "bottom": {"c1": "#1E2A46"}})
    assert any("bệt" in t for _, t in r["notes"])


def test_loud_shoes_vs_echo():
    base = {"inner": {"c1": P["trang"]}, "bottom": {"c1": P["xanh_jean"]}, "shoe": {"c1": P["do"]}}
    assert any("quá nổi" in t for _, t in score_outfit(base)["notes"])
    echo = dict(base, outer={"c1": P["do"]})
    assert any("lặp lại màu" in t for _, t in score_outfit(echo)["notes"])


def test_suggest_and_random():
    s = suggest_colors({"bottom": {"c1": P["xanh_jean"]}}, "inner", k=5)
    assert len(s) == 5 and s[0]["score"] >= s[-1]["score"]
    pool = {"inner": [{"id": 1, "cat": "ao", "c1": P["trang"]}, {"id": 2, "cat": "ao", "c1": P["do"]}],
            "outer": [{"id": 3, "cat": "ao_khoac", "c1": P["navy"]}],
            "bottom": [{"id": 4, "cat": "quan", "c1": P["kaki"]}], "shoe": []}
    import random as _r
    outs = random_outfits(pool, n=2, rng=_r.Random(1))
    assert len(outs) == 2 and all({"inner", "bottom", "shoe"} <= set(o) for o in outs)
    assert all(o["shoe"].get("suggested") for o in outs)


def test_skin_quiz_and_note():
    assert skin_from_quiz(["am", "am", "lanh"]) == "am"
    assert skin_from_quiz(["am", "lanh", "trung_tinh"]) == "trung_tinh"
    r = score_outfit({"inner": {"c1": P["cam_dat"]}, "bottom": {"c1": P["navy"]}}, skin="lanh")
    assert any("tông lạnh" in t for _, t in r["notes"])


def test_flatlay_svg():
    svg = flatlay_svg({"inner": {"c1": P["trang"], "cat": "polo", "c2": P["navy"]},
                       "outer": {"c1": P["xanh_reu"], "cat": "blazer"},
                       "bottom": {"c1": P["kaki"], "cat": "quan_short"}, "shoe": {"c1": P["nau"], "cat": "dep"}})
    assert svg.startswith("<svg") and svg.endswith("</svg>") and P["xanh_reu"] in svg
    assert "stroke-dasharray" in flatlay_svg({})


def test_dominant_colors_skips_background():
    import io
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (100, 100), "white")
    d = ImageDraw.Draw(img)
    d.rectangle([20, 20, 80, 60], fill=(200, 30, 30))
    d.rectangle([20, 60, 80, 80], fill=(30, 50, 140))
    buf = io.BytesIO(); img.save(buf, "PNG")
    cols = dominant_colors(buf.getvalue(), 3)
    assert all(info(c["hex"])["L"] < 90 for c in cols)
    assert delta_e(cols[0]["hex"], "#C81E1E") < 15


def test_db_colors_outfits(tmp_path):
    c = connect(tmp_path / "o.db"); init(c)
    iid = save_item(c, "ao", "A", "Tee", "", False, "garment", {"M": {"chest": 100}}, color1=P["navy"])
    set_item_colors(c, iid, P["trang"], P["navy"])
    row = list_items(c).iloc[0]
    assert row["color1"] == P["trang"] and row["color2"] == P["navy"]
    oid = save_outfit(c, "Đi làm", "Đi làm", "", 8.5, {
        "inner": {"id": iid, "cat": "ao", "c1": P["trang"], "label": "Tee"},
        "bottom": {"cat": "quan", "c1": P["kaki"]}, "outer": None})
    assert set(get_outfit_layers(c, oid)) == {"inner", "bottom"}
    delete_item(c, iid)
    assert "id" not in get_outfit_layers(c, oid)["inner"]
    set_setting(c, "skin_tone", "am"); set_setting(c, "skin_tone", "lanh")
    assert get_setting(c, "skin_tone") == "lanh" and get_setting(c, "x", "d") == "d"
    delete_outfit(c, oid)
    assert list_outfits(c).empty


# ---------- rà soát: các lỗi logic đã sửa ----------
def test_brand_offset_only_circumference_and_scaled_for_shoes():
    assert zone_offset("ao", "chest", -2) == -2 and zone_offset("ao", "sleeve", -2) == 0
    assert zone_offset("quan_jean", "inseam", 3) == 0
    assert zone_offset("giay", "foot_len", -4) == -1.0 and zone_offset("giay", "foot_width", -4) == 0
    shoes = {"41": {"foot_len": 25.5}, "42": {"foot_len": 26.0}}
    # hãng hay chật: -4 cm vòng ≈ -1 cm chiều dài giày → nên lên 42, không nhảy lố
    r = evaluate({"foot_len": 25.5}, shoes, "giay", chart_type="body", offset=-4)
    assert r[0]["size"] == "42"


def test_partial_size_ranked_after_complete():
    chart = {"M": {"chest": 100, "shoulder": 44}, "L": {"chest": 104}}   # L thiếu vai
    res = evaluate(BODY, chart, "ao")
    assert res[0]["size"] == "M" and res[1]["partial"]


def test_stretch_does_not_relax_neck():
    shirts = {"38": {"neck": 37, "chest": 102}}
    body = {"neck": 38, "chest": 92}
    assert evaluate(body, shirts, "so_mi", stretch=True)[0]["detail"]["neck"]["status"] == "chat"


def test_size_verdict():
    res = {r["size"]: r for r in evaluate(BODY, SHIRT, "ao")}
    assert size_verdict(res["M"]) == "vua" and size_verdict(res["S"]) == "chat"
    assert size_verdict(res["XL"]) == "rong" and size_verdict(None) == "na"


def test_estimate_blends_measured_and_bmi():
    full, est = estimate_missing({"height": 170, "chest": 104}, 65)    # ngực to, cân nặng vừa
    assert "chest" not in est and 84 <= est["waist"] <= 88               # giữa 92 (ngực−12) và ~78.7 (BMI)


def test_brand_offset_uses_prediction(tmp_path):
    c = connect(tmp_path / "b.db"); init(c)
    a = save_item(c, "ao", "Acme", "A", "", False, "garment", {"M": {"chest": 100}})
    b = save_item(c, "ao", "Zeta", "B", "", False, "garment", {"M": {"chest": 100}})
    add_feedback(c, a, "M", "chat", predicted="chat")     # app đã báo chật → đúng → không hiệu chỉnh
    add_feedback(c, b, "M", "chat", predicted="vua")      # app báo vừa → sai → hãng nhỏ hơn
    assert brand_offset(c, "acme", "ao") == (0.0, 1)
    off, n = brand_offset(c, "zeta", "ao")
    assert n == 1 and off < 0


def test_seed_demo_not_duplicated(tmp_path):
    from core.db import seed_demo
    c = connect(tmp_path / "s.db"); init(c)
    assert seed_demo(c) is True and seed_demo(c) is False
    assert len(list_items(c)) == 7


def test_old_feedback_table_migrates(tmp_path):
    import sqlite3
    p = tmp_path / "old.db"
    raw = sqlite3.connect(p)
    raw.execute("CREATE TABLE items(id INTEGER PRIMARY KEY, category TEXT NOT NULL, brand TEXT, name TEXT, "
                "url TEXT, stretch INTEGER NOT NULL DEFAULT 0, chart_type TEXT NOT NULL DEFAULT 'garment', "
                "note TEXT, created_at TEXT NOT NULL DEFAULT (date('now')))")
    raw.execute("CREATE TABLE feedback(id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL, size TEXT NOT NULL, "
                "result TEXT NOT NULL, note TEXT, created_at TEXT NOT NULL DEFAULT (date('now')))")
    raw.execute("INSERT INTO items(category, brand) VALUES ('ao', 'Old')")
    raw.execute("INSERT INTO feedback(item_id, size, result) VALUES (1, 'M', 'rong')")
    raw.commit(); raw.close()
    c = connect(p); init(c)
    off, n = brand_offset(c, "old", "ao")
    assert n == 1 and off > 0                              # phản hồi cũ: coi như app đoán vừa
