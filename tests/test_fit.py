from core.body import body_shape, estimate_missing
from core.fit import size_verdict, zone_offset
from core.config import CATEGORIES, STYLES, default_style, styles_for
from core.db import brand_offset, connect, get_chart, get_hw, init, latest_values, save_item, save_session, add_feedback, backup_bytes, restore
from core.fit import df_to_chart, df_to_hw, evaluate, rows_to_wide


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
    big = {"XL": {"chest": 113, "shoulder": 50}}
    reg = evaluate(BODY, big, "ao", style="regular")[0]
    ovs = evaluate(BODY, big, "ao", style="oversize")[0]
    assert reg["detail"]["chest"]["status"] == "rong"
    assert ovs["detail"]["chest"]["status"] == "vua" and ovs["score"] < reg["score"]


def test_skinny_flags_loose_thigh():
    jeans = {"30": {"waist": 79, "hip": 97, "thigh": 64}}
    body = {"waist": 78, "hip": 94, "thigh": 55}
    assert evaluate(body, jeans, "quan_jean", style="skinny")[0]["detail"]["thigh"]["status"] == "rong"
    assert evaluate(body, jeans, "quan_jean", style="baggy")[0]["detail"]["thigh"]["status"] == "thieu"


def test_df_to_hw():
    import pandas as pd
    df = pd.DataFrame({"size": ["M", "L", None], "h_min": [1.63, 170, 1], "h_max": [1.70, None, 2],
                       "w_min": [63, 70, 1], "w_max": [55, 78, 2]})
    assert df_to_hw(df) == {"M": {"height": (163.0, 170.0), "weight": (55.0, 63.0)},
                            "L": {"height": (170.0, 300.0), "weight": (70.0, 78.0)}}   # chỉ ghi "từ 170" → để ngỏ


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


# ---------- hình người 2D ----------
def test_body_figure_html():
    from core.figure import ZDEF, body_figure_html
    from core.config import ZONES
    assert set(ZDEF) == {z[0] for z in ZONES}                   # mọi vùng đo đều có trên hình
    html = body_figure_html({"chest": 92, "height": 163}, {"waist": 78.7})
    assert html.count('class="z z-') == len(ZDEF)
    assert "92 cm" in html and "≈ 78.7 cm" in html and "Chưa đo" in html
    assert ".stApp:has(.zc-chest:hover)" in html
    assert html.count('class="bf-tip2 tip-') == len(ZDEF)
    assert "Một vòng quanh ngực" in html and ".tip-chest{" not in html
    from core.config import ZONE_DESC
    assert set(ZONE_DESC) == set(ZDEF)
    from core.figure import chip_tip
    ct = chip_tip("calf", {}, {"calf": 38.3})
    assert 'class="bf-ctip"' in ct and "≈ 38.3 cm" in ct and "bắp chân" in ct
    assert ".stApp:has(.zc-calf:hover) .tip-calf" not in html   # rê ô danh sách không bật tooltip trên hình


# ---------- lưu trữ SQLite / PostgreSQL, sao lưu JSON, đăng nhập ----------
def test_to_pg_translation():
    from core.db import to_pg
    q = to_pg("SELECT GROUP_CONCAT(a || ':' || b, ', ') FROM t WHERE x = ? AND y = ?")
    assert q == "SELECT string_agg(a || ':' || b, ', ') FROM t WHERE x = %s AND y = %s"
    assert to_pg("SELECT '5%'") == "SELECT '5%%'"


def _schema_tables(text):
    import re
    out = {}
    for name, body in re.findall(r"CREATE TABLE IF NOT EXISTS (\w+) \((.*?)\n\);", text, flags=re.S):
        cols = {l.strip().split()[0] for l in body.splitlines()
                if l.strip() and not l.strip().startswith(("PRIMARY KEY", "--"))}
        out[name] = cols
    return out


def test_pg_schema_matches_sqlite():
    from core.db import SCHEMA
    a = _schema_tables(SCHEMA["sqlite"].read_text("utf-8"))
    b = _schema_tables(SCHEMA["pg"].read_text("utf-8"))
    assert a == b and len(a) == 11


def test_json_backup_roundtrip(tmp_path):
    from core.db import seed_demo, list_outfits, get_setting, set_setting, save_outfit, add_feedback, sessions
    import json
    c = connect(tmp_path / "a.db"); init(c); seed_demo(c)
    iid = int(list_items(c)["id"].iloc[0])
    add_feedback(c, iid, "41", "vua", predicted="vua")
    save_outfit(c, "Đi làm", "Đi làm", "", 9.0, {"inner": {"id": iid, "cat": "polo", "c1": "#FFFFFF"}})
    set_setting(c, "skin_tone", "am")
    data = backup_bytes(c)
    obj = json.loads(data)
    assert obj["app"] == "BodyFit" and len(obj["tables"]["items"]) == 7
    c2 = connect(tmp_path / "b.db"); init(c2); seed_demo(c2); restore(c2, data)
    assert len(list_items(c2)) == 7 and len(list_outfits(c2)) == 1
    assert get_setting(c2, "skin_tone") == "am"
    new_id = save_item(c2, "ao", "X", "Y", "", False, "garment", {"M": {"chest": 100}})
    assert new_id > max(r["id"] for r in obj["tables"]["items"])      # id tiếp tục sau dữ liệu khôi phục


def test_restore_from_old_sqlite_file(tmp_path):
    import sqlite3
    p = tmp_path / "old.db"
    raw = sqlite3.connect(p)
    raw.executescript("""
      CREATE TABLE sessions(id INTEGER PRIMARY KEY, measured_at TEXT, weight REAL, note TEXT);
      CREATE TABLE body_values(session_id INTEGER, zone TEXT, value_cm REAL);
      CREATE TABLE items(id INTEGER PRIMARY KEY, category TEXT, brand TEXT, name TEXT, url TEXT,
                         stretch INTEGER, chart_type TEXT, note TEXT, created_at TEXT);
      CREATE TABLE chart_values(item_id INTEGER, size TEXT, pos INTEGER, zone TEXT, value_cm REAL);
      INSERT INTO sessions VALUES (1, '2026-12-22', 63, 'cũ');
      INSERT INTO body_values VALUES (1, 'height', 163), (1, 'hip', 96);
      INSERT INTO items VALUES (5, 'ao', 'Old', 'Tee', NULL, 0, 'garment', NULL, '2026-12-01');
      INSERT INTO chart_values VALUES (5, 'M', 0, 'chest', 100);""")
    raw.commit(); raw.close()
    c = connect(tmp_path / "new.db"); init(c)
    restore(c, p.read_bytes())
    assert {z: v for z, v, _ in latest_values(c)} == {"height": 163, "hip": 96}
    assert get_chart(c, 5) == {"M": {"chest": 100}}
    try:
        restore(c, b"not a backup")
        assert False
    except ValueError:
        pass


def test_numpy_ids_accepted(tmp_path):
    import numpy as np
    from core.db import get_item
    c = connect(tmp_path / "n.db"); init(c)
    iid = save_item(c, "ao", "A", "B", "", False, "garment", {"M": {"chest": 100}})
    assert get_item(c, np.int64(iid))["name"] == "B"


def test_auth():
    from core.auth import check_login, hash_password, verify_password
    h = hash_password("mat-khau-123", iterations=1000)
    assert h.startswith("pbkdf2_sha256$1000$") and verify_password("mat-khau-123", h)
    assert not verify_password("sai", h) and not verify_password("x", "rác") and not verify_password("x", None)
    assert check_login(" Giang ", "mat-khau-123", "giang", h)
    assert not check_login("khac", "mat-khau-123", "giang", h) and not check_login("giang", "x", "giang", h)
    assert not check_login("", "mat-khau-123", "", h)


# ---------- mẫu chuẩn ----------
REFS = [{"id": 1, "category": "ao", "style": "regular", "stretch": False, "chart_type": "garment",
         "values": {"chest": 104, "shoulder": 48}},
        {"id": 2, "category": "ao", "style": "oversize", "stretch": False, "chart_type": "garment",
         "values": {"chest": 120}},
        {"id": 3, "category": "polo", "style": "regular", "stretch": False, "chart_type": "garment",
         "values": {"chest": 98}}]


def test_personal_bounds_same_category_and_style():
    from core.fit import personal_bounds
    p = personal_bounds(REFS, {"chest": 92, "shoulder": 47}, "ao", "regular")
    assert [r["id"] for r in p["refs"]] == [1]
    assert p["bounds"] == {"chest": (10.0, 14.0), "shoulder": (-0.5, 2.5)}
    assert personal_bounds(REFS, {"chest": 92}, "ao", "regular", exclude_id=1)["bounds"] == {}
    assert personal_bounds(REFS, {"chest": 92}, "ao", None)["refs"][0]["id"] == 1     # None → kiểu mặc định


