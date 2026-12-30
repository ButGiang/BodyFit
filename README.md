<p align="center"><img src="assets/logo.png" alt="BodyFit" height="44"></p>

<p align="center">App cá nhân lưu số đo cơ thể và kiểm tra quần, áo, giày dép có vừa không.<br>
Python · Streamlit · SQLite · Gemini (tuỳ chọn)</p>

## Tính năng
- **Bảng điều khiển:** số đo mới nhất, cân nặng, BMI theo chuẩn châu Á, tỉ lệ eo/mông, biểu đồ cân nặng.
- **Số đo cơ thể:** 16 vùng đo, mỗi ô có hướng dẫn cách đo; lịch sử và biểu đồ theo thời gian.
  Bắt lỗi gõ nhầm (số ngoài khoảng hợp lý), chỉ ghi các số thay đổi vào lần đo mới.
- **Kiểm tra đồ:** 8 loại áo (thun, polo, sơ mi, ba lỗ, len/nỉ, hoodie, áo khoác, blazer), 5 loại quần (jean, kaki/chino, âu, jogger, short), giày, dép.
  - **Kiểu dáng:** áo muscle / slim / regular / relaxed / oversize / boxy; quần skinny / slim / tapered /
    straight / regular / bootcut / flare / wide (ống suông) / baggy / jogger. Kiểu dáng đổi khoảng độ dư được coi là vừa.
    Kiểu rộng mà món đồ chỉ rộng vừa phải thì báo "Chưa đủ rộng", không coi là chật.
  - Nhập tay hoặc **scan ảnh bảng size bằng AI**, sửa lại được trước khi so sánh.
  - Tự đổi inch → cm, nhân 2 với số đo nửa vòng, trừ 1 cm với chiều dài lót giày.
  - Hiểu cả bảng *số đo sản phẩm* lẫn bảng *số đo cơ thể phù hợp*.
  - Hỗ trợ **bảng size theo chiều cao & cân nặng** (kiểu Shopee). Số đo được ưu tiên: chỉ dùng chiều cao,
    cân nặng khi thiếu số đo thật ở ngực (áo), eo (quần).
  - Tuỳ chọn vải co giãn và kiểu mặc ôm / vừa / rộng.
  - Gợi ý size nên chọn, kèm thanh độ vừa cho từng vùng.
  - **Form dáng** quần, áo (đẹp / hơi thùng / luộm thuộm), chấm riêng với độ vừa: độ dư số đo vòng tính theo %
    cơ thể và theo kiểu dáng, cộng độ trễ vai, độ dài ống / thân áo và chiều cao (kiểu rất rộng).
    Dùng để chọn giữa các size đều mặc được.
- **Tỉ lệ cơ thể (thông số nam):**
  - Ước lượng vùng chưa đo từ chiều cao, cân nặng và các vùng đã đo (tính nửa trọng số, có đánh dấu).
  - Nhận diện dáng người theo độ chênh ngực − eo: thể thao → slim fit, cân đối → regular,
    đầy bụng → regular/relaxed. Dáng người làm tăng trọng số vùng quan trọng khi chấm size.
- **Ảnh sản phẩm:** dán link ảnh (không tốn dung lượng) hoặc tải ảnh lên, ảnh được nén còn ~20–60 KB
  (WebP, tối đa 480 px) và lưu trong CSDL. Hiện ở thẻ Tủ đồ, trang chi tiết, trình phối đồ; dùng được để lấy màu.
- **Mẫu chuẩn:** đánh dấu món bạn đang mặc vừa (ở Tủ đồ hoặc khi lưu ở Kiểm tra đồ). Các món cùng loại và
  cùng kiểu dáng sẽ được so với món đó (±2 cm số đo vòng, ±1,5 cm số đo dài) thay cho khoảng chung;
  app nhắc đo lại nếu mẫu lệch quá xa mức chung. Đồ đã lên gấu, bóp eo… thì nhập số đo sau khi sửa,
  app so với số đó; bảng size gốc vẫn giữ nguyên. Mẫu được ghi kèm số đo cơ thể lúc đó, nên khi bạn tăng / giảm cân
  size gợi ý đổi theo; món mẫu vẫn vừa thì bấm **Vẫn mặc vừa** để cập nhật mốc.
- **Tủ đồ:** lưu món đã kiểm tra, ghi phản hồi chật / vừa / rộng. App lưu kèm dự đoán của nó và chỉ hiệu chỉnh
  theo hãng khi thực tế khác dự đoán (chỉ cộng vào số đo vòng; giày dép thu nhỏ còn 1/4, chỉ chiều dài chân).
  Lệch ít hoặc đồ đã bóp / nới thì không tính. Phản hồi ghi nhầm có thể xoá.
