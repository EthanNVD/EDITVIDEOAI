---
name: edit-video-ban-hang
description: Tự động edit video thô (30–60s, có thoại hoặc không thoại) thành video bán hàng ngắn dọc 9:16 dưới 50s cho TikTok Shop / Facebook Reels — tự lên ý tưởng kịch bản + ý tưởng edit khác nhau cho từng video, lồng giọng, chỉnh sáng/màu/làm mịn da, logo, thẻ ưu đãi, CTA giỏ hàng, xuất mp4 + caption/hashtag. Dùng khi người dùng đưa thư mục/video thô và nói "edit", "làm video", "dựng video", "chạy hết", "/edit-video-ban-hang", hoặc gửi video/kịch bản mẫu để học phong cách mới.
---

# Edit video bán hàng tự động (skill tổng)

Chạy mọi lệnh từ thư mục gốc dự án bằng `.venv\Scripts\python.exe` (gọi tắt `PY` bên dưới).
Tự động 100%: **không hỏi lại người dùng** trừ khi thiếu thứ không thể tự suy ra (xem "Khi nào được hỏi").

## Luật bất di bất dịch

1. **Không bịa.** Mọi chi tiết (chất liệu, giá, ưu đãi, số đã bán, sao, màu, size) phải có trong
   `thong_tin_san_pham.md` của sản phẩm, trong ảnh sản phẩm, hoặc thấy/nghe rõ trong video. Mục nào nằm ở
   "Chưa lấy được" thì coi như KHÔNG có. Không có giá → không nói giá.
2. **Đầu ra < 50 giây** (render tự chặn ở 49,5s). Mục tiêu độ dài lấy từ đề bài (`plan.json`).
3. **Không chạy phụ đề lời đọc.** Chữ trên hình chỉ gồm: logo hãng (cả video), tiêu đề hook 1–2 dòng,
   thỉnh thoảng nhãn từ khoá / số liệu thật (≤ 1 nhãn / 6 s), dải chữ chạy thương hiệu, và mũi tên CTA cuối.
   **Chữ KHÔNG có hộp nền**: chữ trắng viền tối + bóng mềm, phông Be Vietnam Pro / Playfair Display (`assets/fonts`).
   Chữ động lấy từ video-shotcraft (blur-slide, lead-word-zoom, marker gạch chân, outline-word-fill, score-slam):
   xem bảng trong `edit-library/kenh-mau/README.md` mục "Chữ động".
3a. **Chế độ mặc định: LỒNG VOICE** (`playbook/thu-vien.json → che_do: "long-voice"`). Kể cả video thô có người
   nói, tắt tiếng gốc, viết kịch bản mới từ `thong_tin_san_pham.md` + điều thấy trong video, đọc bằng giọng clone.
   Chọn cảnh **không lộ miệng người đang nói** (cận sản phẩm, toàn thân cắt đầu, hoặc `zoom` 1.3–1.4 + `focus`
   y 0.85–0.95 để cắt mặt). Chỉ giữ lời gốc (`nhanh/video-co-thoai.md`) khi người dùng yêu cầu rõ.
3b. **Nhịp dựng theo kênh mẫu** (`edit-library/kenh-mau/`): cảnh 2–3,5 s, zoom chậm, chuyển cảnh chủ yếu `cut`,
   thỉnh thoảng `dissolve`/`leak`/`whip`; cú rung khung (slam) ≤ 2 lần/video. KHÔNG paparazzi/giá đập/rgb-shift
   kiểu affiliate. Thư viện 54 cách cũ chỉ là dự phòng.
4. **CTA**: giọng đọc nói "bấm giỏ hàng góc trái…"; trên hình **chỉ hiện mũi tên** chỉ góc trái dưới (không chữ).
   **Không nhắc tên nền tảng** (TikTok, Shopee, Facebook…) để một video đăng được mọi nơi.
5. **Từ cấm**: `playbook/tu-cam.json` (rẻ nhất, số 1, cam kết, tên nền tảng, body shaming, kéo khách ra ngoài…).
   Render tự chạy `tools/policy_check.py` và dừng nếu còn từ CẤM. Từ CẢNH BÁO chỉ dùng khi có bằng chứng trong thông tin.