def test_evaluate_with_reference_changes_pick():
    from core.fit import personal_bounds
    body = {"chest": 92, "shoulder": 47}
    chart = {"M": {"chest": 100, "shoulder": 46}, "L": {"chest": 104, "shoulder": 48}}
    assert evaluate(body, chart, "ao", style="regular")[0]["size"] == "M"
    p = personal_bounds(REFS, body, "ao", "regular")
    r = evaluate(body, chart, "ao", style="regular", personal=p)
    assert r[0]["size"] == "L" and r[0]["detail"]["chest"]["ref"]
    assert {x["size"]: x for x in r}["M"]["detail"]["chest"]["status"] == "chat"
    # bảng "số đo cơ thể phù hợp" không dùng mẫu chuẩn
    rb = evaluate(body, {"M": {"chest": 92}}, "ao", chart_type="body", personal=p)
    assert not rb[0]["detail"]["chest"]["ref"]


def test_reference_stretch_and_warning():
    from core.fit import bounds, personal_bounds, ref_warnings
    body = {"chest": 92, "shoulder": 47}
    p = personal_bounds(REFS, body, "ao", "regular")
    lo_plain = bounds("ao", "chest", stretch=False, personal=p)[0]
    assert bounds("ao", "chest", stretch=True, personal=p)[0] == lo_plain - 4     # món mới co giãn, mẫu thì không
    ps = personal_bounds([dict(REFS[0], stretch=True)], body, "ao", "regular")
    assert bounds("ao", "chest", stretch=True, personal=ps)[0] == lo_plain        # mẫu đã co giãn → không nới thêm
    assert ref_warnings(p, "ao", "regular") == []
    far = personal_bounds([dict(REFS[0], values={"shoulder": 55})], body, "ao", "regular")
    assert ref_warnings(far, "ao", "regular")[0][0] == "shoulder"


def test_db_reference_roundtrip(tmp_path):
    from core.db import list_refs, set_ref
    c = connect(tmp_path / "r.db"); init(c)
    a = save_item(c, "ao", "Uniqlo", "Tee", "", False, "garment", SHIRT, style="regular", ref_size="L")
    b = save_item(c, "ao", "X", "Y", "", False, "garment", SHIRT, ref_size="XXXL")    # size không có → bỏ
    refs = list_refs(c)
    assert len(refs) == 1 and refs[0]["id"] == a and refs[0]["values"] == SHIRT["L"]
    assert refs[0]["label"] == "Uniqlo · Tee"
    set_ref(c, b, "M"); set_ref(c, a, None)
    assert [r["id"] for r in list_refs(c)] == [b]
    assert list_items(c).set_index("id").loc[b, "ref_size"] == "M"


def test_shoe_mm_auto_convert():
    import pandas as pd
    from core.fit import mm_cells
    df = pd.DataFrame({"size": ["39", "40", "41", "42"], "foot_len": [24.0, 250.0, 25.5, 265.0],
                       "foot_width": [None, None, None, 95.0]})
    chart = df_to_chart(df, ["foot_len", "foot_width"])
    assert chart["40"]["foot_len"] == 25.0 and chart["42"] == {"foot_len": 26.5, "foot_width": 9.5}
    assert [(s, z) for s, z, _ in mm_cells(df, ["foot_len", "foot_width"])] == \
        [("40", "foot_len"), ("42", "foot_len"), ("42", "foot_width")]
    r = evaluate({"foot_len": 25}, chart, "giay", chart_type="body")
    assert r[0]["size"] == "40" and {x["size"]: x for x in r}["41"]["detail"]["foot_len"]["status"] == "vua"


def test_update_item(tmp_path):
    from core.db import add_feedback, get_item, list_feedback, list_refs, update_item
    c = connect(tmp_path / "u.db"); init(c)
    iid = save_item(c, "giay", "Li-Ning", "Soft Go 3", "", False, "body",
                    {"40": {"foot_len": 250.0}, "41": {"foot_len": 25.5}}, color1="#FFFFFF")
    add_feedback(c, iid, "41", "vua")
    update_item(c, iid, "Li-Ning", "Soft Go 3", "", False, "body", {"40": {"foot_len": 25.0}, "41": {"foot_len": 25.5}})
    assert get_chart(c, iid) == {"40": {"foot_len": 25.0}, "41": {"foot_len": 25.5}}
    assert get_item(c, iid)["color1"] == "#FFFFFF" and len(list_feedback(c, iid)) == 1
    a = save_item(c, "ao", "A", "Tee", "", False, "garment", SHIRT, ref_size="L")
    update_item(c, a, "A", "Tee 2", "", True, "garment", {"M": SHIRT["M"]}, hw={"M": {"height": (160, 170)}},
                style="slim")
    it = get_item(c, a)
    assert it["name"] == "Tee 2" and it["style"] == "slim" and it["stretch"] == 1 and it["ref_size"] is None
    assert get_hw(c, a) == {"M": {"height": (160, 170)}} and list_refs(c) == []


# ---------- ảnh sản phẩm ----------
def _png(w=1600, h=1200, mode="RGB"):
    import io, random
    from PIL import Image
    img = Image.new(mode, (w, h), (200, 30, 30, 120) if mode == "RGBA" else (200, 30, 30))
    px = img.load(); rnd = random.Random(1)
    for _ in range(20000):                       # nhiễu để ảnh khó nén như ảnh chụp
        x, y = rnd.randrange(w), rnd.randrange(h)
        px[x, y] = tuple(rnd.randrange(256) for _ in range(len(mode)))
    buf = io.BytesIO(); img.save(buf, "PNG"); return buf.getvalue()


def test_make_thumb_small():
    from core.images import data_uri, make_thumb, thumb_bytes
    raw = _png()
    t = make_thumb(raw)
    assert max(t["width"], t["height"]) == 480 and t["size"] <= 60_000 and t["size"] < len(raw) / 5
    assert data_uri(t).startswith("data:image/") and len(thumb_bytes(t)) == t["size"]
    assert make_thumb(_png(300, 200, "RGBA"))["width"] == 300               # ảnh nhỏ không phóng to


def test_clean_url_and_src():
    from core.images import clean_url, img_tag, item_src, looks_like_page
    assert clean_url(" https://cf.shopee.vn/file/abc ") == "https://cf.shopee.vn/file/abc"
    assert clean_url("javascript:alert(1)") is None and clean_url('https://x.com/a"onerror="x') is None
    assert not looks_like_page("https://cf.shopee.vn/file/abc") and not looks_like_page("https://x.vn/a.JPG?w=1")
    assert looks_like_page("https://shopee.vn/quan-kaki-i.123.456")
    assert 'referrerpolicy="no-referrer"' in img_tag("https://x.vn/a.jpg", "c")
    assert item_src(1, "https://x.vn/a.jpg", {1: {"mime": "image/webp", "data": "AA=="}}).startswith("data:")
    assert item_src(2, "https://x.vn/a.jpg", {}) == "https://x.vn/a.jpg" and item_src(3, "bad", {}) is None
    assert clean_url(float("nan")) is None and clean_url(None) is None


def test_db_images_and_backup(tmp_path):
    from core.db import get_images, image_stats, set_image_url, set_item_image, delete_item
    from core.images import make_thumb
    c = connect(tmp_path / "i.db"); init(c)
    a = save_item(c, "ao", "A", "Tee", "", False, "garment", SHIRT, image_url="https://x.vn/a.jpg")
    b = save_item(c, "ao", "B", "Tee", "", False, "garment", SHIRT)
    th = make_thumb(_png(800, 600))
    set_item_image(c, b, th)
    assert get_images(c)[b]["data"] == th["data"]
    assert image_stats(c) == {"uploaded": 1, "bytes": th["size"], "links": 1}
    assert list_items(c).set_index("id").loc[a, "image_url"] == "https://x.vn/a.jpg"
    c2 = connect(tmp_path / "j.db"); init(c2); restore(c2, backup_bytes(c))
    assert get_images(c2)[b]["data"] == th["data"]
    set_image_url(c, a, None); set_item_image(c, b, None)
    assert image_stats(c) == {"uploaded": 0, "bytes": 0, "links": 0}
    set_item_image(c, b, th); delete_item(c, b)
    assert get_images(c) == {}                                              # xoá món → xoá ảnh


