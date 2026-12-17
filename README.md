<p align="center"><img src="assets/logo.png" alt="BodyFit" height="44"></p>

<p align="center">App cá nhân lưu số đo cơ thể và kiểm tra quần, áo, giày dép có vừa không.<br>
Python · Streamlit · SQLite · Gemini (tuỳ chọn)</p>

## Tính năng
- **Bảng điều khiển:** số đo mới nhất, cân nặng, BMI theo chuẩn châu Á, tỉ lệ eo/mông, biểu đồ cân nặng.
- **Số đo cơ thể:** 13 vùng đo, mỗi ô có hướng dẫn cách đo; lịch sử và biểu đồ theo thời gian.
- **Kiểm tra đồ:** 8 loại áo (thun, polo, sơ mi, ba lỗ, len/nỉ, hoodie, áo khoác, blazer), 5 loại quần (jean, kaki/chino, âu, jogger, short), giày, dép.
  - **Kiểu dáng:** áo muscle / slim / regular / relaxed / oversize / boxy; quần skinny / slim / tapered /
    straight / regular / bootcut / flare / wide (ống suông) / baggy / jogger. Kiểu dáng đổi khoảng độ dư được coi là vừa.
  - Nhập tay hoặc **scan ảnh bảng size bằng AI**, sửa lại được trước khi so sánh.
  - Tự đổi inch → cm, nhân 2 với số đo nửa vòng, trừ 1 cm với chiều dài lót giày.
  - Hiểu cả bảng *số đo sản phẩm* lẫn bảng *số đo cơ thể phù hợp*.
  - Hỗ trợ **bảng size theo chiều cao & cân nặng** (kiểu Shopee), dùng riêng hoặc kèm bảng số đo.
  - Tuỳ chọn vải co giãn và kiểu mặc ôm / vừa / rộng.
  - Gợi ý size nên chọn, kèm thanh độ vừa cho từng vùng.
  - **Cảnh báo lệch size** khi vai, ngực, eo, chiều cao, cân nặng hợp các size khác nhau, kèm lời khuyên.
- **Tỉ lệ cơ thể (thông số nam):**
  - Ước lượng vùng chưa đo từ chiều cao, cân nặng và các vùng đã đo (tính nửa trọng số, có đánh dấu).
  - Nhận diện dáng người theo độ chênh ngực − eo: thể thao → slim fit, cân đối → regular,
    đầy bụng → regular/relaxed. Dáng người làm tăng trọng số vùng quan trọng khi chấm size.
- **Tủ đồ:** lưu món đã kiểm tra, ghi phản hồi chật / vừa / rộng → app tự hiệu chỉnh theo hãng.
- **Thử đồ 3D:** ma-nơ-canh dựng theo đúng số đo (chu vi từng mặt cắt = số đo của bạn), xoay 360°.
  - Mặc kiểu mẫu hoặc món trong tủ đồ, chuyển size nhanh, chọn màu.
  - Tô màu theo độ vừa (xanh vừa · đỏ chật · vàng rộng), xem xuyên, so sánh 2 kiểu dáng cạnh nhau.
  - Chỉ là hình minh hoạ độ rộng / hẹp, không mô phỏng chất liệu hay nếp vải.
- **Dữ liệu & cài đặt:** sao lưu / khôi phục file `.db`.
- **Màu sắc & phối đồ:**
  - Gắn màu chính / màu phụ cho từng món: bảng 25 màu thời trang nam, chọn mã màu tự do, hoặc lấy màu từ ảnh sản phẩm.
  - Trang **Phối đồ**: chọn áo trong → áo khoác → quần → giày/dép (từ tủ đồ hoặc màu bất kỳ), xem hình phẳng
    tô đúng màu và **điểm hài hoà /10** kèm nhận xét (số màu nổi, chọi màu, tương phản áo–quần, giày, tỉ lệ 60-30-10).
  - **Gợi ý màu** cho các lớp còn lại khi chọn một món, lọc đồ trong tủ phối được, **phối ngẫu nhiên** từ tủ đồ.
  - **Lưu bộ phối** theo tên và dịp mặc, mở lại để chỉnh, xem độ vừa từng món.
  - **Tông da** (tuỳ chọn, bạn tự trả lời 3 câu hỏi hoặc tự chọn) để có thêm gợi ý màu áo.

Dữ liệu nằm trong `data/body.db` trên máy bạn và **không** được đưa lên Git (`.gitignore`).

## Chạy trên Windows
1. Cài Python 3.10+ (tick **Add Python to PATH**).
2. Bấm đúp `run.bat`. Lần đầu tự tạo `.venv` và cài thư viện.
3. Mở `http://localhost:8501`.

Dùng trên điện thoại cùng Wi‑Fi: mở địa chỉ *Network URL* in trong cửa sổ dòng lệnh.
Nếu không vào được, cho phép Python qua Windows Firewall.

Chạy thủ công:
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Bật scan bảng size
1. Lấy khoá Gemini miễn phí tại https://aistudio.google.com/apikey
2. Copy `.streamlit/secrets.toml.example` thành `.streamlit/secrets.toml`, điền khoá.
3. Chạy lại app.

`secrets.toml` đã nằm trong `.gitignore`, khoá sẽ không bị đưa lên GitHub.

## Tuỳ chỉnh
Mọi con số nằm trong `core/config.py`: vùng đo, loại đồ, độ dư (ease) min/max và trọng số,
mức ôm/rộng, mức co giãn. Thêm loại đồ mới chỉ cần thêm vào `CATEGORIES`.
Giao diện (màu, font, thẻ) nằm trong `core/style.py`.

## Cấu trúc
```
app.py              điều hướng, logo, sidebar
views/              5 trang giao diện
core/config.py      cấu hình vùng đo, độ dư
core/fit.py         logic chấm độ vừa (hàm thuần)
core/db.py          SQLite
core/state.py       cache + kết nối cho Streamlit
core/scan.py        đọc ảnh bảng size bằng Gemini
core/mannequin.py   dựng ma-nơ-canh và quần áo 3D (Plotly)
core/colors.py      bảng màu, chấm điểm phối màu, gợi ý, hình phẳng (SVG)
core/color_ui.py    ô chọn màu dùng chung
core/style.py       theme CSS và khối HTML
core/ui.py          khối hiển thị kết quả
assets/             logo
tests/test_fit.py   chạy: .venv\Scripts\pytest
```
