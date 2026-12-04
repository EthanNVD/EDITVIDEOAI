# Nhánh kịch bản

Đầu vào: `plan.json` (đề bài), `clip.json.info` (thông tin sản phẩm thật), sheet ảnh (video thô tắt tiếng — không có lời gốc),
và nếu đề bài có `script_style_file` thì đọc file giọng văn đó + 1–2 ví dụ trong `playbook/kich-ban/mau-hay/`.

## 0. Nguyên liệu video (viết TRƯỚC lời)
Đọc sheet, ghi vào script.json `"nguyen_lieu": [{"tu": 28.0, "den": 40.0, "thay": "cận cạp → túi sau → thẻ treo"}, …]`
(render bỏ qua trường này). Mỗi ý trong lời phải có dữ kiện thật (thông tin sản phẩm hoặc thấy rõ) VÀ một cảnh lấy từ
đoạn nguyên liệu khớp ý; không có cảnh hợp thì bỏ ý đó. Cảnh nằm trọn trong một đoạn `clip.json.doan_lien`.

## 1. Gom dữ kiện trước khi viết

Lập danh sách "được phép nói" từ `info` (bỏ mục "Chưa lấy được") + những gì thấy rõ trong video.
Mỗi câu kịch bản phải trỏ được về một dòng trong danh sách này. Không có → không viết.

## 2. Khung và độ dài

- Theo `frame_lines` của đề bài (thứ tự câu). Được gộp/tách câu cho tự nhiên, không đổi tinh thần khung.
- Độ dài: Giọng Shop ở speed 0.92 đọc ~6 âm tiết/giây (đúng tốc độ nói thật của chủ shop). Ngân sách âm tiết
  ≈ `target_seconds` × 5,5 trừ ~0,25s mỗi khoảng nghỉ giữa câu. Vượt 49s render sẽ dừng.
- Mỗi câu 8–22 âm tiết; câu hook ≤ 16 âm tiết để nói xong trong 3 giây.
- **Video ra 30–49 s tuỳ loại**: `target_seconds` của đề bài lấy từ mục "Độ dài" của cách dựng (đo từ video mẫu).
  Viết đủ ý để giọng chạy KÍN video như mẫu (lời chiếm 94–100 % thời lượng, không khoảng lặng dài); thiếu ý thì thêm
  ý thật (chất liệu, tình huống dùng, phối đồ, mẹo size), không kéo dài bằng câu rỗng.
- Đường đi nội dung theo 17 video mẫu: hook → lý do/nỗi lo → 3–5 ý thật (mỗi ý gắn một hình) → câu tóm giá trị →
  CTA. Ví dụ đủ thời lượng: `playbook/kich-ban/mau-hay/17-video-mau-04-12-2026.md`.

## 3. Hook 3 giây đầu

- Đúng `hook` của đề bài (mẫu trong `playbook/thu-vien.json → hook_types`), viết lại bằng lời mới cho sản phẩm này.
- Câu hook + hình mở đầu phải cùng một ý (nói khoá thì hình là cận khoá).
- Cấm mở đầu bằng chào hỏi ("Xin chào", "Hôm nay mình giới thiệu").

## 4. Giữ chân

- Áp dụng `retention` của đề bài đúng một lần (vòng mở, câu hỏi giữa, đánh số…).
- Cứ 2–4 giây phải có một thông tin mới hoặc một thay đổi hình. Không lặp ý.

## 5. CTA

- Câu cuối dựa trên `cta` của đề bài, được diễn đạt lại; luôn giữ ý "bấm giỏ hàng góc trái".
- Không nhắc tên nền tảng, không "inbox", "zalo", "link bio".

## 6. Viết cho giọng đọc (`speak`)

- Số viết bằng chữ, đọc theo `playbook/huong-dan-doc-so.md`. Tên/từ tiếng Anh giữ NGUYÊN chính tả gốc (Giọng Shop đọc chuẩn; tách từ ghép: "Slim Fit"), không phiên âm — xem huong-dan-doc-so.md mục 5.
- Văn nói tự nhiên của người bán, không dẫn nguồn ("trang sản phẩm ghi…").
- Không dùng từ trong `playbook/tu-cam.json`. Khẳng định công năng nói mức "hạn chế…", "rất ít…".

## 7. Khác biệt giữa các video

- Cùng sản phẩm: mỗi video hook khác, câu chữ khác, thứ tự ý khác. Đọc `work/_lich-su.jsonl` (hoặc script.json
  của video cùng sản phẩm đã làm) và đừng dùng lại câu hook/CTA nguyên văn.

## 8. Caption đăng bài (`tiktok_caption`, `hashtags`)

- Caption 1–2 câu + emoji vừa phải, không tên nền tảng, không từ cấm. 4–7 hashtag: loại sản phẩm, thương hiệu,
  phong cách mặc, dịp mặc (vd `#quankakinam #denizo #outfitcongso #thoitrangnam`).