# ---------- chấp nhận sửa đồ ----------
def test_alter_long_pants_become_ok():
    from core.fit import alterations
    body = {"waist": 81, "hip": 94, "thigh": 52, "inseam": 68}
    chart = {"30": {"waist": 80, "hip": 97, "thigh": 57, "inseam": 66},     # ngắn 2 cm → hơi chật
             "31": {"waist": 82, "hip": 99, "thigh": 58, "inseam": 74}}     # dài 6 cm
    plain = {r["size"]: r for r in evaluate(body, chart, "quan", style="regular")}
    assert plain["31"]["detail"]["inseam"]["status"] == "rong"
    r = evaluate(body, chart, "quan", style="regular", alter=True)
    d = {x["size"]: x for x in r}
    assert d["31"]["detail"]["inseam"]["status"] == "sua" and d["31"]["detail"]["inseam"]["fix"] == 6.0
    assert size_verdict(d["31"]) == "sua" and alterations(d["31"]) == [("lên gấu", 6.0)]
    assert d["31"]["score"] < plain["31"]["score"]


def test_alter_limits():
    body = {"chest": 92, "shoulder": 47, "sleeve": 55}
    short = evaluate(body, {"M": {"sleeve": 52}}, "so_mi", alter=True)[0]["detail"]["sleeve"]
    assert short["status"] == "chat" and short["fix"] is None                 # ngắn → không sửa được
    wide_sh = evaluate(body, {"L": {"shoulder": 52}}, "ao", alter=True)[0]["detail"]["shoulder"]
    assert wide_sh["status"] == "rong"                                         # vai rộng không sửa được
    huge = evaluate(body, {"XL": {"chest": 125}}, "ao", alter=True)[0]["detail"]["chest"]
    assert huge["status"] == "rong" and huge["fix"] is None                   # quá giới hạn bóp
    body_chart = evaluate({"inseam": 68}, {"M": {"inseam": 76}}, "quan", chart_type="body", alter=True)
    assert body_chart[0]["detail"]["inseam"]["status"] == "rong"              # bảng số đo cơ thể: không áp
    tie = evaluate({"inseam": 68}, {"A": {"inseam": 68}, "B": {"inseam": 73}}, "quan", alter=True)
    assert tie[0]["size"] == "A"                                               # vẫn ưu tiên size không phải sửa


def test_alter_respects_structure():
    from core.config import alter_rule
    assert alter_rule("hoodie", "regular", "torso") is None                    # bo gấu: không cắt thân
    assert alter_rule("ao_len", "regular", "chest") is None                    # dệt kim: không bóp
    assert alter_rule("jogger", "jogger", "waist") is None                     # cạp chun
    assert alter_rule("ao", "regular", "shoulder") is None and alter_rule("giay", None, "foot_len") is None
    assert alter_rule("quan", "flare", "inseam")[1] == 3                       # lên gấu nhiều mất loe
    assert alter_rule("quan_jean", "tapered", "inseam")[1] == 5
    assert alter_rule("quan_au", "straight", "inseam")[1] == 8                 # min(kiểu dáng, loại đồ)
    assert alter_rule("jogger", "jogger", "inseam")[2].startswith("tháo bo gấu")
    body = {"inseam": 68}
    flare = evaluate(body, {"M": {"inseam": 76}}, "quan", style="flare", alter=True)[0]["detail"]["inseam"]
    straight = evaluate(body, {"M": {"inseam": 76}}, "quan", style="straight", alter=True)[0]["detail"]["inseam"]
    assert flare["status"] == "rong" and flare["fix_max"] == 3
    assert straight["status"] == "sua" and straight["fix_note"] is None
    hood = evaluate({"torso": 61}, {"L": {"torso": 75}}, "hoodie", alter=True)[0]["detail"]["torso"]
    assert hood["status"] == "rong" and hood["fix"] is None


def test_alter_limit_counts_only_excess():
    """Giới hạn sửa so với phần dư ra khỏi khoảng vừa, không phải khoảng cách tới giữa khoảng."""
    def chest(garment, style):
        return evaluate({"chest": 92}, {"L": {"chest": garment}}, "ao", style=style, alter=True)[0]["detail"]["chest"]
    over = chest(92 + 23, "oversize")                                          # khoảng 14–22, dư quá 1 cm, tối đa 4
    assert over["status"] == "sua" and over["fix"] == 4
    assert chest(92 + 26, "oversize")["status"] == "sua"                       # vừa đúng giới hạn
    assert chest(92 + 26.5, "oversize")["status"] == "rong"


def test_alter_never_worse_and_always_reachable():
    """Mọi loại đồ × kiểu dáng × vùng sửa được: dư ít thì sửa được, trong giới hạn, điểm không xấu hơn khi tắt."""
    from core.config import alter_rule
    from core.fit import bounds
    n = 0
    for cat, v in CATEGORIES.items():
        for sty in styles_for(cat):
            for z in v["ease"]:
                rule = alter_rule(cat, sty, z)
                if not rule:
                    continue
                n += 1
                lo, hi, _ = bounds(cat, z, style=sty)
                last = 0
                for extra in (0.2, 0.5, 1, rule[1], rule[1] + 0.5, rule[1] + 5):
                    chart = {"M": {z: 100 + hi + extra}}
                    off = evaluate({z: 100}, chart, cat, style=sty)[0]
                    on = evaluate({z: 100}, chart, cat, style=sty, alter=True)[0]
                    d = on["detail"][z]
                    assert last <= on["score"] <= off["score"], (cat, sty, z, extra)
                    last = on["score"]
                    if extra <= rule[1]:
                        assert d["status"] == "sua" and extra <= d["fix"] <= rule[1], (cat, sty, z, extra)
                    else:
                        assert d["status"] == "rong" and d["fix"] is None, (cat, sty, z, extra)
    assert n > 200


def _alter_view(waist):
    from core.ui import result_view
    result_view({"waist": 78, "inseam": 76}, {"31": {"waist": waist, "inseam": 81}}, "quan", "garment", False,
                key="t", style="regular")


def test_alter_label_only_when_everything_else_fits():
    from streamlit.testing.v1 import AppTest
    for waist, expect in ((79, True), (76, False)):                            # 76: chật eo, sửa gấu không cứu được
        at = AppTest.from_function(_alter_view, kwargs={"waist": waist}, default_timeout=30).run()
        at.toggle(key="t_alter").set_value(True).run()
        assert not at.exception
        title = next(m.value for m in at.markdown if "bf-result-title" in m.value)
        assert ("Vừa nếu sửa" in title) is expect


# ---------- phản hồi: chỉ học từ số đo vòng ----------
def test_feedback_ignores_length_only_misfit(tmp_path):
    from core.fit import circ_verdict
    body = {"waist": 81, "inseam": 76}
    short = evaluate(body, {"31": {"waist": 82, "inseam": 72}}, "quan")[0]     # chỉ ống ngắn
    assert size_verdict(short) == "chat" and circ_verdict(short, "quan") == "vua"
    tight = evaluate(body, {"31": {"waist": 78, "inseam": 76}}, "quan")[0]
    assert circ_verdict(tight, "quan") == "chat"
    only_len = evaluate(body, {"31": {"inseam": 72}}, "quan")[0]
    assert circ_verdict(only_len, "quan") == "na" and circ_verdict(None, "quan") == "na"
    foot = evaluate({"foot_len": 25.5}, {"40": {"foot_len": 25.0}}, "giay", chart_type="body")[0]
    assert circ_verdict(foot, "giay") == size_verdict(foot) == "chat"

    c = connect(tmp_path / "f.db"); init(c)
    def off(brand, result, pred, circ):
        i = save_item(c, "quan", brand, "x", "", False, "garment", {"31": {"waist": 82}})
        add_feedback(c, i, "31", result, predicted=pred, predicted_circ=circ)
        return brand_offset(c, brand, "quan")
    assert off("A", "vua", "chat", "vua") == (0.0, 1)        # app chê ống ngắn, mặc vừa → không đổi số đo vòng
    assert off("B", "chat", "chat", "vua") == (0.0, 1)       # app đoán đúng
    assert off("C", "vua", "chat", "chat")[0] > 0            # app chê chật eo, mặc vừa → hãng may rộng hơn bảng
    assert off("D", "rong", "chat", "vua")[0] > 0
    assert off("E", "vua", "chat", "na") == (0.0, 0)         # không có số đo vòng → không suy ra gì
    assert off("F", "vua", "chat", None)[0] > 0              # phản hồi cũ: như trước


# ---------- body.db phải đủ dữ liệu khi chép riêng ----------
def test_sqlite_file_is_self_contained(tmp_path):
    from core.db import seed_demo
    p = tmp_path / "body.db"
    c = connect(p); init(c); seed_demo(c)                    # không đóng kết nối, giống tắt cửa sổ đột ngột
    c2 = connect(tmp_path / "new.db"); init(c2)
    restore(c2, p.read_bytes())
    assert len(list_items(c2)) == 7