6. **Mỗi video một khác**: luôn bốc đề bài bằng `make.py plan` và làm theo đề bài, không tự chọn theo thói quen.
7. Giọng mặc định: `{"engine":"clonevoice","voice":"Quốc Bảo","speed":<theo đề bài>,"steps":16}`.

## Bước 0 — Thông tin sản phẩm (khi thư mục video thô có file link)

Thư mục video thô có file `.txt/.csv/.md` chứa link sản phẩm (vd `linksanpham.txt`):
1. `PY tools/make.py lay-sp "<thư mục video thô>"` → chạy script của skill `lay-thong-tin-san-pham`, tạo
   `SanPham/NN_<tên>/` (meta.json + anh_san_pham.jpg). Link đã có thư mục → `da_co`, không làm lại.
2. Với mỗi thư mục mới: làm **Bước 2 của skill `lay-thong-tin-san-pham`** (xem ảnh, viết
   `thong_tin_san_pham.md`, chỉ ghi điều thấy/biết chắc). Lỗi captcha/link video → theo mục "Khi script không lấy
   được" của skill đó.
3. Logo: nếu ảnh sản phẩm có logo hãng rõ trên nền trơn, cắt ra `logo.png` (nền trắng bo góc) đặt vào thư mục
   sản phẩm; không có thì bỏ qua (video không có logo).
4. Ghép video ↔ sản phẩm: nghe `transcript` / xem ảnh lưới từng video, ghi `<thư mục video thô>/ghep-san-pham.json`
   `{"<tên file video>": "<tên thư mục SanPham>"}`. `make.py new/scan/render-all` tự đọc file này.

## Quy trình cho MỘT video

1. `PY tools/make.py new "<video>" [--product "SanPham/<thư mục>"] [--out "<thư mục ra>"]`
   → tạo `work/<sản phẩm>/<clip>/` gồm `master.mp4` (đã chuẩn hoá 1080×1920, cân sáng, cân trắng, làm mịn da
   + sáng mặt), `sheet*.jpg` (2 khung/giây có ghi giây), `transcript.txt/json`, `grade.json`, `clip.json`.
   Không ghép được sản phẩm → xem ảnh sheet so với ảnh trong `SanPham/*/anh_san_pham.*` để tự ghép, rồi chạy lại với `--product`.
2. **Xem** `sheet*.jpg` (Read) và đọc `transcript.txt` (+ `PY tools/moc_chu.py work/<...>/transcript.json` để có
   mốc từng chữ khi cắt lời), `clip.json` (`info` = thông tin sản phẩm, `has_speech`, `logo`).
   Ghi nhận: giây nào cận chi tiết, toàn thân, người mặc, tay chỉ, cảnh mờ/rung cần bỏ.
3. `PY tools/make.py plan "work/<...>"` → đề bài ngẫu nhiên có nhớ lịch sử (cách dựng, phong cách, hook, khung
   kịch bản, mẹo giữ chân, bộ chuyển cảnh, thẻ HyperFrames, CTA, tốc độ giọng, độ dài, giọng văn mẫu).
   Đề bài không hợp clip (vd cần cảnh cận mà clip không có) → chạy `plan` lại, tối đa 3 lần.
4. **Nhánh kịch bản** → đọc `nhanh/kich-ban.md` (mặc định lồng voice; chỉ đọc `nhanh/video-co-thoai.md` khi
   người dùng yêu cầu giữ lời gốc). Mỗi câu `speak` + `shots` có `src` (đọc giây trên sheet).
5. **Nhánh edit** → đọc `nhanh/edit.md`, chọn cảnh/hiệu ứng/thẻ theo đề bài.
6. Ghi `work/<...>/script.json` theo `playbook/script-format.md`.
7. `PY tools/make.py render "work/<...>"` → `<out>/<clip>.mp4` + `<clip>.txt` (caption + hashtag).
   Lỗi từ cấm / quá 49,5s / thiếu cảnh → tự sửa script.json rồi render lại (tối đa 3 vòng).