- **Dữ liệu & cài đặt:** sao lưu / khôi phục file `.json` (nhận cả file `.db` cũ để chuyển dữ liệu lên máy chủ).
- **Màu sắc & phối đồ:**
  - Gắn màu chính / màu phụ cho từng món: bảng 25 màu thời trang nam, chọn mã màu tự do, hoặc lấy màu từ ảnh sản phẩm.
  - Trang **Phối đồ**: chọn áo trong → áo khoác → quần → giày/dép (từ tủ đồ hoặc màu bất kỳ), xem hình phẳng
    tô đúng màu và **điểm hài hoà /10** kèm nhận xét (số màu nổi, chọi màu, tương phản áo–quần, giày, tỉ lệ 60-30-10).
  - **Gợi ý màu** cho các lớp còn lại khi chọn một món, lọc đồ trong tủ phối được, **phối ngẫu nhiên** từ tủ đồ.
  - **Lưu bộ phối** theo tên và dịp mặc, mở lại để chỉnh, xem độ vừa từng món.
  - **Tông da** (tuỳ chọn, bạn tự trả lời 3 câu hỏi hoặc tự chọn) để có thêm gợi ý màu áo.

Dữ liệu: chạy trên máy dùng SQLite `data/body.db` (không đưa lên Git); khi có `DATABASE_URL` dùng PostgreSQL.
Có đăng nhập bằng tên + mật khẩu (băm PBKDF2), bắt buộc khi dùng cơ sở dữ liệu online.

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

## Đưa lên mạng (Render + Neon, miễn phí)
1. **Neon:** tạo database `bodyfit` (nên chọn vùng Singapore), copy *connection string* dạng
   `postgresql://...?sslmode=require`.
2. **Mật khẩu:** trên máy chạy `.venv\Scripts\python scripts\hash_password.py`, copy chuỗi `pbkdf2_sha256$...`.
3. **GitHub:** push repo (có thể để riêng tư). `data/`, `*.db`, `secrets.toml` đã bị chặn trong `.gitignore`.
4. **Render:** New + → **Blueprint** → chọn repo (dùng `render.yaml`), rồi nhập biến môi trường:
   `DATABASE_URL`, `APP_USER`, `APP_PASSWORD_HASH`, `GEMINI_KEY` (tuỳ chọn).
5. Chuyển dữ liệu hiện có lên: trên máy, mở app → **Dữ liệu & cài đặt → Tải file sao lưu** (file `.json`).
   Sau đó mở link `https://bodyfit-xxxx.onrender.com`, đăng nhập, vào **Dữ liệu & cài đặt → Khôi phục**
   và tải file `.json` đó lên. Không nên chép riêng `data\body.db` khi app đang chạy: dữ liệu mới có thể
   còn nằm trong `body.db-wal`.

Lưu ý gói miễn phí: Render ngủ sau ~15 phút không dùng (lần mở sau chờ khoảng 1 phút);
Neon cũng tạm dừng khi rảnh, app tự kết nối lại. Tải lại trang (F5) sẽ phải đăng nhập lại.

Thử Postgres trên máy trước khi deploy: thêm `DATABASE_URL`, `APP_USER`, `APP_PASSWORD_HASH`
vào `.streamlit/secrets.toml` rồi chạy `run.bat`.

## Bật scan bảng size
1. Lấy khoá Gemini miễn phí tại https://aistudio.google.com/apikey
2. Copy `.streamlit/secrets.toml.example` thành `.streamlit/secrets.toml`, điền khoá.
3. Chạy lại app.

`secrets.toml` đã nằm trong `.gitignore`, khoá sẽ không bị đưa lên GitHub.

## Tuỳ chỉnh
Mọi con số nằm trong `core/config.py`: vùng đo, loại đồ, độ dư (ease) min/max và trọng số,
mức ôm/rộng, mức co giãn, ngưỡng form dáng (`FORM`, `FORM_TOP`). Thêm loại đồ mới chỉ cần thêm vào `CATEGORIES`.
Giao diện (màu, font, thẻ) nằm trong `core/style.py`.

## Cấu trúc
```
app.py              điều hướng, logo, sidebar
views/              5 trang giao diện
core/config.py      cấu hình vùng đo, độ dư
core/fit.py         logic chấm độ vừa (hàm thuần)
core/form.py        chấm form dáng quần, áo (hàm thuần)
core/db.py          lưu trữ SQLite / PostgreSQL
core/auth.py        băm & kiểm tra mật khẩu
core/state.py       cache + kết nối cho Streamlit
core/scan.py        đọc ảnh bảng size bằng Gemini
core/colors.py      bảng màu, chấm điểm phối màu, gợi ý, hình phẳng (SVG)
core/images.py      nén ảnh sản phẩm, thẻ <img> an toàn
core/color_ui.py    ô chọn màu dùng chung
core/style.py       theme CSS và khối HTML
core/ui.py          khối hiển thị kết quả
assets/             logo
scripts/hash_password.py  tạo APP_PASSWORD_HASH
render.yaml         cấu hình deploy Render
tests/test_fit.py   chạy: .venv\Scripts\pytest
```