def test_restore_empty_sqlite_file_keeps_data(tmp_path):
    import sqlite3
    from core.db import seed_demo
    p = tmp_path / "empty.db"
    raw = sqlite3.connect(p); raw.execute("PRAGMA journal_mode = WAL"); raw.close()
    c = connect(tmp_path / "x.db"); init(c); seed_demo(c)
    try:
        restore(c, p.read_bytes())
        assert False
    except ValueError as e:
        assert "body.db-wal" in str(e)
    assert len(list_items(c)) == 7


# ---------- rà soát logic chấm size ----------
CIRC_GROW = {"chest": 93, "shoulder": 45, "torso": 62, "neck": 38, "sleeve": 59, "waist": 79, "hip": 94,
             "thigh": 54, "inseam": 76}
CHARTS = {
    "ao": {s: {"chest": 96 + 4 * i, "shoulder": 43 + 1.5 * i, "torso": 67 + 2 * i}
           for i, s in enumerate(["S", "M", "L", "XL"])},
    "so_mi": {str(38 + i): {"neck": 38 + i, "chest": 100 + 4 * i, "shoulder": 44 + i, "sleeve": 59 + i,
                            "torso": 72 + i} for i in range(4)},
    "quan_jean": {str(29 + i): {"waist": 76 + 2.5 * i, "hip": 94 + 2.5 * i, "thigh": 55 + 1.5 * i, "inseam": 78}
                  for i in range(8)},
}


def _grow(d):
    from core.config import ZONE_KIND
    return {z: v + d * (1 if ZONE_KIND[z] == "circ" else 0.15) for z, v in CIRC_GROW.items()}


def test_bigger_body_never_gets_smaller_size():
    for cat, chart in CHARTS.items():
        order = list(chart)
        for sty in styles_for(cat):
            for pref in ("om", "vua", "rong"):
                for alter, stretch in ((False, False), (True, False), (False, True)):
                    picks = [order.index(evaluate(_grow(d / 2), chart, cat, style=sty, pref=pref, alter=alter,
                                                  stretch=stretch)[0]["size"]) for d in range(-20, 41)]
                    assert picks == sorted(picks), (cat, sty, pref, alter, stretch)


def test_short_shoes_are_not_green():
    from core.fit import overall_label
    def shoe(length):
        r = evaluate({"foot_len": 26}, {"x": {"foot_len": length}}, "giay", chart_type="body")[0]
        return overall_label(r["score"])[1]
    assert shoe(25.8) == shoe(26) == shoe(26.6) == "success"
    assert all(shoe(x) != "success" for x in (25, 25.4, 25.5, 25.7, 27, 28))
    assert shoe(25) == shoe(28) == "error"


def test_pref_skips_collar_and_waistband():
    from core.fit import bounds
    for pref in ("om", "rong"):
        assert bounds("so_mi", "neck", pref) == bounds("so_mi", "neck", "vua")
        for cat in ("quan_jean", "quan_au", "jogger"):
            assert bounds(cat, "waist", pref) == bounds(cat, "waist", "vua")
    assert bounds("ao", "waist", "om")[0] < bounds("ao", "waist", "vua")[0]            # eo áo vẫn theo ý thích
    assert bounds("quan_jean", "thigh", "rong")[0] > bounds("quan_jean", "thigh", "vua")[0]
    tight = evaluate({"waist": 80}, {"x": {"waist": 78}}, "quan_jean", pref="om")[0]
    exact = evaluate({"waist": 80}, {"x": {"waist": 81}}, "quan_jean", pref="rong")[0]
    assert size_verdict(tight) == "chat" and size_verdict(exact) == "vua"


def test_open_ended_height_weight(tmp_path):
    import pandas as pd
    from core.fit import close_ranges, hw_to_rows
    one = df_to_hw(pd.DataFrame([{"size": "L", "w_max": 70}]))
    assert one == {"L": {"weight": (0.0, 70.0)}}
    assert evaluate({}, {}, "ao", hw=one, weight=60)[0]["score"] == 0
    assert size_verdict(evaluate({}, {}, "ao", hw=one, weight=75)[0]) == "chat"
    # nhiều size "đến …": đầu dưới lấy từ size kề, nên người nhẹ không bị xếp vào size lớn
    up_to = df_to_hw(pd.DataFrame([{"size": "M", "w_max": 63}, {"size": "S", "w_max": 55}, {"size": "L", "w_max": 70}]))
    assert {s: r["weight"] for s, r in close_ranges(up_to).items()} == {"S": (0, 55), "M": (55, 63), "L": (63, 70)}
    assert [evaluate({}, {}, "ao", hw=up_to, weight=w)[0]["size"] for w in (45, 60, 68)] == ["S", "M", "L"]
    frm = df_to_hw(pd.DataFrame([{"size": "M", "w_min": 55}, {"size": "L", "w_min": 63}, {"size": "XL", "w_min": 70}]))
    assert [evaluate({}, {}, "ao", hw=frm, weight=w)[0]["size"] for w in (58, 66, 95)] == ["M", "L", "XL"]
    assert size_verdict(evaluate({}, {}, "ao", hw=frm, weight=95)[0]) == "vua"
    # một giá trị ghi ở cả hai ô vẫn là đúng số đó; mét và cm lẫn nhau vẫn hiểu
    assert df_to_hw(pd.DataFrame([{"size": "M", "h_min": 1.7, "h_max": 175}])) == {"M": {"height": (170.0, 175.0)}}
    # lưu rồi mở lại để sửa: ô để trống vẫn trống
    c = connect(tmp_path / "hw.db"); init(c)
    i = save_item(c, "ao", "A", "B", "", False, "garment", {}, hw=one)
    assert get_hw(c, i) == one and hw_to_rows(get_hw(c, i)) == [{"size": "L", "w_min": None, "w_max": 70.0}]
    assert df_to_hw(pd.DataFrame(hw_to_rows(get_hw(c, i)))) == one


def test_hw_text():
    from core.ui import hw_text
    assert (hw_text(0, 70), hw_text(70, 300), hw_text(63, 70)) == ("đến 70", "từ 70", "63 – 70")


def test_style_keeps_garment_body_length():
    from core.fit import bounds
    rng = lambda cat, sty: bounds(cat, "torso", style=sty)[:2]
    assert rng("ao", "slim") == (0, 8) and rng("so_mi", "slim") == (6, 14) and rng("blazer", "slim") == (8, 16)
    for cat in ("so_mi", "blazer", "hoodie", "ao_len", "polo", "ao"):
        lo, hi = rng(cat, "regular")
        s_lo, s_hi = rng(cat, "slim")
        assert s_lo == lo and s_hi <= hi + 0.01                                 # slim không dài hơn regular
        assert rng(cat, "boxy")[1] < hi                                         # boxy vẫn ngắn hơn
    shirt = evaluate({"torso": 62}, {"39": {"torso": 72}}, "so_mi", style="slim")[0]
    assert size_verdict(shirt) == "vua"


# ---------- form dáng quần ----------
JEAN_BODY = {"waist": 80, "hip": 95, "thigh": 55, "inseam": 76}
JEAN_OK = {"waist": 81, "hip": 99, "thigh": 61, "inseam": 76}


def _jean(style="regular", body=None, cat="quan_jean", kw=None, **zones):
    return evaluate({**JEAN_BODY, **(body or {})}, {"x": {**JEAN_OK, **zones}}, cat, style=style, **(kw or {}))[0]


def test_form_levels():
    from core.fit import result_label
    assert _jean()["form"] == {"level": "dep", "points": 0, "reasons": []}
    loose = _jean(thigh=66)                                                    # đùi dư 11 cm
    assert loose["form"]["level"] == "hoi" and "11 cm" in loose["form"]["reasons"][0]
    assert "form hơi thùng" in result_label(loose)[0]
    assert _jean(inseam=81)["form"]["level"] == "hoi"
    assert _jean(thigh=73, inseam=81)["form"]["level"] == "xau"
    assert _jean(thigh=66, style="wide")["form"]["level"] != "xau"
    assert _jean(style="straight", thigh=57)["form"]["level"] == "bo"                    # đùi thiếu 1 cm so với ống đứng
    assert _jean(hip=109, thigh=74, style="baggy")["form"]["level"] == "dep"   # rộng nhất của khoảng baggy
    assert _jean(hip=117, thigh=83, style="baggy")["form"]["level"] == "xau"   # baggy cũng có giới hạn
    pts = [_jean(thigh=t)["form"]["points"] for t in (64, 66, 68, 70)]
    gaps = [b - a for a, b in zip(pts, pts[1:])]
    assert gaps == sorted(gaps) and gaps[0] > 0                                # càng dư điểm trừ càng tăng nhanh


