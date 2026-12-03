# Hướng dẫn dùng skill edit video bán hàng

## Làm video

1. Lấy thông tin sản phẩm (1 lần mỗi sản phẩm): dán link sản phẩm cho Claude → skill `lay-thong-tin-san-pham`
   tạo `SanPham/<NN_ten>/` (thông tin + ảnh). **Thêm `logo.png` của hãng vào thư mục đó** để video có logo.
2. Bỏ video thô vào một thư mục. Ghép video ↔ sản phẩm tự động nếu:
   - video nằm trong thư mục sản phẩm (`SanPham/<NN_ten>/video-tho/...`), hoặc
   - thư mục chứa video đặt gần trùng tên sản phẩm (vd `Denizo_Quan_Kaki/`).
   Không trùng thì Claude tự so hình với ảnh sản phẩm.
3. Gõ lệnh cho Claude, ví dụ:
   `/edit-video-ban-hang D:\Video\dau-vao xuất ra D:\Video\dau-ra`
4. Claude tự làm hết: chỉnh màu/da → nghe lời (nếu có thoại) → bốc đề bài khác nhau cho từng video → viết kịch bản
   → dựng → kiểm tra → xuất `.mp4` + `.txt` (caption, hashtag). Chạy lại lệnh là làm tiếp phần dở.

## Dạy thêm phong cách

Thả video mẫu vào `mau/video/`, link vào `mau/links.txt`, kịch bản mẫu vào `mau/kich-ban/`, rồi nói
**"học từ mẫu"**. Claude thêm cách dựng / hook / khung kịch bản / giọng văn mới vào thư viện; các video sau tự dùng.

## Chỉnh nhanh

- Chữ to/nhỏ, nhạc to/nhỏ, nhịp nhanh/chậm: sửa `styles/<tên>.json`.
- Thêm/bớt từ cấm: `playbook/tu-cam.json`.
- Thêm hook, câu CTA, khung kịch bản: `playbook/thu-vien.json`.
- Nhạc riêng có bản quyền: bỏ `.wav` vào `assets/music/`, ghi tên file vào `music.file` của style.
- Xem nguyên liệu nào đang dùng nhiều: `.venv\Scripts\python.exe tools\variety.py stats`.

## Lưu ý máy hiện tại

i5-7200U + Intel HD 620 + 8 GB RAM: chuẩn bị ~2 phút/video, thẻ 3D ~1,5 phút, giọng clone chậm
(xem số đo thực tế trong báo cáo chạy thử). Model giọng OmniVoice là giấy phép CC-BY-NC (phi thương mại).
