# Hướng dẫn cách đọc số, giá, lượt bán và từ tiếng Anh trong `speak`

Giọng đọc đọc đúng từng chữ trong `speak`, nên mọi con số trong `speak` phải viết
bằng chữ tiếng Việt đầy đủ. `caption` giữ nguyên dạng số để hiện phụ đề.

## 1. Số thập phân — đọc "phẩy", từng chữ số sau phẩy

- `4.8` → **"bốn phẩy tám"**. Không viết "bốn tám" — giọng sẽ đọc thành 48.
- Đánh giá sao: `4.8 sao` → **"bốn phẩy tám sao"**.
- `4.8 (323 đánh giá)` → **"bốn phẩy tám sao, ba trăm hai mươi ba đánh giá"**.

## 2. Hàng nghìn — dấu chấm là phân cách nghìn, KHÔNG phải thập phân

Trong tiếng Việt `4.354` = 4.354 chiếc, không phải 4 phẩy 354.

- `4.354` → **"bốn nghìn ba trăm năm mươi bốn"**, luôn kèm đơn vị:
  đã bán → **"đã bán bốn nghìn ba trăm năm mươi bốn chiếc"**.
- `323` → **"ba trăm hai mươi ba"** (đánh giá: "ba trăm hai mươi ba đánh giá").
- `1.000` → "một nghìn"; `10.000` → "mười nghìn".

## 3. Giá và phần trăm

- `378.000đ` → **"ba trăm bảy mươi tám nghìn đồng"** (nói gọn "ba trăm bảy mươi tám nghìn").
- `480.000đ` → **"bốn trăm tám mươi nghìn"**.
- `41K` → **"bốn mươi mốt nghìn"**.
- `21%` → **"hai mươi mốt phần trăm"**; `14%` → **"mười bốn phần trăm"**.

## 4. Nói thẳng như người bán, không dẫn nguồn

`speak` là nội dung bán hàng trực tiếp, không phải tường thuật lại trang sản phẩm.

- KHÔNG nói: "trang sản phẩm ghi…", "trên ảnh ghi…", "thông tin cho biết…",
  "giá trên ảnh là…", "sàn ghi là…".
- Nói thẳng: "Giá chỉ ba trăm bảy mươi tám nghìn", "Đã bán bốn nghìn ba trăm
  năm mươi bốn chiếc", "Bốn phẩy tám sao".

## 5. Từ tiếng Anh — phải đọc chuẩn

Nội dung đọc là tiếng Việt; chỉ thỉnh thoảng xen tên thương hiệu / thuật ngữ tiếng Anh — những từ đó phải đọc
**chuẩn tiếng Anh**.
- **Giữ nguyên chính tả tiếng Anh trong `speak`, KHÔNG phiên âm.** Giọng Shop (OmniVoice) đọc từ gốc chuẩn hơn
  (thử 04/12/2026 bằng whisper nghe lại: "T-MAX Luxury", "Regular Fit", "button down" → đúng;
  "Lắc-xu-rỳ", "Rê-giu-lờ Phít", "bút-tần đao" → nghe thành "Lắc Suu Dì", "đề du lời phít", "bút tấn đào").
- Tách từ ghép: "Slim Fit" (không "Slimfit"), "button down". Tên viết hoa giữ nguyên ("T-MAX", "Denizo").
- `tools/tts.py` tự áp bảng `playbook/doc-tieng-anh.json` trước khi đọc (tách từ ghép, đổi phiên âm cũ về chữ gốc).
  Nghe thử thấy từ nào đọc sai → thêm một dòng vào bảng đó (ví dụ viết tách âm tiết tiếng Anh "Gen-tle-man").
- `form`, `size`, `sale`… để nguyên.

## 6. Kiểm tra trước khi render

- Quét mọi dòng `speak`: còn chữ số `0-9`, dấu `.`, `%`, `K` nào không? Còn thì
  viết lại bằng chữ theo các mục trên.
- Quét các cụm dẫn nguồn: "ghi", "theo ảnh", "trang sản phẩm", "thông tin cho biết".
  Có thì viết lại thành câu bán hàng trực tiếp (mục 4).

## Ví dụ với sản phẩm hiện tại (Quần âu nam Luxury The Carpenter)

| Trên ảnh / thông tin | `caption` (hiện chữ) | `speak` (giọng đọc) |
|---|---|---|
| 4.8 sao | 4.8 SAO | bốn phẩy tám sao |
| 323 đánh giá | 323 ĐÁNH GIÁ | ba trăm hai mươi ba đánh giá |
| Đã bán 4.354 | ĐÃ BÁN 4354 | đã bán bốn nghìn ba trăm năm mươi bốn chiếc |
| 378.000đ | 378K | ba trăm bảy mươi tám nghìn |
| 480.000đ | 480.000đ | bốn trăm tám mươi nghìn |
| Giảm 21% | GIẢM 21% | giảm hai mươi mốt phần trăm |
| Khách mới giảm 41K | GIẢM 41K | khách mới giảm thêm bốn mươi mốt nghìn |