def test_form_ugly_is_never_success():
    from core.fit import result_label
    r = _jean(inseam=84.5, body={"thigh": 60}, thigh=63, kw={"estimated": {"waist"}})
    assert r["form"]["level"] == "xau" and result_label(r)[1] != "success"
    small = _jean(hip=102, thigh=62, inseam=80.5, style="wide", body={"hip": 80, "thigh": 42, "height": 158})
    assert small["form"]["level"] == "xau" and result_label(small)[1] != "success"


def test_form_scales_with_body_and_height():
    def pts(thigh, height=175):
        return _jean(thigh=thigh + 15, style="wide", body={"thigh": thigh, "height": height})["form"]["points"]
    assert pts(50) > pts(65) == 0                                              # cùng dư 15 cm, đùi nhỏ trông thùng hơn
    assert pts(50, 158) > pts(50, 168) == pts(50, 185)


def test_form_after_alteration_estimate_pref_and_reference():
    assert _jean(inseam=82, kw={"alter": True})["form"]["level"] == "dep"      # lên gấu xong thì đẹp
    assert _jean(thigh=80)["form"]["level"] == "xau"
    assert _jean(thigh=80, kw={"estimated": {"thigh"}})["form"]["level"] == "hoi"   # số ước lượng: chỉ nhắc nhẹ
    assert _jean(hip=103, thigh=66, kw={"pref": "rong"})["form"]["level"] == "dep"
    ref = {"bounds": {"thigh": (12, 16)}, "refs": [], "stretch": {}}
    assert _jean(thigh=70)["form"]["level"] != "dep"
    assert _jean(thigh=70, kw={"personal": ref})["form"]["level"] == "dep"     # giống món mẫu đang mặc


def test_form_scope():
    from core.config import PANTS_CATS, form_rule
    assert evaluate({"foot_len": 25.5}, {"41": {"foot_len": 26.5}}, "giay")[0]["form"] is None
    assert _jean(kw={"chart_type": "body"})["form"] is None
    assert evaluate({"waist": 80}, {"x": {"waist": 81}}, "quan")[0]["form"]["level"] == "na"
    for cat in PANTS_CATS:
        for sty in styles_for(cat):
            for z, (ok, bad) in form_rule(cat, sty).items():
                assert 0 < ok < bad, (cat, sty, z)
    assert form_rule("giay", None) is None


def test_form_never_beats_fit():
    """Có form hay không, size được chọn vẫn thuộc nhóm mặc được nếu nhóm đó có size nào."""
    import random
    from core.config import GOOD_SCORE
    rnd, changed = random.Random(5), 0
    for _ in range(3000):
        body = {**JEAN_BODY, "height": rnd.uniform(155, 185)}
        chart = {s: {"waist": 80 + rnd.uniform(-2, 5), "hip": 95 + rnd.uniform(0, 20),
                     "thigh": 55 + rnd.uniform(0, 25), "inseam": 76 + rnd.uniform(-3, 7)} for s in "ABCD"}
        res = evaluate(body, chart, "quan_jean", style=rnd.choice(styles_for("quan_jean")))
        low = min(r["score"] for r in res)
        if low > GOOD_SCORE:
            assert res[0]["score"] == low
        else:
            assert res[0]["score"] <= GOOD_SCORE
            changed += res[0]["score"] > low
    assert changed > 0


def test_form_breaks_tie_between_wearable_sizes():
    body = {"waist": 80, "hip": 85, "thigh": 45}
    chart = {"A": {"waist": 81, "hip": 91, "thigh": 54}, "B": {"waist": 81, "hip": 92, "thigh": 58}}
    res = evaluate(body, chart, "quan", style="wide")
    assert [r["score"] for r in res] == [0, 0] and res[0]["size"] == "A"       # B gần giữa khoảng hơn nhưng thùng
    assert res[1]["dev"] < res[0]["dev"] and res[1]["form"]["level"] == "hoi"


# ---------- ba lỗi nhãn / chọn size ----------
def test_stretch_does_not_size_down():
    chart = {"30": {"waist": 78, "hip": 96, "thigh": 57, "inseam": 76},
             "31": {"waist": 81, "hip": 99, "thigh": 59, "inseam": 78}}
    for stretch in (False, True):
        assert evaluate(JEAN_BODY, chart, "quan_jean", style="regular", stretch=stretch)[0]["size"] == "31"
    only30 = evaluate(JEAN_BODY, {"30": chart["30"]}, "quan_jean", stretch=True)[0]
    assert size_verdict(only30) == "vua"                                       # co giãn vẫn cho phép chật hơn
    shirts = {"S": {"chest": 96}, "M": {"chest": 101}}
    assert evaluate({"chest": 92}, shirts, "ao", stretch=True)[0]["size"] == "M"


def test_labels_do_not_contradict():
    from core.fit import result_label, size_label
    near = _jean(style="straight", thigh=57)                                             # đùi thiếu 1 cm
    assert size_label(near) == ("rong", "Hơi chật") and result_label(near) == ("Khá vừa, vòng đùi hơi chật", "success")
    assert size_label(_jean(inseam=73))[1] == "Hơi ngắn"
    assert size_label(_jean(waist=77)) == ("chat", "Chật")
    edge = evaluate({"waist": 80.1}, {"x": {"waist": 82.6}}, "quan_jean")[0]   # đúng mép +2,5
    assert size_verdict(edge) == "vua" and result_label(edge)[0] == "Rất vừa"
    heavy = evaluate({}, {}, "quan", hw={"L": {"weight": (60, 66)}}, weight=66.5)[0]
    assert result_label(heavy)[0] == "Khá vừa, cân nặng hơi vượt khoảng của size"


def test_missing_key_zone_is_not_a_good_fit():
    from core.fit import result_label, size_label
    only_len = evaluate(JEAN_BODY, {"31": {"inseam": 76}}, "quan_jean")[0]
    assert only_len["score"] == 0 and only_len["no_key"]
    assert result_label(only_len) == ("Chưa đủ dữ liệu để kết luận", "warning")
    assert size_label(only_len) == ("na", "Chưa đủ dữ liệu")
    no_body = evaluate({"inseam": 76}, {"31": JEAN_OK}, "quan_jean")[0]        # cơ thể chưa đo eo
    assert no_body["no_key"]
    by_weight = evaluate({"height": 170}, {}, "quan", hw={"30": {"weight": (60, 66)}}, weight=65)[0]
    assert result_label(by_weight)[0] == "Rất vừa"
    # size có eo được xếp trước size chỉ có độ dài
    res = evaluate(JEAN_BODY, {"A": {"hip": 99, "thigh": 59, "inseam": 76}, "B": {"waist": 81}}, "quan_jean")
    assert res[0]["size"] == "B"


def _form_view(zones):
    from core.ui import result_view
    result_view({"waist": 80, "hip": 95, "thigh": 55, "inseam": 76}, {"31": zones}, "quan_jean", "garment", False,
                key="p", style="regular")


def test_form_shown_in_ui():
    from streamlit.testing.v1 import AppTest
    for zones, words in (({**JEAN_OK, "thigh": 66}, ("Form dáng", "Hơi thùng", "Form: hơi thùng")),
                         (JEAN_OK, ("Rất vừa", "Form: đẹp")),
                         ({"inseam": 76}, ("Chưa đủ dữ liệu để kết luận", "Thiếu vòng eo"))):
        at = AppTest.from_function(_form_view, kwargs={"zones": zones}, default_timeout=30).run()
        assert not at.exception
        html = " ".join(m.value for m in at.markdown)
        assert all(w in html for w in words), (zones, html)
        assert not any(w in html for w in ("Điểm lệch", "tiêu chí", "hợp với size khác nhau"))


# ---------- món đang xem chính là mẫu chuẩn ----------
KAKI_BODY = {"waist": 81, "hip": 94, "thigh": 52, "inseam": 76, "outseam": 100}
KAKI = {"M": {"waist": 76, "hip": 91, "outseam": 101},
        "L": {"waist": 80, "hip": 94, "thigh": 56, "inseam": 76, "outseam": 103},
        "XL": {"waist": 86, "hip": 100, "outseam": 105}}


def _kaki_ref(size="L", iid=7):
    return {"id": iid, "category": "quan", "style": "straight", "stretch": False, "chart_type": "garment",
            "size": size, "values": KAKI[size], "offset": 1.0}


