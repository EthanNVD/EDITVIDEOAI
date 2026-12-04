# Hướng dẫn dùng skill edit video bán hàng

## Làm video

1. Lấy thông tin sản phẩm (1 lần mỗi sản phẩm): dán link sản phẩm cho Claude → skill `lay-thong-tin-san-pham`
   tạo `SanPham/<NN_ten>/` (thông tin + ảnh). **Thêm `logo.png` của hãng vào thư mục đó** để video có logo.
2. Bỏ video thô vào một thư mục. Ghép video ↔ sản phẩm tự động nếu:
   - video nằm trong thư mục sản phẩm (`SanPham/<NN_ten>/video-tho/...`), hoặc
   - thư mục chứa video đặt gần trùng tên sản phẩm (vd `Denizo_Quan_Kaki/`).
   Không trùng thì Claude tự so hình với ảnh sản phẩm.
3. Gõ lệnh cho Claude, ví dụ: `/lam-video D:\Video\dau-vao`
4. Claude tự làm hết: lấy thông tin sản phẩm → ghép video ↔ sản phẩm bằng hình → bốc đề bài khác nhau cho từng
   video → viết kịch bản (máy soát) → máy lồng giọng Minh Quân + dựng → Claude xem ảnh kiểm tra → xuất `.mp4` + `.txt`
   (caption, hashtag) ở `dau-ra/<thư mục>/<sản phẩm>/`. Chạy lại lệnh là làm tiếp phần dở.

## Dạy thêm phong cách

Thả video mẫu vào `mau/video/`, link vào `mau/links.txt`, kịch bản mẫu vào `mau/kich-ban/`, rồi nói
**"học từ mẫu"**. Claude thêm cách dựng / hook / khung kịch bản / giọng văn mới vào thư viện; các video sau tự dùng.

## Chỉnh nhanh

- Chữ to/nhỏ, nhạc to/nhỏ, nhịp nhanh/chậm: sửa `styles/<tên>.json`.
- Thêm/bớt từ cấm: `playbook/tu-cam.json`.
- Thêm hook, câu CTA, khung kịch bản: `playbook/thu-vien.json`.
- Nhạc riêng có bản quyền: bỏ `.wav` vào `assets/music/`, ghi tên file vào `music.file` của style.
- Xem nguyên liệu nào đang dùng nhiều: `.venv\Scripts\python.exe tools\variety.py stats`.

## Lưu ý

Máy shop (i5-10400F, RX 580 4 GB, 16 GB RAM): giọng ~2 phút/video, dựng ~25 s/video, 30 video ≈ 60 phút.
Model giọng OmniVoice là giấy phép CC-BY-NC (phi thương mại).