8. `PY tools/make.py check "work/<...>"` → **xem** `check.jpg`: logo đúng chỗ, chữ không tràn, không lộ miệng
   người nói trong video lồng voice, mũi tên CTA hiện cuối, màu da tự nhiên. Có lỗi → sửa, render lại.
   Thử nhanh kiểu chữ mới (không cần giọng): `PY tools/thu_chu.py <style> <video> --start <giây>` → `_test/thu_chu/sheet.jpg`.

## Nhiều video (≥ 3, ví dụ 100 video)

Đọc `nhanh/hang-loat.md`: chuẩn bị tất cả → bốc đề bài cho từng video → viết kịch bản từng video (giao cho
subagent mỗi video một cái để giữ ngữ cảnh gọn) → render tuần tự (máy yếu, không render song song).
Chạy lại lệnh là làm tiếp chỗ dở (`make.py scan` biết video nào xong).

## Các nhánh (đọc khi cần, không đọc hết một lúc)

| Nhánh | Khi nào đọc |
|---|---|
| `nhanh/kich-ban.md` | Viết lời đọc: hook 3s, giữ chân, CTA, đọc số, độ dài |
| `nhanh/video-co-thoai.md` | `has_speech: true` — giữ thoại gốc, cắt gọn, đưa câu hay lên đầu |
| `nhanh/edit.md` | Chọn cảnh, hiệu ứng, chuyển cảnh, nhãn, thẻ HyperFrames, logo |
| `nhanh/hang-loat.md` | Từ 3 video trở lên |
| `nhanh/hoc-tu-mau.md` | Người dùng thêm video mẫu / kịch bản mẫu / link video để học phong cách mới |

## Thư viện nguyên liệu (dữ liệu, thêm vào là skill giỏi lên, không cần sửa code)

| Thư mục / file | Chứa gì |
|---|---|
| `playbook/thu-vien.json` | kiểu hook, khung kịch bản, CTA, mẹo giữ chân, bộ chuyển cảnh, thẻ HF, tốc độ giọng, độ dài |
| `edit-library/kenh-mau/` | **cách dựng học từ kênh mẫu (ưu tiên)**: nhịp cảnh, chữ thương hiệu/sản phẩm, 101–108 |
| `mau/kenh/<kênh>/phan-tich.md` | phân tích kênh mẫu: hook, thân, kết, nhịp lời, cách đặt chữ |
| `edit-library/approaches/*.md` + `edit-library/README.md` | 54 cách dựng cũ kiểu affiliate (dự phòng) |
| `recipes/*.md` | thông số từng thủ pháp (crash, jump-cut, paparazzi, freeze, marker, price, chuyển cảnh) |
| `styles/*.json` | phong cách: nhịp, nhạc, sắc màu, cỡ chữ |
| `playbook/kich-ban/phong-cach/*.md` | giọng văn kịch bản học từ kịch bản mẫu của shop |
| `playbook/kich-ban/mau-hay/*.md` | kịch bản đã chạy tốt, dùng làm ví dụ (không chép nguyên văn) |
| `hf/templates/*/index.html` | thẻ hiệu ứng HyperFrames (Three.js / GSAP), render trong suốt chồng lên video |
| `assets/music`, `assets/sfx` | nhạc nền, hiệu ứng âm thanh (thêm file .wav có quyền dùng) |
| `mau/video`, `mau/kich-ban`, `mau/links.txt` | đồ mẫu người dùng thả vào để nhánh học-từ-mẫu xử lý |
| `playbook/tu-cam.json` | từ cấm / cảnh báo |

## Khi nào được hỏi người dùng

Chỉ khi: không xác định được video thuộc sản phẩm nào (kể cả sau khi so ảnh), sản phẩm không có file thông tin,
hoặc lỗi cài đặt không tự sửa được. Mọi lựa chọn sáng tạo tự quyết theo đề bài.

## Báo cáo cuối

Bảng: video → file ra (link markdown), độ dài, có thoại?, cách dựng + hook đã dùng, cảnh báo (nếu có).
Ghi rõ video nào lỗi và lý do. Không dán nội dung kịch bản dài vào chat.