def test_reference_item_is_judged_by_itself():
    from core.fit import own_reference, result_label
    plain = evaluate(KAKI_BODY, KAKI, "quan", style="straight", offset=1.0)[0]
    assert result_label(plain)[0] != "Rất vừa"                                 # theo khoảng chung thì vẫn bị chê
    for size in KAKI:                                                          # size mẫu nào cũng phải ra đúng size đó
        p, chart = own_reference([_kaki_ref(size)], 7, KAKI_BODY, KAKI)
        best = evaluate(KAKI_BODY, chart, "quan", style="straight", personal=p)[0]
        assert best["size"] == size and result_label(best) == ("Rất vừa", "success")
        assert best["form"]["level"] == "dep"
    assert own_reference([_kaki_ref()], 8, KAKI_BODY, KAKI) is None
    assert own_reference([_kaki_ref()], 7, {"height": 170}, KAKI) is None


def test_reference_uses_same_brand_adjustment():
    from core.fit import personal_bounds
    new = {"L": {"waist": 80, "hip": 94, "inseam": 76}}                        # giống hệt món mẫu, cùng hãng
    for off in (-4.0, 1.0, 4.0):
        p = personal_bounds([{**_kaki_ref(), "offset": off}], KAKI_BODY, "quan", "straight")
        assert evaluate(KAKI_BODY, new, "quan", style="straight", personal=p, offset=off)[0]["score"] == 0
        raw = personal_bounds([{**_kaki_ref(), "offset": off}], KAKI_BODY, "quan", "straight", adjust=False)
        assert raw["bounds"]["waist"] == (-3, 1)
        assert p["bounds"]["inseam"] == raw["bounds"]["inseam"]                # hãng chỉ chỉnh số đo vòng


def test_reference_carries_brand_offset(tmp_path):
    from core.db import list_refs
    c = connect(tmp_path / "o.db"); init(c)
    i = save_item(c, "quan", "Coolmate", "Kaki", "", False, "garment", KAKI, style="straight", ref_size="L")
    assert list_refs(c)[0]["offset"] == 0
    add_feedback(c, i, "L", "vua", predicted="chat", predicted_circ="chat")
    assert list_refs(c)[0]["offset"] == brand_offset(c, "Coolmate", "quan")[0] > 0


# ---------- mẫu chuẩn là đồ đã sửa ----------
def test_altered_zones():
    from core.fit import altered_zones
    orig = {"waist": 82.0, "inseam": 81.0, "outseam": 106.0}
    assert altered_zones(orig, orig) == {}
    assert altered_zones(orig, {**orig, "inseam": 76}) == {"inseam": 76, "outseam": 101}    # lên gấu 5 cm
    assert altered_zones(orig, {**orig, "outseam": 102}) == {"outseam": 102, "inseam": 77}
    assert altered_zones(orig, {**orig, "inseam": 76, "outseam": 100}) == {"inseam": 76, "outseam": 100}
    assert altered_zones(orig, {**orig, "waist": 80, "inseam": 0}) == {"waist": 80}         # ô trống: bỏ qua
    now = {**orig, "inseam": 76, "outseam": 101}                               # đã lưu một lần rồi sửa lại
    assert altered_zones(orig, {**now, "inseam": 75}, now) == {"inseam": 75, "outseam": 100}
    assert altered_zones(orig, {**now, "inseam": 81}, now) == {}               # trả về như cũ


def test_altered_reference_uses_measurements_after_alteration(tmp_path):
    from core.db import get_item, list_refs, set_ref, set_ref_altered, update_item
    from core.fit import own_reference, personal_bounds, result_label
    chart = {"L": {"waist": 82, "hip": 100, "inseam": 81}, "XL": {"waist": 86, "hip": 104, "inseam": 82}}
    body = {"waist": 81, "hip": 94, "inseam": 76}
    c = connect(tmp_path / "alt.db"); init(c)
    i = save_item(c, "quan", "H", "Kaki", "", False, "garment", chart, style="straight", ref_size="L")
    pb = lambda: personal_bounds(list_refs(c), body, "quan", "straight")["bounds"]
    assert pb()["inseam"] == (3.5, 6.5)                                        # chưa sửa: lấy số trên bảng size
    set_ref_altered(c, i, {"inseam": 76})
    assert pb()["inseam"] == (-1.5, 1.5) and pb()["waist"] == (-1, 3)
    assert get_chart(c, i) == chart                                            # bảng size gốc giữ nguyên

    p, own = own_reference(list_refs(c), i, body, chart)
    best = evaluate(body, own, "quan", style="straight", personal=p)[0]
    assert best["size"] == "L" and result_label(best)[0] == "Rất vừa" and best["detail"]["inseam"]["garment"] == 76
    same = personal_bounds(list_refs(c), body, "quan", "straight")             # mua thêm món y hệt: phải lên gấu lại
    new = evaluate(body, {"L": chart["L"]}, "quan", style="straight", personal=same, alter=True)[0]
    assert new["detail"]["inseam"]["status"] == "sua" and new["detail"]["inseam"]["fix"] == 5

    c2 = connect(tmp_path / "alt2.db"); init(c2); restore(c2, backup_bytes(c))
    assert list_refs(c2)[0]["altered"] == {"inseam": 76}
    update_item(c, i, "H", "Kaki 2", "", False, "garment", chart, style="straight")
    assert list_refs(c)[0]["altered"] == {"inseam": 76}                        # sửa tên không mất
    set_ref(c, i, "XL")
    assert list_refs(c)[0]["altered"] == {}                                    # đổi size mẫu → nhập lại
    set_ref_altered(c, i, {"inseam": 76}); set_ref(c, i, None)
    assert get_item(c, i)["ref_altered"] is None


def test_altered_zone_is_not_brand_adjusted():
    from core.fit import personal_bounds
    ref = {**_kaki_ref(), "values": {**KAKI["L"], "waist": 81}, "altered": {"waist": 81}}
    b = personal_bounds([ref], KAKI_BODY, "quan", "straight")["bounds"]
    assert b["waist"] == (-2, 2) and b["hip"] == (-1, 3)                       # mông vẫn cộng 1 cm theo hãng


def test_old_database_gets_ref_altered(tmp_path):
    p = tmp_path / "old.db"
    c = connect(p); init(c)
    save_item(c, "quan", "H", "K", "", False, "garment", KAKI, ref_size="L")
    with c.tx() as t:
        t.execute("ALTER TABLE items DROP COLUMN ref_altered")
    init(c)
    from core.db import list_refs
    assert "ref_altered" in c.columns("items") and list_refs(c)[0]["values"] == KAKI["L"]


# ---------- món mẫu gắn với số đo cơ thể lúc thấy vừa ----------
GROW_BODY = {"height": 170, "waist": 81, "hip": 94, "thigh": 52, "inseam": 76}
GROW_CHART = {"L": {"waist": 82, "hip": 99, "thigh": 58, "inseam": 76},
              "XL": {"waist": 87, "hip": 104, "thigh": 61, "inseam": 77},
              "XXL": {"waist": 91, "hip": 107, "thigh": 63, "inseam": 77}}


def test_reference_follows_body_change(tmp_path):
    from core.db import confirm_ref, list_refs
    from core.fit import own_reference, personal_bounds, ref_drift, result_label
    c = connect(tmp_path / "g.db"); init(c)
    save_session(c, "2026-01-01", 65, GROW_BODY)
    i = save_item(c, "quan", "H", "Kaki", "", False, "garment", GROW_CHART, style="straight", ref_size="L")

    def look(body):
        p, ch = own_reference(list_refs(c), i, body, GROW_CHART)
        own = evaluate(body, ch, "quan", style="straight", personal=p)
        new = evaluate(body, GROW_CHART, "quan", style="straight",
                       personal=personal_bounds(list_refs(c), body, "quan", "straight"))
        return own[0]["size"], new[0]["size"], next(size_verdict(r) for r in own if r["size"] == "L")
    assert look(GROW_BODY) == ("L", "L", "vua") and ref_drift(list_refs(c)[0], GROW_BODY) == []
    fat = {**GROW_BODY, "waist": 89, "hip": 100, "thigh": 55}
    save_session(c, "2026-06-01", 75, fat)
    assert look(fat) == ("XXL", "XXL", "chat")                                 # tăng cân: món mẫu cũng chật
    assert ref_drift(list_refs(c)[0], fat) == [("waist", 81, 89), ("hip", 94, 100), ("thigh", 52, 55)]
    init(c)
    assert list_refs(c)[0]["body"]["waist"] == 81                              # mở lại app không ghi đè mốc cũ
    confirm_ref(c, i)                                                          # đo lại cho đúng, món vẫn vừa
    assert look(fat) == ("L", "L", "vua") and list_refs(c)[0]["body"]["weight"] == 75


