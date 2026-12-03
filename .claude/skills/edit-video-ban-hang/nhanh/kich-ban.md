# Nhánh kịch bản

Đầu vào: `plan.json` (đề bài), `clip.json.info` (thông tin sản phẩm thật), sheet ảnh, transcript (nếu có thoại),
và nếu đề bài có `script_style_file` thì đọc file giọng văn đó + 1–2 ví dụ trong `playbook/kich-ban/mau-hay/`.

## 1. Gom dữ kiện trước khi viết

Lập danh sách "được phép nói" từ `info` (bỏ mục "Chưa lấy được") + những gì thấy rõ trong video.
Mỗi câu kịch bản phải trỏ được về một dòng trong danh sách này. Không có → không viết.

## 2. Khung và độ dài

- Theo `frame_lines` của đề bài (thứ tự câu). Được gộp/tách câu cho tự nhiên, không đổi tinh thần khung.
- Độ dài: giọng clone ở speed 1.2 đọc ~4,5–5 âm tiết/giây. Ngân sách âm tiết ≈ `target_seconds` × 4,5 trừ
  ~0,25s mỗi khoảng nghỉ giữa câu. Vượt 49s render sẽ dừng.
- Mỗi câu 8–22 âm tiết; câu hook ≤ 16 âm tiết để nói xong trong 3 giây.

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

- Số viết bằng chữ, đọc theo `playbook/huong-dan-doc-so.md`. Tên tiếng Anh khó đọc → phiên âm.
- Văn nói tự nhiên của người bán, không dẫn nguồn ("trang sản phẩm ghi…").
- Không dùng từ trong `playbook/tu-cam.json`. Khẳng định công năng nói mức "hạn chế…", "rất ít…".

## 7. Khác biệt giữa các video

- Cùng sản phẩm: mỗi video hook khác, câu chữ khác, thứ tự ý khác. Đọc `work/_lich-su.jsonl` (hoặc script.json
  của video cùng sản phẩm đã làm) và đừng dùng lại câu hook/CTA nguyên văn.

## 8. Caption đăng bài (`tiktok_caption`, `hashtags`)

- Caption 1–2 câu + emoji vừa phải, không tên nền tảng, không từ cấm. 4–7 hashtag: loại sản phẩm, thương hiệu,
  phong cách mặc, dịp mặc (vd `#quankakinam #denizo #outfitcongso #thoitrangnam`).
