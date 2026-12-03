# Nhánh học từ mẫu (video mẫu, kịch bản mẫu, link video)

Người dùng thả đồ mẫu vào `mau/` (xem `mau/README.md`). Nhánh này biến mẫu thành **nguyên liệu mới trong thư viện**,
để bộ bốc đề bài (`tools/variety.py`) tự dùng cho các video sau. Không chép nguyên văn lời/ hình của mẫu.

## A. Link video (TikTok/Reels/YouTube Shorts) trong `mau/links.txt`

Chỉ tải video người dùng đưa link (để học nội bộ, không đăng lại):
`PY -m yt_dlp -o "mau/video/%(id)s.%(ext)s" -f "mp4/best" -a mau/links.txt`
Lỗi đăng nhập/captcha, hoặc công cụ báo phải "giải thử thách JS/chống bot" (TikTok hiện như vậy) → **dừng, không
vượt**; ghi vào báo cáo và đề nghị người dùng tự lưu video mẫu (nút Lưu/Tải trong app) vào `mau/video/`.
Lời của video TikTok vẫn đọc được khi xem trong trình duyệt tích hợp (phụ đề tự động trong dữ liệu trang), nhưng
khung hình thì không đo được ở đó → nhịp cảnh chỉ đo chính xác khi có file trong `mau/video/`.

## B. Phân tích mỗi video mẫu trong `mau/video/`

1. Lời: `PY tools/transcribe.py "<video>" "mau/phan-tich/<tên>"`.
2. Nhịp cắt: `ffmpeg -i "<video>" -vf "select='gt(scene,0.3)',showinfo" -f null - 2>&1 | findstr pts_time`
   → danh sách điểm cắt → số cảnh, độ dài cảnh trung bình, cắt dồn ở đâu.
3. Hình: lưới 2 khung/giây như `make.py new` (hoặc dùng skill `reverse-any-video` để bóc chi tiết hơn),
   **xem** ảnh: kiểu hook hình, chữ trên hình (vị trí, cỡ, màu, động), chuyển cảnh, nhãn giá, CTA.
4. Ghi `mau/phan-tich/<tên>/phan-tich.md`: hook (3s đầu nói gì, hình gì), khung câu, mẹo giữ chân, nhịp, hiệu ứng,
   âm thanh (nhạc, SFX), điểm hay có thể học, điểm không dùng được (vi phạm luật/từ cấm).

## C. Biến phân tích thành nguyên liệu

- Cách dựng mới học từ kênh/video mẫu → `edit-library/kenh-mau/approaches/<số tiếp theo, từ 109>-<slug>.md`
  (đuôi `-thoai` nếu chỉ hợp video có thoại, `-khong-loi` nếu chỉ hợp video không thoại) + một dòng trong bảng
  `edit-library/kenh-mau/README.md`. Đo được nhịp cảnh thật → **sửa bảng "Nhịp cảnh chung"** trong README đó.
- Phân tích theo kênh → `mau/kenh/<kênh>/phan-tich.md` (hook, thân, kết, nhịp lời, nhịp cảnh, chữ thương hiệu).
- Phong cách mới (nhịp/nhạc/màu khác hẳn) → `styles/<tên>.json` (chép file gần nhất rồi sửa), `caption.mode` giữ `off`.
- Hook / khung kịch bản / CTA / mẹo giữ chân mới → thêm phần tử vào `playbook/thu-vien.json`
  (có `needs` nếu cần dữ kiện như giá, sao…).
- Hiệu ứng chữ/đồ hoạ mới → thẻ `hf/templates/<tên>/` (đọc skill `hyperframes`) + lựa chọn trong `the_hyperframes`.

## D. Kịch bản mẫu trong `mau/kich-ban/` (txt, md, docx)

1. Gom các kịch bản cùng giọng văn thành một **phong cách kịch bản**: ghi
   `playbook/kich-ban/phong-cach/<slug>.md` — dòng đầu `# <Tên phong cách>`, rồi: xưng hô, độ dài câu, từ hay dùng,
   cách mở, cách chuyển ý, cách chốt, nhịp cảm xúc, 3–5 câu ví dụ đã viết lại (không chép nguyên văn).
2. Kịch bản xuất sắc → chép vào `playbook/kich-ban/mau-hay/<slug>.md` kèm ghi chú vì sao hay.
3. Hook/CTA mới rút ra → `playbook/thu-vien.json`.

## E. Báo cáo

Đã thêm gì (file nào, mấy hook/khung/cách dựng/phong cách mới), mẫu nào bỏ qua và lý do.
Chạy `PY tools/variety.py plan` thử trên một dự án để chắc nguyên liệu mới được bốc.