def test_old_reference_gets_current_body(tmp_path):
    from core.db import list_refs, set_ref
    c = connect(tmp_path / "h.db"); init(c)
    save_session(c, "2026-01-01", 65, GROW_BODY)
    i = save_item(c, "quan", "H", "Kaki", "", False, "garment", GROW_CHART, ref_size="L")
    with c.tx() as t:
        t.execute("UPDATE items SET ref_body = NULL")
    init(c)
    assert list_refs(c)[0]["body"] == {**GROW_BODY, "weight": 65}
    set_ref(c, i, None)
    assert c.one("SELECT ref_body FROM items")["ref_body"] is None


def test_ref_body_for_unmeasured_zones():
    from core.fit import ref_body
    ref = {"body": {"height": 170, "waist": 80, "hip": 94, "weight": 65}}
    now = {"height": 170, "waist": 88, "hip": 100, "thigh": 58}
    assert ref_body(ref, now, estimated={"thigh"}) == {"height": 170, "waist": 80, "hip": 94, "thigh": 54.5}
    assert ref_body(ref, now)["thigh"] == 58                                   # đo sau khi đặt mẫu → dùng số đo đó
    assert ref_body({}, now) == now


# ---------- phản hồi không làm lệch hãng ----------
def test_altered_feedback_does_not_teach_brand(tmp_path):
    from core.db import list_feedback
    c = connect(tmp_path / "fb.db"); init(c)
    i = save_item(c, "quan", "H", "Kaki", "", False, "garment", {"L": {"waist": 87}})
    add_feedback(c, i, "L", "vua", predicted="rong", predicted_circ="rong", altered=True)
    assert brand_offset(c, "H", "quan") == (0.0, 0) and list_feedback(c, i)["altered"].tolist() == [1]
    add_feedback(c, i, "L", "vua", predicted="rong", predicted_circ="rong")
    assert brand_offset(c, "H", "quan")[0] < 0


def test_tiny_miss_does_not_teach_brand(tmp_path):
    from core.fit import feedback_prediction
    c = connect(tmp_path / "ti.db"); init(c)

    def off(waist, result, name):
        chart = {"L": {"waist": waist, "hip": 99}}
        r = evaluate(GROW_BODY, chart, "quan")[0]
        pred, circ = feedback_prediction(r, "quan", result)
        add_feedback(c, save_item(c, "quan", name, "x", "", False, "garment", chart), "L", result,
                     predicted=pred, predicted_circ=circ)
        return brand_offset(c, name, "quan")[0]
    assert off(79.9, "vua", "A") == 0 and off(79.9, "chat", "B") == 0          # "Hơi chật": vừa hay chật đều đúng
    assert off(79.9, "rong", "C") > 0
    assert off(79, "vua", "D") > 0 and off(82, "chat", "E") < 0                # lệch rõ thì vẫn học
    assert feedback_prediction(None, "quan", "vua") == (None, None)


def test_old_feedback_table_gets_altered(tmp_path):
    c = connect(tmp_path / "ofb.db"); init(c)
    with c.tx() as t:
        t.execute("ALTER TABLE feedback DROP COLUMN altered")
    init(c)
    i = save_item(c, "ao", "Z", "x", "", False, "garment", {"M": {"chest": 100}})
    add_feedback(c, i, "M", "chat", predicted="vua")
    assert brand_offset(c, "Z", "ao")[1] == 1


def test_style_width_order():
    """Đùi: mô tả nói kiểu nào rộng hơn thì khoảng độ vừa và ngưỡng form cũng phải rộng hơn."""
    from core.config import form_rule
    from core.fit import bounds
    for cat in ("quan_jean", "quan", "quan_au", "quan_short", "jogger"):
        order = [s for s in ("skinny", "slim", "tapered", "straight", "regular", "wide", "baggy") if s in styles_for(cat)]
        for i in (0, 1):
            fit = [bounds(cat, "thigh", style=s)[i] for s in order]
            form = [form_rule(cat, s)["thigh"][i] for s in order]
            assert fit == sorted(fit) and form == sorted(form), (cat, fit, form)


# ---------- form dáng và khoảng dư của áo ----------
TOPS = [k for k, v in CATEGORIES.items() if v["group"] == "top"]
TOP_ORDER = ["muscle", "slim", "regular", "relaxed", "boxy", "oversize"]
TOP_BODY = {"height": 172, "chest": 92, "waist": 80, "shoulder": 44, "bicep": 30, "torso": 62, "sleeve": 59, "neck": 38}


def _top(cat, style, d_chest=0.0, d_waist=0.0, body=None, **zones):
    """Áo nằm giữa khoảng vừa ở mọi vùng, cộng thêm phần dư d_* tính từ mức tối đa."""
    from core.config import waist_extra
    from core.fit import bounds
    b, chart = {**TOP_BODY, **(body or {})}, {}
    for z in CATEGORIES[cat]["ease"]:
        lo, hi, _ = bounds(cat, z, style=style, extra=waist_extra(cat, b))
        extra = {"chest": d_chest, "waist": d_waist}.get(z, 0)
        chart[z] = b[z] + (hi + extra if extra else (lo + hi) / 2)
    return evaluate(b, {"x": {**chart, **zones}}, cat, style=style)[0]


def test_top_style_width_order():
    from core.config import form_rule
    from core.fit import bounds
    for cat in TOPS:
        for z in ("chest", "waist", "bicep", "shoulder"):
            if z not in CATEGORIES[cat]["ease"]:
                continue
            for i in (0, 1):
                fit = [bounds(cat, z, style=s)[i] for s in TOP_ORDER]
                assert fit == sorted(fit), (cat, z, fit)
    for z in ("chest", "waist", "shoulder"):
        for i in (0, 1):
            form = [form_rule("ao", s)[z][i] for s in TOP_ORDER]
            assert form == sorted(form), (z, form)


def test_every_top_gets_form():
    from core.fit import result_label
    for cat in TOPS:
        for sty in styles_for(cat):
            good = _top(cat, sty)
            assert good["score"] == 0 and good["form"]["level"] == "dep", (cat, sty, good["form"])
            edge = _top(cat, sty, d_chest=0.01)                                # rộng nhất mà vẫn vừa → vẫn đẹp
            assert edge["form"]["level"] == "dep", (cat, sty, edge["form"])
            huge = _top(cat, sty, d_chest=14)
            assert huge["form"]["level"] == "xau" and result_label(huge)[1] != "success", (cat, sty)


def test_oversize_is_not_unlimited():
    from core.fit import result_label
    r = evaluate(TOP_BODY, {"x": {"chest": 124, "shoulder": 53, "waist": 116, "torso": 76}}, "ao", style="oversize")[0]
    assert r["form"]["level"] == "xau" and result_label(r)[1] == "error"
    tall, small = ({**TOP_BODY, "height": h} for h in (178, 158))
    pts = lambda b: evaluate(b, {"x": {"chest": 115}}, "ao", style="oversize")[0]["form"]["points"]
    assert pts(small) > pts(tall)                                              # người thấp dễ bị nuốt dáng


def test_top_shoulder_and_length_form():
    wide = _top("ao", "regular", shoulder=49)                                  # vai rộng hơn 5 cm
    assert wide["form"]["level"] == "hoi" and "Vai áo rộng hơn vai bạn 5 cm" in wide["form"]["reasons"][0]
    assert _top("ao", "oversize", shoulder=52)["form"]["level"] == "dep"       # oversize thì trễ vai là đúng kiểu
    assert _top("ao", "regular", torso=73)["form"]["level"] == "hoi"
    assert _top("so_mi", "regular", torso=73)["form"]["level"] == "dep"        # sơ mi vốn dài hơn áo thun
    assert _top("ao", "regular", shoulder=42)["form"]["level"] == "bo"
    only = evaluate(TOP_BODY, {"x": {"shoulder": 45, "torso": 66}}, "ao")[0]
    assert only["form"]["level"] == "na"


def test_straight_cut_top_fits_v_shape():
    """Áo cắt thân thẳng: vừa ngực thì eo tự dư theo độ chênh ngực − eo, không phải do chọn sai size."""
    for cat in ("ao", "polo", "ao_len", "so_mi"):
        for waist in (72, 80, 86):
            r = evaluate({**TOP_BODY, "waist": waist}, {"M": {"chest": 99, "waist": 97}}, cat)[0]
            assert r["detail"]["waist"]["status"] == "vua" and r["form"]["level"] == "dep", (cat, waist, r)
    belly = evaluate({**TOP_BODY, "waist": 90}, {"M": {"chest": 99, "waist": 97}}, "ao")[0]
    assert belly["detail"]["waist"]["hi"] == 13                                # bụng gần bằng ngực: không nới


