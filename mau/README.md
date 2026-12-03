# Thư mục đồ mẫu để skill học phong cách mới

Thả đồ mẫu vào đây rồi nói với Claude: **"học từ mẫu"** (skill `edit-video-ban-hang`, nhánh `hoc-tu-mau`).

| Đặt ở đâu | Là gì |
|---|---|
| `mau/video/` | video mẫu bạn thích (mp4/mov) — Claude bóc hook, nhịp cắt, hiệu ứng, chữ, nhạc |
| `mau/links.txt` | mỗi dòng một link video mẫu (TikTok/Reels/Shorts) — Claude tải bằng yt-dlp để học |
| `mau/kich-ban/` | kịch bản chốt đơn mẫu (txt/md/docx), mỗi file một kịch bản; đặt tên gợi ý phong cách nếu có |

Kết quả học được ghi vào thư viện:
- `edit-library/approaches/` (cách dựng mới), `styles/` (phong cách mới),
- `playbook/thu-vien.json` (hook, khung kịch bản, CTA, mẹo giữ chân),
- `playbook/kich-ban/phong-cach/` (giọng văn kịch bản), `playbook/kich-ban/mau-hay/` (kịch bản mẫu hay),
- `hf/templates/` (thẻ hiệu ứng mới).
Phân tích từng mẫu nằm ở `mau/phan-tich/`.