def test_top_form_in_ui():
    from streamlit.testing.v1 import AppTest

    def view(cat, zones):
        from core.ui import result_view
        result_view({"chest": 92, "waist": 80, "shoulder": 44}, {"M": zones}, cat, "garment", False, key="t",
                    style="regular")
    for cat in ("polo", "so_mi", "ao_khoac"):
        at = AppTest.from_function(view, kwargs={"cat": cat, "zones": {"chest": 122, "shoulder": 45}},
                                   default_timeout=30).run()
        assert not at.exception
        html = " ".join(m.value for m in at.markdown)
        assert "Form dáng" in html and "Luộm thuộm" in html, cat


# ---------- ưu tiên số đo, thiếu mới dùng chiều cao / cân nặng ----------
def test_measurements_beat_height_weight():
    from core.fit import result_label
    chart = {"M": {"chest": 100, "shoulder": 44}, "L": {"chest": 104, "shoulder": 46}}
    hw = {"M": {"height": (163, 170), "weight": (55, 63)}, "L": {"height": (170, 176), "weight": (63, 70)}}
    body = {"height": 172, "chest": 92, "shoulder": 44}
    res = evaluate(body, chart, "ao", hw=hw, weight=68)
    assert res[0]["size"] == "M" and result_label(res[0])[0] == "Rất vừa"      # cân nặng hợp L nhưng số đo vừa M
    assert all(r["hw"] == {} for r in res)
    plain = evaluate(body, chart, "ao")
    assert [(r["size"], r["score"]) for r in res] == [(r["size"], r["score"]) for r in plain]


def test_height_weight_used_when_measurements_are_not_enough():
    hw = {"M": {"weight": (55, 63)}, "L": {"weight": (63, 70)}}
    # bảng size không có ngực
    no_chest = evaluate({"chest": 92, "torso": 62}, {"M": {"torso": 66}, "L": {"torso": 67}}, "ao", hw=hw, weight=68)
    assert no_chest[0]["size"] == "L" and no_chest[0]["hw"] and not no_chest[0]["no_key"]
    # bạn chưa đo ngực, app mới chỉ ước lượng
    chart = {"M": {"chest": 100}, "L": {"chest": 104}}
    est = evaluate({"chest": 92}, chart, "ao", hw=hw, weight=68, estimated={"chest"})
    assert est[0]["size"] == "L" and est[0]["hw"]
    assert evaluate({"chest": 92}, chart, "ao", hw=hw, weight=68)[0]["size"] == "M"
    # quần: eo là vùng quyết định, chỉ có dài chân thì chưa đủ
    pants = evaluate({"inseam": 76}, {"M": {"inseam": 76}, "L": {"inseam": 76}}, "quan", hw=hw, weight=68)
    assert pants[0]["size"] == "L"


def test_measured_size_ranks_before_height_weight_only_size():
    hw = {"M": {"height": (160, 170), "weight": (55, 63)}, "L": {"height": (165, 176), "weight": (63, 70)}}
    res = evaluate({"height": 168, "chest": 92}, {"M": {"chest": 100}}, "ao", hw=hw, weight=65)
    assert [r["size"] for r in res] == ["M", "L"]
    assert not res[0]["partial"] and res[1]["partial"] and res[1]["hw"]


def test_remeasured_shoulder_keeps_reference_fitting():
    """Đo lại vai (47 ôm theo cơ → 43,5 đo thẳng): áo mẫu vai 44 vẫn vừa, không bị coi là vai đã nhỏ đi."""
    from core.fit import own_reference, ref_drift, result_label
    old = {"height": 162, "chest": 92, "waist": 81, "shoulder": 47, "torso": 62}
    ref = {"id": 1, "category": "ao", "style": "regular", "chart_type": "garment", "size": "M",
           "values": {"chest": 99, "shoulder": 44, "torso": 67}, "body": old}
    new = {**old, "shoulder": 43.5}
    for body in (old, new):
        p, chart = own_reference([ref], 1, body, {"M": ref["values"]})
        best = evaluate(body, chart, "ao", style="regular", personal=p)[0]
        assert result_label(best)[0] == "Rất vừa" and ref_drift(ref, body) == []


def test_delete_feedback_undoes_brand_offset(tmp_path):
    from core.db import delete_feedback, list_feedback
    c = connect(tmp_path / "df.db"); init(c)
    i = save_item(c, "ao", "Acme", "A", "", False, "garment", {"M": {"chest": 100}})
    add_feedback(c, i, "M", "vua", predicted="vua")
    add_feedback(c, i, "M", "chat", predicted="vua")                           # bấm nhầm
    assert brand_offset(c, "Acme", "ao")[0] < 0
    delete_feedback(c, int(list_feedback(c, i)["id"].iloc[0]))
    assert brand_offset(c, "Acme", "ao") == (0.0, 1) and list_feedback(c, i)["result"].tolist() == ["vua"]


def test_real_kaki_fits_without_reference():
    """Chiếc kaki straight đang mặc vừa: cạp nhỏ hơn eo 1 cm, mông dư 0 → khoảng chung cũng phải coi là vừa."""
    from core.fit import result_label
    body = {"height": 162, "waist": 81, "hip": 94, "thigh": 52, "inseam": 68, "outseam": 92}
    kaki = {"L": {"waist": 80, "hip": 94, "thigh": 56, "inseam": 68, "outseam": 95}}
    for off in (0, 1):
        assert result_label(evaluate(body, kaki, "quan", style="straight", offset=off)[0])[1] == "success"


def test_looks_like_garment():
    from core.fit import looks_like_garment
    assert looks_like_garment({"M": {"chest": 104}}, "ao")                     # size M ngực 104: số đo áo
    assert looks_like_garment({"m ": {"chest": 104}}, "polo")
    assert looks_like_garment({"M": {"chest": 96, "torso": 68}}, "ao")         # có dài áo
    # bảng cơ thể thật (kể cả cỡ Âu Mỹ) và size lạ: không nhắc
    assert not looks_like_garment({"S": {"chest": 92}, "M": {"chest": 100}, "L": {"chest": 108}, "XL": {"chest": 118}}, "ao")
    assert not looks_like_garment({"52": {"chest": 104}}, "ao") and not looks_like_garment({}, "ao")
    assert not looks_like_garment({"M": {"waist": 104}}, "quan")


# ---------- kiểu rộng nhưng món đồ chưa đủ rộng ----------
def test_not_loose_enough_is_not_tight():
    from core.fit import feedback_prediction, result_label, size_label
    body = {"chest": 92}
    one = lambda chest, style="oversize", **k: evaluate(body, {"M": {"chest": chest}}, "ao", style=style, **k)[0]
    m = one(104)                                                               # dư 12, oversize cần 14
    assert size_verdict(m) == "thieu" and size_label(m) == ("thieu", "Chưa đủ rộng")
    assert result_label(m) == ("Mặc được, chưa đủ rộng so với kiểu này", "success")
    assert m["form"]["level"] == "thieu" and "còn thiếu 2 cm" in m["form"]["reasons"][0]
    assert feedback_prediction(m, "ao", "vua") == ("vua", "vua")               # mặc vừa là đúng dự đoán
    assert result_label(one(97))[1] != "error"                                 # vừa như áo regular
    assert size_verdict(one(96)) == "chat" and size_verdict(one(93)) == "chat"  # dưới mức regular mới là chật
    assert size_verdict(one(96, "regular")) == "chat"
    assert one(104, chart_type="body")["detail"]["chest"]["status"] == "rong"
    scores = [one(92 + d)["score"] for d in range(20, -4, -1)]
    steps = [b - a for a, b in zip(scores, scores[1:])]
    assert scores == sorted(scores) and steps == sorted(steps)                 # càng nhỏ phạt càng nặng, không nhảy bậc
    res = evaluate(body, {"M": {"chest": 104}, "L": {"chest": 108}}, "ao", style="oversize")
    assert res[0]["size"] == "L"                                               # có size đúng dáng thì vẫn chọn size đó


def test_not_loose_enough_pants():
    from core.fit import result_label
    body = {"waist": 81, "hip": 94, "thigh": 52, "inseam": 68}
    r = evaluate(body, {"31": {"waist": 82, "hip": 100, "thigh": 58, "inseam": 68}}, "quan", style="wide")[0]
    assert r["detail"]["thigh"]["status"] == "thieu" and result_label(r)[1] == "success"
    tight = evaluate(body, {"31": {"waist": 78, "hip": 100, "thigh": 58, "inseam": 68}}, "quan", style="wide")[0]
    assert size_verdict(tight) == "chat"                                       # cạp vẫn phải đúng
